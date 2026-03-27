#!/usr/bin/env python3
"""
Gemini Script → Video Pipeline

Prerequisites:
    pip install gtts Pillow
    ffmpeg must be installed

Usage:
    python3 gemini_to_video.py
"""

import os
import re
import subprocess
import textwrap
import shutil
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  PASTE YOUR GEMINI SCRIPT BELOW (between the triple quotes)              │
# └────────────────────────────────────────────────────────────────────────────┘

GEMINI_SCRIPT = """
[Visual: Title Card - "Mastering Edge URL Rewrites in Contentstack Launch"]
[Audio - Narrator:] Welcome! Today we are exploring a powerful feature in Contentstack Launch called Edge URL Rewrites
.
[Visual: A split-screen animation comparing "Redirect" vs. "Rewrite". The "Redirect" side shows the web browser's address bar changing to a new URL. The "Rewrite" side shows the address bar staying the same, but the webpage content updating seamlessly.]
[Audio - Narrator:] You might be familiar with URL redirects, which send your visitors to a completely different web address
. Edge URL Rewrites are different. They allow you to alter the URL path on the server side, meaning the web address displayed in your visitor's browser stays exactly the same, even though the content is being pulled from a completely different location
.
[Visual: A graphic showing a user's browser, Contentstack Launch in the middle, and various external servers or legacy systems on the right. Launch acts as a bridge.]
[Audio - Narrator:] Essentially, it allows Contentstack Launch to act as a proxy for external URLs
. This is incredibly useful for several business scenarios. For example, if you are migrating from an older hosting platform, you can migrate your site incrementally, page by page, without risking a massive "big-bang" migration
. You can also use it to manage micro-sites separately while keeping them under your main brand domain
.
[Visual: A world map showing a user connecting to a nearby "Edge" node, demonstrating speed.]

[Audio - Narrator:] Because these rewrites happen at the CDN's "edge"—which is the server physically closest to your visitor—they offer high-performance routing with minimal latency
.
[Visual: An animation of a computer screen showing a simple code editor. A file named launch.json is being created.]
[Audio - Narrator:] Setting this up is straightforward for your development team. Custom rewrites are defined in a simple configuration file called launch.json, which is placed in your project's source code folder and saved to your Git repository
.
[Visual: A block of JSON code appears, highlighting the "source" and "destination" lines.]

[Audio - Narrator:] Inside this file, you simply specify a "source" route and a "destination" route
. You can even use variables to capture dynamic parts of a URL, turning a messy, hard-to-read URL from a legacy system into a clean, search-engine-friendly link
. Just note that the source and destination URLs must each be under 512 characters
, and the
launch.json
file size should be kept under 5 megabytes for optimal performance
.
[Visual: The code block expands to highlight "request" and "response" header sections. A padlock icon appears to symbolize security.]
[Audio - Narrator:] But the feature doesn't stop at routing. You can also securely inject custom headers into your requests
. For instance, you can automatically add an API key so that a legacy host only serves content when requested by Launch
. Alternatively, you can inject response headers before the page is sent to your visitor, which is a fantastic way to apply strict security headers across your entire website
.
[Visual: Contentstack Launch dashboard showing the "Logs" section, indicating the count of successful rewrites.]

[Audio - Narrator:] Once your code is deployed, Launch instantly applies your rules, and you can even track the number of rewrites right from your deployment logs
.
[Visual: Outro card with Contentstack logo and "Seamless Routing with Launch!"]
[Audio - Narrator:] Deliver seamless, secure, and lightning-fast experiences behind the scenes with Edge URL Rewrites in Contentstack Launch!
"""

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  CONFIG                                                                   │
# └────────────────────────────────────────────────────────────────────────────┘

WIDTH, HEIGHT = 1920, 1080
BG_COLORS = ["#1a1a2e", "#16213e", "#0f3460"] * 5
ACCENT = "#e94560"
HEADER_BG = "#2a2a4e"

