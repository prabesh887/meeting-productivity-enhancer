"""
Meeting Productivity Enhancer
Simple, Clean, Complete
"""

from flask import Flask, render_template, request, redirect, url_for
import speech_recognition as sr
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'uploads'
DATABASE = 'meetings.db'
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB in bytes

# Create upload folder
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Set Flask max upload size
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE


# ========== DATABASE FUNCTIONS ==========

def init_db():
    """Initialize SQLite database"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            transcript TEXT NOT NULL,
            summary TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()
    print("✓ Database initialized")


def save_meeting(title, transcript, summary):
    """Save meeting to database"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    cursor.execute(
        "INSERT INTO meetings (title, transcript, summary) VALUES (?, ?, ?)",
        (title, transcript, summary)
    )
    
    conn.commit()
    meeting_id = cursor.lastrowid
    conn.close()
    
    return meeting_id


def get_all_meetings():
    """Get all meetings"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM meetings ORDER BY created_at DESC")
    meetings = cursor.fetchall()
    
    conn.close()
    return meetings


def get_meeting(meeting_id):
    """Get single meeting"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,))
    meeting = cursor.fetchone()
    
    conn.close()
    return meeting


# ========== AUDIO PROCESSING ==========

def audio_to_text(audio_path):
    """Convert audio to text with chunk processing for large files"""
    recognizer = sr.Recognizer()
    
    try:
        with sr.AudioFile(audio_path) as source:
            print("Loading audio file...")
            
            # Get audio duration
            audio_duration = source.DURATION
            if audio_duration is None:
                audio_duration = 0
            print(f"Audio duration: {audio_duration:.1f} seconds")
            
            # For files longer than 60 seconds, process in chunks
            if audio_duration > 60:
                print("Large file detected. Processing in chunks...")
                return process_audio_in_chunks(source, recognizer, audio_duration)
            else:
                # Process short files normally
                audio_data = recognizer.record(source)
                print("Converting to text...")
                text = recognizer.recognize_google(audio_data) # type: ignore[attr-defined]
                return text
        
    except sr.UnknownValueError:
        print("Error: Could not understand audio")
        return None
    except sr.RequestError as e:
        print(f"Error: API request failed - {e}")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def process_audio_in_chunks(source, recognizer, duration):
    """Process large audio files in smaller chunks"""
    chunk_duration = 30  # Process 30 seconds at a time
    transcripts = []
    
    num_chunks = int(duration / chunk_duration) + 1
    print(f"Processing {num_chunks} chunks...")
    
    for i in range(num_chunks):
        try:
            # Record chunk
            offset = i * chunk_duration
            if offset >= duration:
                break
            
            # Read specific duration
            audio_chunk = recognizer.record(source, duration=min(chunk_duration, duration - offset))
            
            print(f"  Chunk {i+1}/{num_chunks}...", end=" ")
            
            # Convert chunk to text
            try:
                text = recognizer.recognize_google(audio_chunk)
                transcripts.append(text)
                print(f"✓ ({len(text)} chars)")
            except sr.UnknownValueError:
                print("⚠ (unclear audio)")
                transcripts.append("[unclear audio]")
            except sr.RequestError as e:
                print(f"✗ (request failed: {e})")
                # Continue with other chunks even if one fails
                continue
                
        except Exception as e:
            print(f"✗ Error in chunk {i+1}: {e}")
            continue
    
    if not transcripts:
        return None
    
    # Join all transcripts with space
    full_transcript = " ".join(transcripts)
    print(f"\n✓ Total transcript: {len(full_transcript)} characters")
    
    return full_transcript


def generate_summary(text):
    """Generate simple summary from text"""
    # Split into sentences
    sentences = [s.strip() for s in text.split('.') if s.strip()]
    
    # If text is short, return as is
    if len(sentences) <= 3:
        return text
    
    # Create summary: first 2 sentences + last sentence
    summary_sentences = sentences[:2] + [sentences[-1]]
    summary = '. '.join(summary_sentences) + '.'
    
    return summary


# ========== ROUTES ==========

@app.route('/')
def index():
    """Home page - show upload form and meetings list"""
    meetings = get_all_meetings()
    return render_template('index.html', meetings=meetings)


@app.route('/upload', methods=['POST'])
def upload():
    """Handle file upload and processing"""
    
    try:
        # Get form data
        title = request.form.get('title')
        audio_file = request.files.get('audio')
        
        # Validate inputs
        if not title:
            return "Please provide a meeting title", 400
        
        if not audio_file:
            return "Please select an audio file", 400
        
        if not audio_file.filename or not audio_file.filename.lower().endswith('.wav'):
            return "Only WAV audio files are supported. Please convert your file to WAV format.", 400
        
        # Check file size (100MB max)
        audio_file.seek(0, 2)  # Seek to end
        file_size = audio_file.tell()
        audio_file.seek(0)  # Reset to beginning
        
        max_size = 100 * 1024 * 1024  # 100MB
        if file_size > max_size:
            return "File size exceeds 100MB limit. Please use a smaller audio file.", 400
        
        # Save audio file
        filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.wav"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        audio_file.save(filepath)
        
        print(f"\n{'='*60}")
        print(f"Processing: {title}")
        print(f"File: {filename} ({file_size / 1024:.1f} KB)")
        print(f"{'='*60}")
        
        # Convert audio to text
        print("Step 1: Converting audio to text...")
        transcript = audio_to_text(filepath)
        
        if not transcript:
            # Clean up uploaded file
            if os.path.exists(filepath):
                os.remove(filepath)
            return """Could not process the audio file. Common issues:
• Audio file too large or too long (try files under 10 minutes)
• Network connection to Google API failed
• Audio quality too poor to understand
• Background noise too high

Suggestions:
1. Try a shorter audio clip (5-10 minutes max recommended)
2. Check your internet connection
3. Ensure clear speech with minimal background noise
4. Try recording again with better quality""", 500
        
        print(f"✓ Transcript created: {len(transcript)} characters")
        
        # Generate summary
        print("Step 2: Generating summary...")
        summary = generate_summary(transcript)
        print(f"✓ Summary created: {len(summary)} characters")
        
        # Save to database
        print("Step 3: Saving to database...")
        meeting_id = save_meeting(title, transcript, summary)
        print(f"✓ Saved to database (ID: {meeting_id})")
        print(f"{'='*60}\n")
        
        # Redirect to meeting page
        return redirect(url_for('view_meeting', meeting_id=meeting_id))
        
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        return f"Processing failed: {str(e)}", 500


@app.route('/meeting/<int:meeting_id>')
def view_meeting(meeting_id):
    """View meeting details"""
    meeting = get_meeting(meeting_id)
    
    if not meeting:
        return "Meeting not found", 404
    
    return render_template('meeting.html', meeting=meeting)


# ========== MAIN ==========

if __name__ == '__main__':
    print("\n" + "="*50)
    print("Meeting Productivity Enhancer")
    print("="*50)
    
    # Initialize database
    init_db()
    
    print("\n✓ Server starting...")
    print("✓ Open: http://127.0.0.1:5000")
    print("\nPress CTRL+C to stop\n")
    
    app.run(debug=True, port=5000)