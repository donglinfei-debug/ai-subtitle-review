# 🎬 AI Subtitle Proofreading Tool

> Upload audio/video → Automatic Speech Recognition → AI Semantic Review → Manual Proofreading → Export SRT

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📖 Overview

### The Problem

Creating bilingual subtitles or processing audio/video transcription is often a fragmented workflow:

- **ASR tools** output raw text only — homophone errors and broken sentences require extensive manual cleanup
- **Manual proofreading** is slow and lacks audio-video synchronization
- **AI review tools** are mostly standalone apps that don't integrate into existing workflows

### The Solution

An all-in-one subtitle workbench: upload audio/video → Alibaba Cloud fun-asr automatic recognition → DeepSeek AI semantic review with issue marking → three-column comparison UI for manual proofreading → SRT export. **ASR + AI Review + Manual Polish** in one closed loop.

### Who It's For

- **Video creators /自媒体** — Quickly generate timestamped subtitles
- **Translators / Localization professionals** — Audio transcription + AI pre-review to reduce manual effort
- **Podcast producers** — Convert audio to text with subtitle output

---

## ✨ Key Features

| # | Feature | Description |
|:--|:--------|:------------|
| 1 | **End-to-End Workflow** | Upload → ASR → AI Review → Proofread → Export, all in one page |
| 2 | **AI Semantic Review** | DeepSeek automatically detects homophone errors, STT misrecognitions, and unclear phrasing |
| 3 | **Audio-Video Sync** | Player + subtitle highlighting — click a subtitle to jump to that moment in audio |
| 4 | **Three-Column UI** | Original subtitle / Navigation / AI-optimized result side by side for efficient editing |
| 5 | **Standard SRT Export** | One-click export of standard SRT format, ready for video editing software |

---

## 🏗️ Architecture

```
┌──────────┐   ┌────────────┐   ┌───────────┐   ┌──────────┐
│ Video/   │   │ Audio      │   │ fun-asr   │   │ Raw SRT  │
│ Audio    │→│ Extraction  │→│ Speech     │→│ Subtitles│
│ (MP4/MP3)│   │ (ffmpeg)   │   │ Recognition│   │          │
└──────────┘   └────────────┘   └───────────┘   └──────────┘
                                                      │
                                                      ▼
┌──────────┐   ┌────────────┐   ┌───────────┐
│ Export   │←│ Manual     │←│ DeepSeek  │
│ SRT      │   │ Proofread  │   │ Semantic  │
│          │   │ (3-col UI) │   │ Review    │
└──────────┘   └────────────┘   └───────────┘
```

### Tech Stack

| Layer | Technology | Rationale |
|:------|:-----------|:----------|
| **Backend** | Python FastAPI | Lightweight, high-performance, great async support |
| **Speech Recognition** | Alibaba Cloud fun-asr (DashScope) | High accuracy for Chinese, supports long audio |
| **AI Review** | DeepSeek API | Cost-effective, excellent Chinese semantic understanding |
| **Audio Processing** | ffmpeg | Industry standard, supports virtually all formats |
| **Frontend** | Vanilla JavaScript | Zero dependencies, no build step required |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- ffmpeg (added to system PATH)
- Alibaba Cloud DashScope API Key ([free tier](https://dashscope.aliyun.com/))
- DeepSeek API Key ([sign up](https://platform.deepseek.com/))

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/donglinfei-debug/ai-subtitle-review.git
cd ai-subtitle-review

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Edit .env with your API keys
```

### Run

```bash
# Option A: One-click start (Windows)
start.bat

# Option B: Manual start
python backend/server.py
```

Open your browser and navigate to **http://localhost:8015**

---

## 📸 Screenshots

| Step | Screenshot |
|:-----|:-----------|
| Main Interface | ![Main UI](docs/screenshots/2026-06-19_201623.jpg) |
| File Selection & Processing | ![Processing](docs/screenshots/screenshot_preview.png) |
| AI Review Results | ![Review](docs/screenshots/screenshot_final.png) |
| Manual Proofreading & Export | ![Proofreading](docs/screenshots/screenshot_final2.png) |

### Workflow

1. **Select File** — Supports MP4/AVI/MKV/MOV/FLV/MP3/WAV/M4A and other common formats
2. **Start Processing** — Auto-extract audio → Alibaba Cloud fun-asr recognition → SRT generation
3. **AI Review** — Click "LLM Review" to let DeepSeek detect issues (marked in red)
4. **Edit** — Navigate between issues with audio playback assistance, submit corrections
5. **Export SRT** — One-click standard SRT export, ready for any video editor

---

## ⚙️ Configuration

| Variable | Description | Default |
|:---------|:------------|:--------|
| `ALIBABA_API_KEY` | Alibaba Cloud DashScope API Key (for fun-asr) | — |
| `DASHSCOPE_API_KEY` | Same as above (alias) | — |
| `DEEPSEEK_API_KEY` | DeepSeek API Key (for semantic review) | — |

> At minimum, configure both `ALIBABA_API_KEY` and `DEEPSEEK_API_KEY`.

---

## 📁 Project Structure

```
ai-subtitle-review/
├── backend/
│   ├── server.py              # FastAPI backend service
│   ├── subtitle_generator.py  # Subtitle generation (fun-asr engine)
│   ├── subtitle_reviewer.py   # DeepSeek AI review
│   ├── audio_extractor.py     # Audio/video → MP3 extraction
│   └── utils.py               # Utility functions
├── frontend/
│   ├── index.html             # Main page
│   ├── css/style.css          # Layout styles (self-contained)
│   └── js/
│       ├── app.js             # Main logic
│       ├── editor.js          # Subtitle editor
│       └── player.js          # Audio player
├── docs/screenshots/          # Usage screenshots
├── temp/                      # Temp files (gitignored)
├── .env.example               # Configuration template
├── .gitignore
├── LICENSE                    # MIT
├── requirements.txt
├── start.bat                  # Windows one-click launcher
└── README.md                  # This file (English)
```

---

## 🧪 Testing

```bash
# CLI test: generate subtitles from audio
python backend/subtitle_generator.py your_audio.mp3

# CLI test: AI review an existing SRT file
python backend/subtitle_reviewer.py your_subtitles.srt
```

---

## 🛣️ Roadmap

- [x] Audio/video upload + fun-asr speech recognition
- [x] DeepSeek AI semantic review
- [x] Three-column comparison proofreading UI
- [x] SRT export
- [ ] Batch processing (multiple files)
- [ ] Whisper local recognition engine (offline mode)
- [ ] Subtitle translation
- [ ] Multi-language subtitle support

---

## 📄 License

MIT License © 2026 Ryan Dong

---

## 📬 Contact

Ryan Dong — donglinfei@gmail.com

> LinkedIn | Website — Coming Soon
