# Content-to-Video (Fully Automated Bridge)

This project connects your **NotebookLM** research directly to a professional video generation pipeline.

## Prerequisites

- **Python 3.10+**
- **FFmpeg** and **ffprobe**
- **Gemini API Key** in `.env` (`GOOGLE_API_KEY=your_key_here`)

## Fully Automated Workflow

This workflow uses your **real Chrome browser** to comply with organizational security policies.

### 1. Launch Managed Chrome
Close ALL existing Chrome windows first, then run this in your terminal to open a debuggable session:

```bash
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir="/Users/chhavi.mandowara/Documents/Content-to-Video/chrome_session"
```
*Note: In that window, log in to your Google Account and open your NotebookLM.*

### 2. Run the Script
Open a **new terminal tab** and run:

```bash
./venv/bin/python3 -u notebook_to_video.py "YOUR_NOTEBOOK_URL" "Summarize my research into a 1-minute video script"
```

**The script will:**
1.  Connect to your open Chrome window.
2.  Type your query into the NotebookLM chat box.
3.  Wait for the AI to finish responding (30s).
4.  Extract the text and send it to **Gemini 1.5 Flash**.
5.  Generate the video script, slides, and audio.
6.  Create `final_video.mp4` automatically.

## Troubleshooting

- **Chrome Connection Error**: Ensure all other Chrome instances are closed before running the launch command.
- **Selector Timeout**: If the UI changes, you may need to update the scraping selectors in `notebook_to_video.py`.
- **Missing Module**: Run `pip install playwright && playwright install chromium` if you see a `ModuleNotFoundError`.
