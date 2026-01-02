# Meeting Productivity Enhancer

Convert meeting audio to text and generate AI summaries automatically.

---

## 📁 Project Structure

```
meeting-productivity-enhancer/
├── app.py                  # Main application
├── requirements.txt        # Python packages
├── README.md               # This file
├── templates/              # HTML files
│   ├── index.html
│   └── meeting.html
├── uploads/                # Audio files (auto-created)
└── meetings.db             # SQLite database (auto-created)
```

---

## 🚀 Installation & Setup

### Step 1: Install Python

Download and install **Python 3.8 or higher** from:
[https://www.python.org/downloads/](https://www.python.org/downloads/)

⚠️ **Important:**
Check **“Add Python to PATH”** during installation.

Verify installation:

```bash
python --version
```

---

### Step 2: Clone the Project from GitHub

Open a terminal and run:

```bash
git clone https://github.com/YOUR_USERNAME/meeting-productivity-enhancer.git
cd meeting-productivity-enhancer
```

> Replace `YOUR_USERNAME` with your GitHub username.

If Git is not installed, download it from:
[https://git-scm.com/downloads](https://git-scm.com/downloads)

---

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

---

### Step 4: Activate the Virtual Environment

**Windows (Command Prompt):**

```bash
venv\Scripts\activate
```

**Mac / Linux:**

```bash
source venv/bin/activate
```

You should see `(venv)` in your terminal.

---

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:

- Flask (web framework)
- SpeechRecognition (audio → text)

---

## ▶️ How to Run the Project

### Step 6: Start the Application

```bash
python app.py
```

You should see:

```
==================================================
Meeting Productivity Enhancer
==================================================

✓ Database initialized
✓ Server starting...
✓ Open: http://127.0.0.1:5000

Press CTRL+C to stop
```

---

### Step 7: Open in Browser

Open your browser and go to:

👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🎯 How to Use

1. **Enter Meeting Title**
   Example: `Team Meeting - Jan 2025`

2. **Upload WAV Audio File**

   - Only `.wav` format supported
   - Ensure clear speech

3. **Click “Upload & Process”**

   - Processing takes ~30–60 seconds

4. **View Results**

   - AI-generated summary
   - Full transcript
   - Saved meeting history

---

## 🎤 Preparing Audio Files

### Supported Format: WAV only

**Why WAV?**

- Best speech recognition quality
- No extra codecs needed
- Native Python support

### How to Get WAV Files

**Option 1: Record as WAV**

- Windows: Voice Recorder → Export as WAV
- Mac: QuickTime Player → Audio Recording → Export as WAV

**Option 2: Convert Existing Audio**

- Free online converter:
  [https://cloudconvert.com/mp3-to-wav](https://cloudconvert.com/mp3-to-wav)

**Option 3: Audacity (Free Software)**

- [https://www.audacityteam.org/](https://www.audacityteam.org/)
- File → Export → WAV

---

## 🧪 Testing

### Sample Test Script

Say:

```
This is a test of the meeting productivity system.
We discussed the project timeline today.
The deadline for completion is next Friday.
John will send the final report by end of week.
```

### Expected Output

- **Transcript:** Complete spoken text
- **Summary:** First 2 sentences + last sentence

---

## 🛠️ Technology Stack

- **Backend:** Python 3.8+ (Flask)
- **Database:** SQLite
- **Speech-to-Text:** Google Speech Recognition API
- **Frontend:** HTML + CSS

---

## 🔧 Troubleshooting

### ❌ “python is not recognized”

Reinstall Python and check **Add Python to PATH**

---

### ❌ “Could not convert audio to text”

**Fixes:**

- Use WAV format only
- Reduce background noise
- Ensure clear speech
- Use shorter audio files (under 10 minutes recommended)

---

### ❌ Port 5000 already in use

Change port in `app.py`:

```python
app.run(debug=True, port=5001)
```

---

### ❌ Virtual environment not activating

- **Windows:** Use Command Prompt (not PowerShell)
- **Mac/Linux:** Use `source venv/bin/activate`

---

## 📊 Features

✅ Upload WAV audio files
✅ Automatic speech-to-text
✅ AI-generated summaries
✅ SQLite database storage
✅ Meeting history view
✅ Simple, clean UI
✅ No paid services required

---

## 🎓 For College Projects

Demonstrates:

- Flask web development
- Audio processing
- AI/ML integration
- Database operations
- Full-stack workflow

---

## 🔒 Privacy & Data

- All data stored locally
- Audio files saved in `uploads/`
- Transcription uses Google API (internet required)
- No analytics or tracking

---

## 📝 Development Notes

### Stop the Server

```bash
CTRL + C
```

### Deactivate Virtual Environment

```bash
deactivate
```

### Restart the Project

```bash
cd meeting-productivity-enhancer
venv\Scripts\activate      # Windows
source venv/bin/activate  # Mac/Linux
python app.py
```

---

## ✅ Installation Checklist

- [ ] Python 3.8+ installed
- [ ] Project cloned from GitHub
- [ ] Virtual environment created
- [ ] Virtual environment activated
- [ ] Dependencies installed
- [ ] App runs without errors
- [ ] [http://127.0.0.1:5000](http://127.0.0.1:5000) opens
- [ ] Test audio successfully processed

---

**Happy Coding! 🎙️✨**

If you want, I can also add:

- Docker support
- Whisper (offline transcription)
- One-command setup script

Just ask.
