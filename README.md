# Content-to-Video (Gemini script → video)

Turns a structured Gemini-style script (visual + narrator lines) into slide images, text-to-speech narration, and a single MP4.

## Prerequisites

- **Python 3** (3.10+ recommended)
- **FFmpeg** and **ffprobe** on your `PATH` (e.g. `brew install ffmpeg` on macOS)
- **Internet access** while running: narration uses [gTTS](https://github.com/pndurette/gTTS) (Google’s text-to-speech), which calls Google’s servers

## Project virtual environment

This repo includes a virtualenv under `video-pipeline/venv` with dependencies such as `gtts` and `Pillow`. If you need to recreate it:

```bash
python3 -m venv video-pipeline/venv
./video-pipeline/venv/bin/pip install gtts Pillow
```

## Create the video

From the **repository root** (the folder that contains `gemini_to_video.py`):

```bash
./video-pipeline/venv/bin/python3 gemini_to_video.py
```

The script runs five steps: parse script → build slide data → render PNG slides → generate `narration.mp3` → mux `final_video.mp4`.

## Customize your content

Edit `gemini_to_video.py` and replace the text inside the `GEMINI_SCRIPT = """ ... """` block. Use lines like:

- `[Visual: ...]` — description used for slide titles and layout hints  
- `[Audio - Narrator:] ...` — spoken narration (combined into one TTS track)

## Output files

| Output | Location |
|--------|----------|
| Final video | `final_video.mp4` (next to `gemini_to_video.py`) |
| Slide PNGs | `output/slides/slide1.png`, `slide2.png`, … |
| Narration audio | `output/narration.mp3` |

## Troubleshooting

- **`gTTS` / connection errors:** Check network and proxy settings; gTTS must reach Google.
- **FFmpeg errors:** Confirm `ffmpeg` and `ffprobe` work: `ffmpeg -version` and `ffprobe -version`.
