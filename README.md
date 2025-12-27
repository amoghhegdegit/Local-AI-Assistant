# Meeting Copilot AI

A local, offline AI assistant that monitors your meetings (audio and screen) to help you answer questions and take notes in real-time. Similar to tools like Cluely or Final Round AI, but running entirely on your machine.

## Prerequisites

### 1. Python Environment
Install the required dependencies:
```bash
pip install -r requirements.txt
```

### 2. Ollama (Local AI Model)
You need Ollama installed to run the AI model offline.
1. Download Ollama from [ollama.com](https://ollama.com).
2. Install it.
3. Pull a model (e.g., Llama 3):
   ```bash
   ollama pull llama3
   ```
4. Make sure Ollama is running (`ollama serve` is usually automatic).

### 3. Tesseract OCR (Screen Reading)
You need Tesseract for the app to read text from your screen.
1. Download the Windows installer from [UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki).
2. Install it to the default location: `C:\Program Files\Tesseract-OCR`.
   * If you install it elsewhere, you may need to update the path in `modules/screen_scanner.py`.

## How to Run

1. Open a terminal in this directory.
2. Run the application:
   ```bash
   python app.py
   ```

## Features
- **Live Transcription**: Listens to System Audio (what others say) or Microphone using local Whisper model.
- **Screen Context**: Continuously reads text from your screen using OCR.
- **AI Assistant**: Combines audio transcript and screen text to answer questions or summarize context using Llama 3.
- **Stealth Mode**: Toggle a switch to make the app window invisible to screen sharing tools (Zoom, Teams, OBS) while remaining visible to you.
- **Offline & Private**: No data is sent to the cloud.

## Troubleshooting
- **Audio Error**: Ensure you have a valid audio device. Loopback recording (System Audio) might require specific drivers or settings on some Windows versions, but `soundcard` usually handles it.
- **OCR Not Working**: Verify Tesseract is installed and the path is correct.
