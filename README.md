# VANTHRO ALL-IN-ONE MEDIA DOWNLOADER API

A **production-oriented**, modular FastAPI service for extracting metadata and
downloading publicly available media across **50+ supported platforms**.

Developed by **VANTHRO**.

---

## Features

- 🎯 Unified endpoints for **info, formats, download, proxied file, and audio**
- 🧩 Modular extractor engine backed by **yt-dlp** (50+ platforms targeted)
- ⚡ Async request handling with **FastAPI + HTTPX**
- 🎬 **FFmpeg** powered MP3 conversion
- 🔒 **SSRF & private IP blocking**
- ⏱️ **Size, timeout, and rate limits**
- 🧹 **Automatic temp file cleanup**
- 🚀 **One-click Render deployment** (includes `render.yaml` + `Dockerfile`)
- 📖 **Interactive Swagger UI** at `/docs`

---

## Supported Platforms (target)

| Category        | Platforms |
|-----------------|-----------|
| Social Media    | Facebook, Facebook Reels, Facebook Stories, Instagram, Reels, Stories, TikTok, TikTok Slideshows, X / Twitter, Reddit, Threads, Pinterest, Snapchat (public), Tumblr, VK, OK.ru |
| Video           | YouTube, YouTube Shorts, Dailymotion, Vimeo, Twitch, Kick, Rumble, Bilibili, Streamable, TED, Internet Archive |
| Messaging/Other | Telegram (public), WhatsApp (user-supplied), Discord (authorized) |
| Audio           | SoundCloud, Bandcamp, Mixcloud, Audiomack, other yt-dlp supported audio |

> ⚠️ VANTHRO uses **yt-dlp's extractor engine**. This means *additional sites*
> supported by yt-dlp may also work even if not listed. **50+ platforms is a
> target, not a guarantee.** Behaviour may change when platforms update their
> internal APIs.

---

## Project Structure

```
vanthro-media-downloader/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── schemas.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── info.py
│   │   ├── download.py
│   │   ├── formats.py
│   │   └── platforms.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── extractor.py
│   │   ├── downloader.py
│   │   └── platform_detector.py
│   └── utils/
│       ├── __init__.py
│       ├── validators.py
│       └── cleanup.py
├── requirements.txt
├── render.yaml
├── Dockerfile
├── .gitignore
└── README.md
```

---

## Installation (local)

### Prerequisites

- **Python 3.12+**
- **FFmpeg** on `PATH`
  ```bash
  # macOS
  brew install ffmpeg
  # Ubuntu / Debian
  sudo apt-get update && sudo apt-get install -y ffmpeg
  # Windows (via chocolatey)
  choco install ffmpeg
  ```

### Steps

```bash
git clone https://github.com/<your-username>/vanthro-media-downloader.git
cd vanthro-media-downloader

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install --upgrade pip
pip install -r requirements.txt

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Visit:
- API root: <http://localhost:8000/>
- Swagger: <http://localhost:8000/docs>
- Health: <http://localhost:8000/api/health>

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `VANTHRO_MAX_DOWNLOAD_SIZE_MB` | `200` | Max file size downloaded via `/api/file` |
| `VANTHRO_MAX_PROCESSING_SECONDS` | `180` | Per-request extraction/download timeout |
| `VANTHRO_TEMP_TTL_SECONDS` | `600` | Temp file retention window |
| `VANTHRO_RATE_LIMIT` | `30/minute` | Default API rate limit per IP |
| `VANTHRO_ENVIRONMENT` | `development` | `production` / `development` |
| `VANTHRO_DEBUG` | `false` | Verbose error messages |

---

## API Endpoint Examples

### `GET /api/info`

```bash
curl "http://localhost:8000/api/info?url=https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

```json
{
  "success": true,
  "platform": "YouTube",
  "title": "Rick Astley - Never Gonna Give You Up (Official Video)",
  "thumbnail": "https://i.ytimg.com/vi/dQw4w9WgXcQ/maxresdefault.jpg",
  "duration": 213,
  "formats": [],
  "download_url": null,
  "message": "Media information retrieved",
  "extra": {
    "uploader": "Rick Astley",
    "upload_date": "20091025",
    "view_count": 1600000000,
    "webpage_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "extractor": "Youtube",
    "is_live": false,
    "format_count": 42
  }
}
```

### `GET /api/formats`

```bash
curl "http://localhost:8000/api/formats?url=https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

```json
{
  "success": true,
  "platform": "YouTube",
  "title": "...",
  "video_formats": [
    {"format_id": "137", "ext": "mp4", "resolution": "1080p", "height": 1080, "fps": 30, "vcodec": "avc1", "acodec": "none", "bitrate_kbps": 4345, "filesize_bytes": 115000000, "note": "1080p", "protocol": "https"}
  ],
  "audio_formats": [
    {"format_id": "140", "ext": "m4a", "resolution": "audio-only", "height": null, "fps": null, "vcodec": "none", "acodec": "mp4a.40.2", "bitrate_kbps": 128, "filesize_bytes": 3400000, "note": "medium", "protocol": "https"}
  ],
  "video_count": 12,
  "audio_count": 4,
  "message": "Formats retrieved"
}
```

### `GET /api/download`

```bash
curl "http://localhost:8000/api/download?url=https://www.youtube.com/watch?v=dQw4w9WgXcQ&quality=720"
```

```json
{
  "success": true,
  "platform": "YouTube",
  "title": "...",
  "thumbnail": "https://...",
  "duration": 213,
  "formats": [],
  "download_url": "https://rr2---sn-....googlevideo.com  "download_url": "https://rr3---sn-....googlevideo.com/videoplayback?...",
  "message": "Direct download URL resolved"
}