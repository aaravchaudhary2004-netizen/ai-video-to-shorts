# AI Video to Shorts
<div align="center">
  <img src="./assets/repo-banner.svg" alt="AI Video to Shorts Banner" width="100%" />
</div>

Pipeline in Python (`yt-dlp`, Google GenAI, MediaPipe, and FFmpeg) that downloads source videos, selects highlight segments with Gemini, tracks subjects/faces, and renders `9:16` vertical clips.
---

### `01 // PIPELINE_ARCHITECTURE`

```text
+------------------+     +------------------------+     +-------------------------+     +---------------------+
|  yt-dlp Ingest   | --> |  Gemini Highlight AI   | --> |  MediaPipe Face Track   | --> |   FFmpeg Renderer   |
| (MAX_HEIGHT=720) |     | (Viral Segment JSON)   |     | (Dynamic 9:16 Framing)  |     |  (Vertical MP4 Out) |
+------------------+     +------------------------+     +-------------------------+     +---------------------+
```

---

### `02 // CORE_CAPABILITIES`

| STAGE | ENGINE | TELEMETRY & FUNCTION |
| :--- | :--- | :--- |
| **`INGEST`** | `yt-dlp` + `ejs:github` | Fetches streams capped at `MAX_VIDEO_HEIGHT` (default `720p`) and merges clean MP4 audio/video |
| **`ANALYSIS`** | `google-genai` + `Pydantic` | Analyzes video context and extracts structured high-retention timestamps & hook metadata |
| **`VISION`** | `MediaPipe` + `OpenCV` | Tracks active speaker coordinates frame-by-frame to keep subjects centered in `9:16` |
| **`EXPORT`** | `FFmpeg` | Crops, scales, and encodes ready-to-upload vertical Shorts clips |

---

### `03 // DEPLOYMENT_SEQUENCE`

```powershell
# 1. Clone & activate virtual environment
git clone [https://github.com/aaravchaudhary2004-netizen/ai-video-to-shorts.git](https://github.com/aaravchaudhary2004-netizen/ai-video-to-shorts.git)
cd ai-video-to-shorts
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies & configure API key
pip install -r requirements.txt
Copy-Item .env.example .env
# Set GEMINI_API_KEY="your_api_key" inside .env

# 3. Run pipeline (accepts custom YouTube URL or uses default clip)
python shorts_generator.py "[https://youtu.be/KffYsBqrBVo](https://youtu.be/KffYsBqrBVo)"
```

---

### `04 // ENVIRONMENT_VARIABLES`

| VARIABLE | DEFAULT | DESCRIPTION |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | *Required* | Google Gemini API key for highlight extraction |
| `MAX_VIDEO_HEIGHT` | `720` | Maximum vertical resolution downloaded by `yt-dlp` |