ICON_KEYWORDS = [
    ("lock", "🔒"), ("unlock", "🔓"), ("password", "🔑"), ("security", "🔐"),
    ("shield", "🛡️"), ("enable", "✅"), ("disable", "❌"), ("toggle", "🔀"),
    ("save", "💾"), ("settings", "⚙️"), ("tip", "💡"), ("practice", "💡"),
    ("warning", "⚠️"), ("deploy", "🚀"), ("launch", "🚀"), ("domain", "🌐"),
    ("browser", "🌐"), ("instant", "⚡"), ("rotate", "🔄"), ("team", "👥"),
    ("folder", "📂"), ("project", "📂"), ("screen", "🖥️"), ("click", "🖱️"),
    ("api", "🔌"), ("code", "💻"), ("database", "🗄️"), ("error", "🚨"),
    ("user", "👤"), ("config", "⚙️"), ("build", "🔨"), ("test", "🧪"),
    ("search", "🔍"), ("cloud", "☁️"), ("file", "📄"), ("key", "🔑"),
    ("server", "🖥️"), ("data", "📊"), ("email", "📧"), ("log", "📝"),
]

FONT_PATHS = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/SFNSDisplay.ttf",
    "/System/Library/Fonts/SFNS.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
SLIDES_DIR = os.path.join(OUTPUT_DIR, "slides")
AUDIO_PATH = os.path.join(OUTPUT_DIR, "narration.mp3")
VIDEO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "final_video.mp4")

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  HELPERS                                                                  │
# └────────────────────────────────────────────────────────────────────────────┘

_font_cache = {}
def font(size):
    if size not in _font_cache:
        for fp in FONT_PATHS:
            if os.path.exists(fp):
                try:
                    _font_cache[size] = ImageFont.truetype(fp, size)
                    return _font_cache[size]
                except Exception:
                    continue
        _font_cache[size] = ImageFont.load_default()
    return _font_cache[size]


def rounded_rect(draw, xy, r, fill):
    x0, y0, x1, y1 = xy
    draw.rectangle([x0+r, y0, x1-r, y1], fill=fill)
    draw.rectangle([x0, y0+r, x1, y1-r], fill=fill)
    draw.pieslice([x0, y0, x0+2*r, y0+2*r], 180, 270, fill=fill)
    draw.pieslice([x1-2*r, y0, x1, y0+2*r], 270, 360, fill=fill)
    draw.pieslice([x0, y1-2*r, x0+2*r, y1], 90, 180, fill=fill)
    draw.pieslice([x1-2*r, y1-2*r, x1, y1], 0, 90, fill=fill)


def pick_icon(text):
    t = text.lower()
    for kw, icon in ICON_KEYWORDS:
        if kw in t:
            return icon
    return "📌"


def extract_title(visual):
    m = re.search(r'["\u201c]([^"\u201d]+)["\u201d]', visual)
    if m:
        return m.group(1).strip()
    cleaned = re.sub(
        r'(Title\s*Card|Outro\s*Card|Intro\s*Card|Screen\s*recording|'
        r'Animation|Graphic|Cursor|Logo|Card|A\s+(tip|graphic)\s+(or|showing))\s*'
        r'(of|or|showing|shifts?\s*to?|moves?\s*to?|navigates?\s*to?|'
        r'clicks?\s*on?|types?\s*into?|goes?\s*back\s*to?|appears?\s*with?|'
        r'with|and)?\s*(the\s+)?',
        '', visual, flags=re.IGNORECASE
    ).strip()
    cleaned = re.sub(r'\s+', ' ', cleaned).strip(' .,;:"\'-')
    if len(cleaned) > 55:
        cleaned = cleaned[:52] + "..."
    return cleaned if cleaned else "Overview"


def wrap_text(text, width=50, max_lines=7):
    if not text:
        return ""
    lines = []
    for s in re.split(r'(?<=[.!?])\s+', text):
        s = s.strip()
        if not s:
            continue
        lines.extend(textwrap.wrap(s, width=width) if len(s) > width else [s])
    return "\n".join(lines[:max_lines])

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  STEP 1 — PARSE                                                          │
# └────────────────────────────────────────────────────────────────────────────┘

