# 🎙️ Meeting Productivity Enhancer

An **offline-first AI-powered meeting assistant** that transcribes audio/video files and generates concise summaries using **OpenAI Whisper** and **Hugging Face Transformers**.

Built with **Flask + SQLite**, designed for **local usage, learning, and extensibility**.

---

## ✨ Features

- ✅ **Offline speech-to-text** using Whisper (after initial setup)
- ✅ **AI-generated meeting summaries**
- ✅ **Supports audio & video files**
- ✅ **Chunked summarization** (handles long meetings safely)
- ✅ **SQLite database** (no external DB required)
- ✅ **Bundled FFmpeg support** (Windows / macOS Intel / macOS ARM / Linux)
- ✅ **Clean & documented codebase** (easy for other devs to understand)

---

## 🧠 How It Works (High-Level Flow)

1. User uploads an **audio or video file**
2. File is temporarily saved to `/uploads`
3. **Whisper** transcribes speech → text
4. Transcript is **chunked** (to avoid model limits)
5. **Hugging Face summarizer** generates summary
6. Transcript + summary are saved to **SQLite**
7. User can view past meetings in the browser

---

## 📋 Prerequisites

Before starting, ensure you have:

- **Python 3.8 or higher**
- **~3 GB free disk space** (models + dependencies)
- **Internet connection (first run only)**

> After the first run, transcription & summarization work **offline**.

---

## 📦 Supported File Types

| Type  | Extensions                                      |
| ----- | ----------------------------------------------- |
| Audio | `.wav`, `.mp3`, `.m4a`, `.aac`, `.flac`, `.ogg` |
| Video | `.mp4`, `.webm`                                 |

- **Max file size:** 100 MB (configurable)
- **Length:** Tested up to ~2 hours
- **Language:** English by default (configurable)

---

## 🚀 Installation Guide

### 1️⃣ Clone or Download Project

```bash
git clone <your-repo-url>
cd meeting-productivity-enhancer
```

---

## 🪟 Windows Setup

### Step 1: Install Python

1. Download from: [https://www.python.org/downloads/](https://www.python.org/downloads/)
2. Run installer
3. ✅ **Check “Add Python to PATH”**
4. Restart your PC

Verify:

```cmd
python --version
```

---

### Step 2: FFmpeg (Two Options)

#### ✅ Option A: Bundled FFmpeg (Recommended)

If your project includes the `ffmpeg/` folder:

```
ffmpeg/
 ├── windows/bin/ffmpeg.exe
 ├── mac/arm64/ffmpeg
 ├── mac/intel/ffmpeg
 └── linux/ffmpeg
```

👉 **Nothing to install manually**
The app auto-detects and configures FFmpeg.

---

#### 🔧 Option B: Install FFmpeg Manually

```cmd
choco install ffmpeg
```

Verify:

```cmd
ffmpeg -version
```

---

### Step 3: Virtual Environment

```cmd
python -m venv venv
venv\Scripts\activate
```

---

### Step 4: Install Dependencies

```cmd
pip install -r requirements.txt
```

> ⏱️ Takes ~10–20 minutes (PyTorch + ML models)

---

### Step 5: Run Application

```cmd
python app.py
```

Open browser:

👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🍎 macOS Setup

### Step 1: Python

```bash
python3 --version
```

If missing, install from python.org.

---

### Step 2: FFmpeg

```bash
brew install ffmpeg
```

Or use bundled FFmpeg if included.

---

### Step 3: Setup Project

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

---

## 🐧 Linux Setup

```bash
sudo apt install python3 python3-venv ffmpeg
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

---

## 📁 Project Structure

```
meeting-productivity-enhancer/
│
├── app.py                  # Main Flask app (fully documented)
├── requirements.txt        # Python dependencies
├── README.md               # This file
│
├── templates/
│   ├── index.html          # Upload + meetings list
│   └── meeting.html        # Transcript + summary view
│
├── uploads/                # Temporary uploads (auto-created)
├── meetings.db             # SQLite DB (auto-created)
└── ffmpeg/                 # Optional bundled FFmpeg binaries
```

---

## 🧪 How to Use

1. Start the app
2. Open browser → [http://127.0.0.1:5000](http://127.0.0.1:5000)
3. Enter meeting title
4. Upload audio/video
5. Wait for processing
6. View transcript & summary

⏱️ Processing time depends on:

- File length
- CPU speed
- Whisper model size

---

## ⚙️ Configuration (app.py)

### Change Whisper Model

```python
whisper.load_model("tiny")    # Fastest, least accurate
whisper.load_model("base")    # Default (recommended)
whisper.load_model("small")   # Better accuracy, slower
```

---

### Change Language

```python
model.transcribe(path, language="en")
model.transcribe(path, language="es")
model.transcribe(path)  # auto-detect
```

---

### Change Max Upload Size

```python
MAX_FILE_SIZE = 200 * 1024 * 1024  # 200 MB
```

---

## 🧠 Summarization Logic (Important)

- Long transcripts are **chunked by words**
- Each chunk is summarized independently
- Final summaries are **re-summarized** if needed
- Prevents Transformer token limit crashes

This makes the app **safe for long meetings**.

---

## 🐛 Troubleshooting

### Whisper loads twice / memory spike

✔ Fixed by **lazy model loading** + `use_reloader=False`

---

### FFmpeg not found

- Ensure bundled FFmpeg exists
- Or verify `ffmpeg -version`
- Restart terminal

---

### Out of memory

- Use smaller Whisper model (`tiny` or `base`)
- Process shorter audio
- Close other apps

---

### Slow processing

- Normal on CPU
- First run is slower (model load)
- Later runs are faster

---

## 🔐 Security Notes

- Designed for **local use**
- No authentication
- Not hardened for public deployment
- Add auth + rate limiting before exposing publicly

---

## 🎓 For Students / Interviews

Mention:

- **Speech Recognition:** OpenAI Whisper
- **Summarization:** Transformer-based NLP
- **Offline-first design**
- **Chunked inference strategy**
- **SQLite WAL mode for concurrency**
- **Lazy ML model loading**

---

## 🚧 Future Improvements

- Background task queue (Celery / RQ)
- Speaker diarization
- Export to PDF / DOCX
- Action items & bullet summaries
- Authentication
- GPU acceleration

---

## ✅ Installation Checklist

- [ ] Python 3.8+
- [ ] FFmpeg available
- [ ] Virtual env active
- [ ] `pip install -r requirements.txt` completed
- [ ] App runs without errors
- [ ] Upload & process test file

---

## 🎉 You’re Ready!

If the upload page loads and files process successfully, everything is working.

Happy building! 🎙️🚀
