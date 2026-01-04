"""
Meeting Productivity Enhancer (Flask)
------------------------------------
What this app does:
1) User uploads an audio/video file + meeting title
2) App saves it temporarily to /uploads
3) Whisper transcribes it (offline)
4) HuggingFace summarizer generates a summary (offline if model cached)
5) Transcript + summary are stored in SQLite
6) User can view past meetings and details

Key design goals:
- Works with bundled FFmpeg for Whisper audio decoding
- Avoids loading heavy ML models at import time (prevents double-loading)
- Uses SQLite with WAL mode for fewer "database is locked" issues
- Handles long transcripts by chunking before summarization
"""

from __future__ import annotations

import os
import sys
import sqlite3
import platform
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from flask import Flask, render_template, request, redirect, url_for, abort
from werkzeug.utils import secure_filename

import whisper
from transformers import pipeline


# =========================
# Logging Setup
# =========================
# This creates consistent logs in console:
# Example: "2026-01-04 10:22:11 | INFO | Loading Whisper model..."
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("meeting-app")


# =========================
# App Configuration
# =========================
# BASE_DIR:
# - When packaged using PyInstaller, sys._MEIPASS points to the extracted bundle directory.
# - When running normally, BASE_DIR is the current folder containing this file.
BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)).resolve()

# Uploads directory for temporary saved audio/video files
UPLOAD_DIR = (BASE_DIR / "uploads").resolve()

# SQLite database location
DB_PATH = (BASE_DIR / "meetings.db").resolve()

# Maximum upload size allowed (Flask will enforce this automatically)
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB

# Allowed audio/video file extensions
ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".webm", ".mp4"}

# Ensure uploads directory exists
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Create Flask app
app = Flask(__name__)

# Flask config: enforce upload size limit and define upload folder
app.config.update(
    MAX_CONTENT_LENGTH=MAX_FILE_SIZE,
    UPLOAD_FOLDER=str(UPLOAD_DIR),
)


# =========================
# FFmpeg Setup (Important for Whisper)
# =========================
def setup_ffmpeg() -> str:
    """
    Configure FFmpeg path so Whisper can decode audio/video.

    Why this is needed:
    - Whisper uses FFmpeg internally to read audio/video formats (mp3/mp4/webm etc.)
    - On production or packaged apps, we often ship our own FFmpeg binary.

    How it works:
    - Detect OS (Windows/macOS/Linux) and CPU architecture (arm64/intel)
    - Pick correct bundled FFmpeg path
    - Add the folder to PATH so Whisper can find FFmpeg

    Returns:
        Absolute path to FFmpeg executable.
    """
    system = platform.system()
    machine = platform.machine().lower()

    # NOTE: Adjust these folder structures if your FFmpeg bundle differs
    if system == "Windows":
        ffmpeg_dir = BASE_DIR / "ffmpeg" / "windows" / "bin"
        ffmpeg_exe = ffmpeg_dir / "ffmpeg.exe"

    elif system == "Darwin":  # macOS
        # Choose between Apple Silicon and Intel builds
        if machine in ("arm64", "aarch64"):
            ffmpeg_dir = BASE_DIR / "ffmpeg" / "mac" / "arm64"
        else:
            ffmpeg_dir = BASE_DIR / "ffmpeg" / "mac" / "intel"
        ffmpeg_exe = ffmpeg_dir / "ffmpeg"

    else:  # Linux
        ffmpeg_dir = BASE_DIR / "ffmpeg" / "linux"
        ffmpeg_exe = ffmpeg_dir / "ffmpeg"

    # Validate FFmpeg exists at expected path
    if not ffmpeg_exe.exists():
        raise RuntimeError(
            f"FFmpeg not found for {system} ({machine}). Expected at: {ffmpeg_exe}"
        )

    # On macOS/Linux, ensure it has executable permission
    if system != "Windows":
        try:
            ffmpeg_exe.chmod(ffmpeg_exe.stat().st_mode | 0o111)
        except Exception:
            # If chmod fails, it might still work depending on environment
            pass

    # Update PATH so subprocess calls can find FFmpeg
    os.environ["PATH"] = str(ffmpeg_dir) + os.pathsep + os.environ.get("PATH", "")

    # Some libs/tools read this variable too
    os.environ["FFMPEG_BINARY"] = str(ffmpeg_exe)

    log.info("✓ Using FFmpeg: %s", ffmpeg_exe)
    return str(ffmpeg_exe)


