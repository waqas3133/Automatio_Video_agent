# Script-to-Video Studio 🎬

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-Ready-green.svg?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-2.0-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Edge TTS](https://img.shields.io/badge/Edge%20TTS-300%2B%20Voices-orange.svg)](https://github.com/rany2/edge-tts)
[![Groq Whisper](https://img.shields.io/badge/Groq-Whisper%20v3-red.svg)](https://groq.com/)

> An autonomous **Script-to-Video** production platform that transforms any pasted narration script into a fully mastered, professional video—complete with synthetic voice narration, AI-generated scene imagery, dynamic pacing, word-level animated captions, Ken Burns pan/zoom motion, and FFmpeg video assembly.

---

## 🌟 Key Features

* **300+ Edge TTS Voices with Live Audio Previews**:
  Integrated voice browser allowing real-time searching, language filtering, and on-demand audio preview playback across 300+ Microsoft Edge neural voices with zero API cost. Includes intelligent auto-selection matching script tone.
* **Multi-Provider AI Image Engine**:
  * **Agnes AI (Default)**: Rapid, high-detail generation powered by `agnes-image-2.1-flash`.
  * **Pollinations AI**: Free community Flux generation without hard quotas.
  * **Hugging Face**: High-fidelity `FLUX.1-schnell` inference via official client.
  * Curated visual styles: *Cinematic*, *Realistic*, *Vintage/Documentary*, *Illustrated/Animated*, and *Minimalist*.
* **Groq Whisper Word-Level Animated Captions**:
  Transcribes voiceover audio via Groq's high-speed `whisper-large-v3-turbo` model and burns in styled Advanced SubStation Alpha (`.ass`) karaoke subtitles with golden active-word highlighting (`#FFD700`) on white inactive text.
* **Dynamic Image Count & Non-Linear Pacing Ramp**:
  Dynamically calculates the exact number of visual scene shots required based on actual audio duration (clamped by configurable bounds). Implements a dramatic fast-start / slow-end pacing ramp (shorter durations at the start to hook viewers, longer sustained shots toward the climax).
* **Ken Burns Camera Motion**:
  Applies smooth zoom-in and occasional zoom-out camera motion filters to static shots, preventing visual fatigue and maintaining documentary momentum.
* **Landscape & Vertical Aspect Ratios**:
  One-click switching between **Landscape (16:9 - 1280x720)** for standard YouTube long-form videos and **Vertical (9:16 - 720x1280)** for YouTube Shorts, Instagram Reels, and TikTok.
* **Real-Time Live Telemetry Web Dashboard**:
  FastAPI server paired with Server-Sent Events (SSE) that streams live percentage progress, active phase highlights, elapsed time, and heartbeats to a dark-mode, glassmorphic UI.
* **Smart Phase Caching & Resume**:
  Every pipeline phase writes its state to disk. If a run is interrupted or re-triggered, existing voiceovers, scene images, and transcripts are reused automatically rather than re-spent.

---

## 🔄 How It Works

The platform operates as a deterministic 5-phase sequential assembly pipeline:

```mermaid
flowchart TD
    A[📄 Raw Narration Script Ingestion] --> B[🎙️ Phase 1: Voiceover Synthesis<br/>Edge TTS 300+ Voices]
    B --> C[⏱️ Dynamic Pacing & Shot Count Calculation]
    C --> D[🎨 Phase 2: Visual Scene Imagery<br/>Agnes AI / Pollinations / FLUX]
    B --> E[💬 Phase 3: Word-Level Subtitles<br/>Groq Whisper Large v3 Turbo]
    D & E --> F[🎬 Phase 4: FFmpeg Video Assembly<br/>Ken Burns Zoom + Concat + Subtitle Burn-In]
    F --> G[🚀 Final Master MP4 Video<br/>output/project_slug/final_video.mp4]
```

### Pipeline Overview:
1. **Script Ingestion**: Validates word count, cleans markdown artifacts, detects optional section markers (e.g. `[HOOK]`, `[SETUP]`), and saves clean text.
2. **Voiceover Synthesis**: Streams audio via Microsoft Edge TTS with rate validation, chunk buffering, and MP3 mastering.
3. **Pacing Ramp**: Measures exact voiceover duration, computes shot list count, and assigns custom on-screen durations across scenes.
4. **Scene Image Generation**: Generates sequential visual prompts via LLM shot breakdown, then synthesizes images in parallel with error fallback.
5. **Caption Generation**: Transcribes audio with word-level timestamps via Groq Whisper and formats `.ass` karaoke subtitles.
6. **Video Assembly**: Renders individual clips with Ken Burns zoom filters in a memory-safe loop, joins them via FFmpeg Concat Demuxer, and burns in subtitles with audio muxing.

---

## 💻 System Requirements

* **Operating System**: Windows 10/11, macOS, or Linux.
* **Python**: Python 3.10 or higher.
* **FFmpeg**: Installed and accessible in your system `PATH` (the project also auto-detects FFmpeg via `imageio-ffmpeg`).
* **Network**: Active broadband Internet connection for API communication (Edge TTS, Groq Whisper, and image generation APIs).

> **Hardware Note**: Tested and verified on a low-spec, CPU-only laptop (**Intel Core i5, 8GB RAM, integrated GPU, No dedicated GPU**). All heavy AI generation (voice synthesis, scene rendering, speech transcription) executes remotely through cloud APIs, and local FFmpeg rendering processes one clip at a time to prevent memory spikes.

---

## 📦 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/script-to-video-studio.git
cd script-to-video-studio
```

### 2. Create & Activate a Virtual Environment
```bash
# Windows (PowerShell / Command Prompt)
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Required Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy the template file to create your local `.env`:
```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```
Open `.env` in a text editor and add your API keys (see [API Keys & Providers](#-api-keys--providers) below).

---

## 🔑 API Keys & Providers

All core AI models are cloud-hosted. The table below details what is required:

| Service | Used For | Where to Get | Free Tier Availability & Limits |
| :--- | :--- | :--- | :--- |
| **Microsoft Edge TTS** | Voiceover synthesis (300+ voices) | Built-in | **100% Free** — No account or API key needed. |
| **Groq Cloud** | Whisper transcription (`whisper-large-v3-turbo`) & scene prompting | [Groq Console](https://console.groq.com/keys) | **Free tier available** — Fast inference with generous daily tokens. |
| **Agnes AI** (Default) | Primary scene image generation (`agnes-image-2.1-flash`) | [Agnes AI Portal](https://apihub.agnes-ai.com/) | **Free tier available** — High speed and high quality. |
| **Pollinations AI** | Alternative scene image generation (Flux) | [Pollinations](https://pollinations.ai/) | **Free to use** — Open access; queue can be slower during peak hours. |
| **Hugging Face** | FLUX Schnell image generation (`FLUX.1-schnell`) | [HF Tokens](https://huggingface.co/settings/tokens) | **Free tier available** — Note: Free monthly serverless credits are limited (~100–150 images/mo). |
| **Google Gemini** | Fallback script analysis | [Google AI Studio](https://aistudio.google.com/app/apikey) | **Free tier available** — Standard developer rate limits. |

---

## 🚀 Usage

### Option 1: 1-Click Launch on Windows
Double-click the included batch launcher:
```text
start_studio.bat
```
This automatically activates your virtual environment, checks dependencies, launches the server, and opens your default browser at `http://localhost:8000`.

### Option 2: Launch via Command Line
```bash
python web_ui.py
```
Then navigate to:
```text
http://localhost:8000
```

### In the Web Studio:
1. Enter a **Project Name** (e.g. `Ancient Rome Secrets`).
2. Paste your **Narration Script** (any length; plain text or structured with section tags).
3. Select your **Visual Style** (*Cinematic*, *Realistic*, *Vintage/Doc*, *Illustrated*, or *Minimalist*).
4. Choose an **Image Provider** (*Agnes AI*, *Pollinations*, or *Hugging Face*).
5. Pick a **Narrator Voice** from the interactive 300+ voice browser (or leave as *Auto* to let the system select based on style). Use the play button to preview voice audio.
6. Select your **Format** (*Landscape 16:9* or *Vertical 9:16*).
7. Click **🚀 Start Production** and watch real-time phase telemetry. Once complete, preview and download your master MP4 directly in your browser.

### Option 3: CLI Production Pipeline
You can also run headless production directly from your terminal:
```bash
python agent.py --project-name "RomeDocumentary" --script-file "my_script.txt" --style "Vintage/Documentary" --format "landscape" --provider "agnes"
```

CLI Arguments:
* `--project-name`: Name of the production (used for output folder).
* `--script`: Raw script text string.
* `--script-file`: Path to a `.txt` file containing the narration script.
* `--style`: Visual style name (`Cinematic`, `Realistic`, `Vintage/Documentary`, `Illustrated/Animated`, `Minimalist`).
* `--format`: Aspect ratio (`landscape` for 16:9, `vertical` for 9:16).
* `--voice`: Specific Edge TTS Voice ID (e.g., `en-US-ChristopherNeural`) or `Auto`.
* `--provider`: Image provider (`agnes`, `pollinations`, `huggingface`).
* `--config`: Path to custom YAML configuration (defaults to `config.yaml`).

---

## ⚙️ Configuration (`config.yaml`)

Key pipeline settings can be tuned inside [`config.yaml`](config.yaml):

```yaml
channel:
  words_per_minute: 137             # Base narration speed estimate

pacing:
  target_avg_seconds_per_image: 7.0 # Target average on-screen duration per image
  min_images: 20                    # Minimum images clamp for short scripts
  max_images: 220                   # Maximum images clamp for long-form scripts (20+ min)
  start_end_ratio: 3.5              # Pacing ramp: ratio of ending image duration vs. hook duration
  zoom_out_frequency: 4             # Apply zoom-out every Nth clip (default is zoom-in)
  min_duration_for_zoom_out: 5.0     # Only allow zoom-out on clips >= 5.0s to avoid visual zig-zag

captions:
  font: "Montserrat"                # Subtitle typeface
  font_size: 32                     # Base font size (adjusted automatically for vertical)
  active_word_color: "#FFD700"       # Gold active spoken word highlight
  inactive_word_color: "#FFFFFF"     # White for inactive spoken words
  outline_color: "#000000"           # High-contrast outline
  words_per_group: 4                 # Number of words displayed on screen at once
  margin_vertical: 65                # Bottom margin offset in pixels

video:
  fps: 24                           # Standard cinematic framerate
  ffmpeg_preset: "veryfast"         # CPU-optimized encoding preset ('ultrafast', 'veryfast', 'medium')
  output_resolution: "1280x720"     # Base 16:9 resolution (720x1280 for vertical)
  zoom_intensity: 1.15              # Maximum Ken Burns scale factor (1.15 = 15% zoom)
  background_music_volume: 0.08     # Volume leveling for optional audio in assets/music/
```

---

## 📁 Project Structure

```text
Automation_Agent/
├── agent.py                 # Core production orchestrator coordinating all 5 phases
├── web_ui.py                # FastAPI dashboard server & SSE telemetry streaming endpoint
├── config.yaml              # Central production settings, pacing formulas, and subtitle styles
├── requirements.txt         # Python package dependencies
├── start_studio.bat         # 1-Click Windows launch script
├── .env.example             # Clean environment variable template with placeholder keys
├── .gitignore               # Excludes secrets, output directories, and local media caches
├── templates/
│   └── index.html           # Single-page dashboard interface (styling, audio previewer, telemetry)
├── modules/
│   ├── __init__.py          # Python package initializer
│   ├── script_ingest.py     # Ingests, normalizes, and validates user narration scripts
│   ├── tts_gen.py           # Edge TTS audio streaming, 300+ voice catalog, and audio stitching
│   ├── image_gen.py         # Multi-provider image generator (Agnes, Pollinations, Hugging Face)
│   ├── caption_gen.py       # Groq Whisper transcription and animated ASS subtitle generator
│   ├── video_assembler.py   # FFmpeg Ken Burns rendering, concat demuxer, and audio/subtitle muxing
│   ├── progress_tracker.py  # Thread-safe telemetry state manager for live UI updates
│   ├── script_gen.py        # Legacy autonomous corporate scandal LLM generator (archived)
│   └── seo_gen.py           # Legacy SEO metadata & thumbnail generator (archived)
├── assets/
│   └── music/               # Directory for optional background audio tracks (.gitkeep preserved)
├── static/
│   ├── img/                 # UI icons and placeholder graphics
│   └── voice_previews/      # On-demand cached MP3 samples for voice browser (.gitkeep preserved)
└── output/                  # Target folder for generated project deliverables (.gitkeep preserved)
```

---

## 📤 Output Deliverables

When a production finishes, all generated assets are organized inside `output/<project_slug>/`:

```text
output/ancient_rome_secrets/
├── script.txt               # Normalized, cleaned narration script
├── voiceover.mp3            # Master synchronized narration audio track
├── images/                  # All generated scene illustration files
│   ├── scene_000.png
│   ├── scene_001.png
│   └── ...
├── captions.ass             # Timed ASS subtitle file with active-word gold karaoke styling
└── final_video.mp4          # Complete master video (ready for publishing)
```

---

## 🛠️ Troubleshooting

### 1. Port 8000 Already in Use
If the studio reports `[Errno 10048] address already in use`:
* Ensure no previous terminal or background Python process is still running.
* **On Windows**:
  ```cmd
  netstat -ano | findstr :8000
  taskkill /PID <PID_NUMBER> /F
  ```
* **On macOS / Linux**:
  ```bash
  lsof -i :8000
  kill -9 <PID>
  ```
* Always terminate the server cleanly using `Ctrl + C` in the terminal.

### 2. Groq Whisper Network or SSL Timeouts
* If caption generation times out on long scripts (>15 minutes), verify your network connection.
* Large audio files (>24MB) are automatically split and processed in chunks, but an unstable connection can drop an HTTP request. Re-running the pipeline will pick up from the existing voiceover without re-generating audio.

### 3. FFmpeg Not Found in System PATH
* The application utilizes `imageio-ffmpeg` to automatically discover or provide a standalone FFmpeg binary. If your system cannot locate FFmpeg, download it from [ffmpeg.org](https://ffmpeg.org/download.html) and add its `bin/` directory to your operating system's `PATH`.

### 4. CPU Encoding Performance
* On older multi-core CPUs without hardware acceleration, assembling 100+ high-resolution Ken Burns clips may take 5–15 minutes.
* To speed up rendering, keep `ffmpeg_preset: "veryfast"` in `config.yaml`. Avoid using `veryslow` or `placebo` presets on CPU-only machines.

---

## ⚠️ Known Limitations

1. **Text Within AI Images**: AI image models (Flux, Agnes) may occasionally produce garbled or illegible typography if script prompts request specific textual signage.
2. **CPU Rendering Duration**: Without an NVENC/CUDA-capable GPU, local video rendering times scale with the duration of the video.
3. **Third-Party API Free Tiers**: Free tier allowances and rate limits on external services (Hugging Face, Groq, Pollinations) are managed by their respective providers and subject to policy updates.

---

## 🛡️ Responsible Use & Content Integrity

* **Illustrative Labeling**: AI-generated visual depictions of historical figures, real events, or locations are synthetic artistic interpretations and should be presented as illustrative.
* **Fact-Checking**: Users are responsible for vetting and fact-checking all narration scripts prior to production and publication.

---

## 📄 License

Choose a license (e.g. MIT) before publishing.