def parse_script(raw):
    scenes = []
    for block in re.split(r'(?=\[Visual)', raw, flags=re.IGNORECASE):
        block = block.strip()
        if not block:
            continue
        vis = re.match(r'\[Visual[:\s]*([^\]]*)\]', block, re.IGNORECASE)
        aud = re.search(r'\[Audio[^\]]*\][:\s]*\s*(.*)', block, re.IGNORECASE | re.DOTALL)
        visual = vis.group(1).strip().strip('"\'') if vis else ""
        narration = re.sub(r'\s+', ' ', aud.group(1)).strip() if aud else ""
        if visual or narration:
            scenes.append({"visual": visual, "narration": narration})
    if not scenes:
        lines = [l.strip() for l in raw.strip().split('\n') if l.strip()]
        cs = max(1, len(lines) // 5)
        for i in range(0, len(lines), cs):
            chunk = lines[i:i+cs]
            scenes.append({"visual": chunk[0], "narration": " ".join(chunk)})
    return scenes

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  STEP 2 — SLIDES DATA                                                    │
# └────────────────────────────────────────────────────────────────────────────┘

def make_slides(scenes):
    slides = []
    n = len(scenes)
    for i, sc in enumerate(scenes):
        v, nar = sc["visual"], sc["narration"]
        is_bookend = any(k in v.lower() for k in ["title card","outro card","intro card","logo","happy"])
        if i == 0 or (i == n-1 and is_bookend):
            title = extract_title(v)
            sub = re.split(r'(?<=[.!?])\s+', nar)[0] if nar else ""
            slides.append({"title": title, "subtitle": sub, "type": "title"})
        elif i == n-1:
            title = extract_title(v)
            if title == "Overview" and nar:
                title = nar.split('.')[0].strip()
            slides.append({"title": title, "subtitle": nar, "type": "title"})
        else:
            slides.append({
                "title": extract_title(v),
                "body": wrap_text(nar),
                "icon": pick_icon(v + " " + nar),
            })
    return slides

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  STEP 3 — RENDER SLIDES                                                  │
# └────────────────────────────────────────────────────────────────────────────┘

def render_slides(slides):
    os.makedirs(SLIDES_DIR, exist_ok=True)
    paths = []
    total = len(slides)
    for i, sl in enumerate(slides):
        bg = BG_COLORS[i % len(BG_COLORS)]
        img = Image.new("RGB", (WIDTH, HEIGHT), bg)
        draw = ImageDraw.Draw(img)

        if sl.get("type") == "title":
            draw.rectangle([0, 0, WIDTH, 8], fill=ACCENT)
            draw.rectangle([0, HEIGHT-8, WIDTH, HEIGHT], fill=ACCENT)
            title = sl["title"]
            if len(title) > 35:
                w = title.split(); mid = len(w)//2
                title = " ".join(w[:mid]) + "\n" + " ".join(w[mid:])
            lines = title.split("\n")
            sy = (HEIGHT - len(lines)*80 - 60) // 2
            for j, ln in enumerate(lines):
                bb = draw.textbbox((0,0), ln, font=font(64))
                draw.text(((WIDTH-(bb[2]-bb[0]))//2, sy+j*80), ln, fill="#ffffff", font=font(64))
            if sl.get("subtitle"):
                sub = sl["subtitle"][:70]
                bb = draw.textbbox((0,0), sub, font=font(32))
                draw.text(((WIDTH-(bb[2]-bb[0]))//2, sy+len(lines)*80+30), sub, fill=ACCENT, font=font(32))
        else:
            draw.rectangle([0, HEIGHT-4, WIDTH, HEIGHT], fill=ACCENT)
            rounded_rect(draw, (100, 70, WIDTH-100, 170), 12, HEADER_BG)
            draw.rectangle([100, 70, 110, 170], fill=ACCENT)
            t = sl["title"][:45]
            draw.text((140, 90), t, fill="#ffffff", font=font(44))
            if sl.get("icon"):
                try: draw.text((WIDTH-180, 78), sl["icon"], font=font(64))
                except: pass
            if sl.get("body"):
                y = 220
                for ln in sl["body"].split("\n"):
                    if not ln.strip(): y += 12; continue
                    draw.text((160, y), ln, fill="#c0c0e0", font=font(28))
                    y += 42
            pg = f"{i+1} / {total}"
            bb = draw.textbbox((0,0), pg, font=font(20))
            draw.text((WIDTH-(bb[2]-bb[0])-40, HEIGHT-40), pg, fill="#666680", font=font(20))

        p = os.path.join(SLIDES_DIR, f"slide{i+1}.png")
        img.save(p, "PNG")
        paths.append(p)
        print(f"    slide{i+1}.png  →  {sl.get('title','')[:50]}")
    return paths

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  STEP 4 — GENERATE AUDIO                                                 │
# └────────────────────────────────────────────────────────────────────────────┘

def generate_audio(scenes):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    parts = []
    for sc in scenes:
        t = sc["narration"].strip()
        if t:
            if not t.endswith(('.','!','?')): t += '.'
            parts.append(t)
    full = " ".join(parts)
    if not full.strip():
        raise ValueError("No narration text found!")
    tts = gTTS(full, lang="en", slow=False)
    tts.save(AUDIO_PATH)
    print(f"  Audio: {AUDIO_PATH}")

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  STEP 5 — BUILD VIDEO                                                    │
# └────────────────────────────────────────────────────────────────────────────┘

def get_audio_duration(path):
    """Duration in seconds. ffprobe first; if it fails (some gTTS MP3s), parse ffmpeg -i."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Audio not found: {path}")
    if os.path.getsize(path) == 0:
        raise ValueError(f"Audio file is empty: {path}")

    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True,
    )
    if r.returncode == 0:
        out = r.stdout.strip()
        if out and out != "N/A":
            try:
                return float(out)
            except ValueError:
                pass

    r2 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", path],
        capture_output=True, text=True,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", r2.stderr)
    if m:
        h, mn, sec = int(m.group(1)), int(m.group(2)), float(m.group(3))
        return h * 3600 + mn * 60 + sec

    err = (r.stderr or r.stdout or "").strip() or "(no ffprobe output)"
    tail = (r2.stderr or "")[-1200:]
    raise RuntimeError(
        f"Could not read audio duration for {path}.\n"
        f"ffprobe: {err}\nffmpeg -i (tail):\n{tail}"
    )


def build_video(slide_paths):
    dur = get_audio_duration(AUDIO_PATH)

    per = dur / len(slide_paths)
    print(f"  Audio: {dur:.1f}s | Slides: {len(slide_paths)} | Per slide: {per:.1f}s")

    concat = os.path.join(OUTPUT_DIR, "concat_list.txt")
    with open(concat, "w") as f:
        for sp in slide_paths:
            f.write(f"file '{sp}'\nduration {per:.2f}\n")
        f.write(f"file '{slide_paths[-1]}'\n")

    r = subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat,
        "-i", AUDIO_PATH,
        "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-vf", "fps=25,scale=1920:1080:force_original_aspect_ratio=decrease,"
               "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
        "-shortest", "-movflags", "+faststart", VIDEO_PATH,
    ], capture_output=True, text=True)

    if r.returncode != 0:
        print(f"  FFmpeg error:\n{r.stderr[-500:]}")
        raise RuntimeError("FFmpeg failed")

    mb = os.path.getsize(VIDEO_PATH) / (1024*1024)
    print(f"  Video: {VIDEO_PATH} ({mb:.1f} MB)")

# ┌────────────────────────────────────────────────────────────────────────────┐
# │  RUN                                                                      │
# └────────────────────────────────────────────────────────────────────────────┘

def run_pipeline(script_text):
    """
    Run the full video generation pipeline for a given script.
    """
    # CLEAR PREVIOUS OUTPUTS
    if os.path.exists(OUTPUT_DIR):
        print(f"Cleaning up previous output in {OUTPUT_DIR}...")
        shutil.rmtree(OUTPUT_DIR)
    
    os.makedirs(SLIDES_DIR, exist_ok=True)
    print("\n" + "="*60)
    print("   GEMINI SCRIPT  →  VIDEO")
    print("="*60)

    print("\n── 1/5 Parse script")
    scenes = parse_script(script_text)
    print(f"   {len(scenes)} scenes found")

    print("\n── 2/5 Generate slide data")
    slides = make_slides(scenes)
    print(f"   {len(slides)} slides")

    print("\n── 3/5 Render slide images")
    paths = render_slides(slides)

    print("\n── 4/5 Generate narration audio")
    generate_audio(scenes)

    print("\n── 5/5 Build video")
    build_video(paths)

    print("\n" + "="*60)
    print(f"   DONE → {VIDEO_PATH}")
    print("="*60 + "\n")


if __name__ == "__main__":
    run_pipeline(GEMINI_SCRIPT)