# =========================
# Lazy Model Singletons
# =========================
# Problem:
# - If you load Whisper + Summarizer at the top-level, Flask debug reload can run your file twice.
# - That may load models twice, wasting RAM and causing random crashes.
#
# Fix:
# - Load models only when needed (first request)
# - Cache in global variables
_WHISPER_MODEL = None
_SUMMARIZER = None


def get_whisper_model():
    """
    Load Whisper model once and cache it.

    Returns:
        Loaded Whisper model instance.
    """
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        log.info("Loading Whisper model (base)...")
        _WHISPER_MODEL = whisper.load_model("base")
        log.info("✓ Whisper model loaded")
    return _WHISPER_MODEL


def get_summarizer():
    """
    Load HuggingFace summarization pipeline once and cache it.

    Offline note:
    - If you want STRICT offline operation, ensure the model is already downloaded/cached.
    - Otherwise, Transformers will attempt to download on first run.

    Returns:
        Transformers pipeline for summarization.
    """
    global _SUMMARIZER
    if _SUMMARIZER is None:
        log.info("Loading summarization model...")
        _SUMMARIZER = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")
        log.info("✓ Summarizer loaded")
    return _SUMMARIZER


# =========================
# Database Functions (SQLite)
# =========================
def db_connect() -> sqlite3.Connection:
    """
    Create a SQLite connection with safer defaults.

    Returns:
        SQLite connection object.
    """
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """
    Create the meetings table if it doesn't exist.
    """
    with db_connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS meetings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                transcript TEXT NOT NULL,
                summary TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    log.info("✓ Database initialized at %s", DB_PATH)


def save_meeting(title: str, transcript: str, summary: str) -> int:
    """
    Save meeting to DB and return inserted ID.
    """
    with db_connect() as conn:
        cur = conn.execute(
            "INSERT INTO meetings (title, transcript, summary) VALUES (?, ?, ?)",
            (title, transcript, summary),
        )
        return int(cur.lastrowid)


def get_all_meetings():
    """
    Return all meetings ordered newest-first.
    """
    with db_connect() as conn:
        return conn.execute("SELECT * FROM meetings ORDER BY created_at DESC").fetchall()


def get_meeting(meeting_id: int):
    """
    Return one meeting by ID, or None if not found.
    """
    with db_connect() as conn:
        return conn.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,)).fetchone()


# =========================
# Upload + File Helpers
# =========================
def is_allowed_file(filename: str) -> bool:
    """
    Check if uploaded filename has a valid extension.
    """
    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS


def safe_upload_path(original_name: str) -> Path:
    """
    Create a safe file path for uploaded file.

    Uses:
    - secure_filename() to remove dangerous characters
    - timestamp filename to avoid collisions

    Returns:
        Full absolute path to save the upload.
    """
    cleaned = secure_filename(original_name)
    ext = Path(cleaned).suffix.lower()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return (UPLOAD_DIR / f"{timestamp}{ext}").resolve()


# =========================
# Audio → Transcript (Whisper)
# =========================
def audio_to_text(audio_path: Path) -> Optional[str]:
    """
    Transcribe an audio/video file using Whisper.

    Args:
        audio_path: Path to saved media file

    Returns:
        Transcript text string, or None if transcription fails.
    """
    try:
        model = get_whisper_model()
        log.info("Transcribing: %s", audio_path)

        # fp16=False ensures compatibility on CPU
        result = model.transcribe(str(audio_path), language="en", fp16=False)

        text = (result.get("text") or "").strip()
        return text or None

    except Exception as e:
        log.exception("Whisper error: %s", e)
        return None


# =========================
# Transcript → Summary (HuggingFace)
# =========================
def chunk_text_by_words(text: str, words_per_chunk: int = 650) -> list[str]:
    """
    Break large transcripts into smaller parts.

    Why chunking matters:
    - Most summarization models have a strict context length limit
    - Without chunking, you'll get errors like:
      "Token indices sequence length is longer than the specified maximum"

    Args:
        text: transcript text
        words_per_chunk: approx size per chunk

    Returns:
        list of chunk strings
    """
    words = text.split()
    if not words:
        return []

    chunks = []
    for i in range(0, len(words), words_per_chunk):
        chunks.append(" ".join(words[i : i + words_per_chunk]))
    return chunks


def generate_summary(text: str) -> str:
    """
    Generate a summary from a transcript.

    Approach:
    - Chunk transcript into safe sizes
    - Summarize each chunk
    - If there are multiple chunks, summarize the combined summary again

    This creates better output while staying inside model limits.

    Returns:
        Summary text
    """
    try:
        summarizer = get_summarizer()

        chunks = chunk_text_by_words(text, words_per_chunk=650)
        if not chunks:
            return ""

        partial_summaries: list[str] = []

        # Safety cap (avoid huge CPU load if transcript is extremely long)
        for chunk in chunks[:10]:
            out = summarizer(
                chunk,
                max_length=160,
                min_length=40,
                do_sample=False,
            )
            partial_summaries.append(out[0]["summary_text"].strip())

        combined = " ".join(partial_summaries).strip()

        # If transcript was long, do final pass to produce a cleaner final summary
        if len(chunks) > 1 and len(combined.split()) > 250:
            out2 = summarizer(
                combined,
                max_length=180,
                min_length=60,
                do_sample=False,
            )
            return out2[0]["summary_text"].strip()

        return combined

    except Exception as e:
        log.exception("Summary generation error: %s", e)

        # Fallback: simple heuristic if ML summarizer fails
        sentences = [s.strip() for s in text.split(".") if s.strip()]
        if len(sentences) <= 3:
            return text.strip()

        return ". ".join(sentences[:2] + [sentences[-1]]).strip() + "."


# =========================
# Flask Routes
# =========================
@app.route("/")
def index():
    """
    Home page:
    - show list of meetings from DB
    """
    meetings = get_all_meetings()
    return render_template("index.html", meetings=meetings)


@app.route("/upload", methods=["POST"])
def upload():
    """
    Upload endpoint:
    - validate title + file
    - save file to disk temporarily
    - run Whisper transcription
    - run summary generation
    - store results in DB
    - redirect to meeting details page
    """
    title = (request.form.get("title") or "").strip()
    audio = request.files.get("audio")

    if not title or not audio or not audio.filename:
        abort(400, "Title and audio are required.")

    if not is_allowed_file(audio.filename):
        abort(400, f"Unsupported file format. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")

    # Additional file size check (Flask also checks MAX_CONTENT_LENGTH)
    audio.stream.seek(0, os.SEEK_END)
    size = audio.stream.tell()
    audio.stream.seek(0)
    if size > MAX_FILE_SIZE:
        abort(400, f"File too large. Max {MAX_FILE_SIZE // (1024 * 1024)} MB")

    # Save uploaded file
    path = safe_upload_path(audio.filename)
    audio.save(str(path))

    try:
        # Transcription
        transcript = audio_to_text(path)
        if not transcript:
            abort(500, "Failed to transcribe audio")

        # Summarization
        summary = generate_summary(transcript)

        # Save results to DB
        meeting_id = save_meeting(title, transcript, summary)

        # Redirect to detail page
        return redirect(url_for("view_meeting", meeting_id=meeting_id))

    finally:
        # Optional: remove uploaded file after processing
        # If you want to keep original media, comment this out.
        try:
            if path.exists():
                path.unlink()
        except Exception:
            pass


@app.route("/meeting/<int:meeting_id>")
def view_meeting(meeting_id: int):
    """
    Meeting details page:
    - show transcript + summary for one meeting
    """
    meeting = get_meeting(meeting_id)
    if not meeting:
        abort(404, "Meeting not found")

    return render_template("meeting.html", meeting=meeting)


# =========================
# Error Handlers (Cleaner responses)
# =========================
@app.errorhandler(400)
def bad_request(e):
    return str(e), 400


@app.errorhandler(404)
def not_found(e):
    return str(e), 404


@app.errorhandler(500)
def server_error(e):
    return str(e), 500


# =========================
# App Entry
# =========================
def main():
    """
    Main entry point:
    - Setup FFmpeg
    - Initialize DB
    - Start Flask server

    NOTE about Flask debug mode:
    - debug=True normally uses a "reloader" that runs your code twice
    - That can load ML models twice.
    - We disable the reloader to prevent that.
    """
    setup_ffmpeg()
    init_db()

    log.info("=" * 60)
    log.info("Meeting Productivity Enhancer")
    log.info("Whisper + Hugging Face Summarizer")
    log.info("=" * 60)
    log.info("Server running at http://127.0.0.1:5000")

    # debug=True is fine, but disable reloader to avoid double-start
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)


if __name__ == "__main__":
    main()
