"""
Phase 7 - Web UI Dashboard & Telemetry Server

FastAPI application providing:
- GET / : Web dashboard frontend (templates/index.html)
- POST /start : Start Script-to-Video production pipeline in background worker thread
- GET /progress : Server-Sent Events (SSE) live telemetry stream
- GET /result : Production status and master video metadata
- GET /video : Master MP4 streaming and download
- GET /api/voices : Available FameSpeak voices & languages
"""

import os
import sys
import json
import asyncio
import threading
import logging
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Ensure project root is in sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from modules.progress_tracker import ProgressTracker, global_tracker
from modules.tts_gen import get_edgetts_voices, get_all_edge_voices, generate_voice_preview
from agent import produce_video, load_config, build_runtime_config

# Configure logging
logger = logging.getLogger("uncovered_power.web_ui")
logging.basicConfig(level=logging.INFO, format="[%(asctime)s] [%(levelname)s] %(message)s")

app = FastAPI(
    title="Uncovered Power Script-to-Video Studio",
    description="Local web dashboard and real-time telemetry streaming for automated Script-to-Video generation.",
    version="2.0.0"
)

TEMPLATES_DIR = BASE_DIR / "templates"
INDEX_HTML = TEMPLATES_DIR / "index.html"
STATIC_DIR = BASE_DIR / "static"
STATIC_PREVIEWS_DIR = STATIC_DIR / "voice_previews"
STATIC_PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

# Mount static directory for direct asset serving (including cached voice previews)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# In-memory cache for full voice catalog
_ALL_VOICES_CACHE: Optional[list] = None


class StartRequest(BaseModel):
    project_name: str = Field(..., description="Project Name (used for folder slug)")
    script_text: str = Field(..., description="Full user narration script text")
    visual_style: Optional[str] = Field("Cinematic", description="Visual Style ('Cinematic', 'Realistic', 'Vintage/Documentary', 'Illustrated/Animated', 'Minimalist')")
    image_provider: Optional[str] = Field("agnes", description="Image provider ('agnes', 'pollinations', 'huggingface')")
    voice: Optional[str] = Field("Auto", description="Edge TTS voice ID or 'Auto'")
    language: Optional[str] = Field("Auto", description="Language code / name or 'Auto'")
    format: Optional[str] = Field("landscape", description="Video format ('landscape' 16:9 or 'vertical' 9:16)")


def _run_pipeline_worker(project_name: str, script_text: str, runtime_config: dict):
    """
    Background worker thread function executing the full video pipeline.
    Uses blocking Python threading to ensure FastAPI web event loop remains responsive.
    """
    logger.info(f"Background worker thread started for project: '{project_name}'")
    try:
        produce_video(
            project_name=project_name,
            raw_script_text=script_text,
            config=runtime_config,
            tracker=global_tracker
        )
        logger.info(f"Background worker thread completed successfully for project: '{project_name}'")
    except Exception as e:
        logger.error(f"Error in background production worker: {e}", exc_info=True)
        active_p = global_tracker.active_phase or "assembly"
        global_tracker.mark_error(active_p, str(e))


@app.get("/api/voices")
async def fetch_voices():
    """
    Get curated Microsoft Edge TTS voices and supported languages for frontend dropdowns.
    """
    try:
        return get_edgetts_voices()
    except Exception as e:
        logger.warning(f"Error fetching voices: {e}")
        return {"voices": [], "languages": ["English", "Urdu", "Spanish", "Hindi", "Arabic", "French", "German"]}


@app.get("/api/voices/all")
async def fetch_all_voices(format: Optional[str] = None):
    """
    Get the COMPLETE Microsoft Edge TTS voice catalog (all 300+ voices across all locales).
    Parsed into {id, name, locale, gender, language_display_name, language, friendly_name}.
    Cached in memory for the lifetime of the server.
    """
    global _ALL_VOICES_CACHE
    if _ALL_VOICES_CACHE is None:
        try:
            _ALL_VOICES_CACHE = get_all_edge_voices()
        except Exception as e:
            logger.error(f"Error fetching all edge voices: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Failed to fetch voices catalog: {str(e)}")

    if format in ("dict", "object"):
        languages = sorted(list({v.get("language") for v in _ALL_VOICES_CACHE if v.get("language")}))
        return {"voices": _ALL_VOICES_CACHE, "languages": languages, "total": len(_ALL_VOICES_CACHE)}

    return _ALL_VOICES_CACHE


@app.get("/api/voices/preview/{voice_id}")
async def fetch_voice_preview(voice_id: str):
    """
    Stream or serve the short preview MP3 for an edge-tts voice ID (Content-Type: audio/mpeg).
    Generates preview on-demand and caches to static/voice_previews/{voice_id}.mp3.
    """
    try:
        mp3_path = generate_voice_preview(voice_id)
        if not os.path.exists(mp3_path):
            raise HTTPException(status_code=404, detail=f"Preview could not be generated for voice '{voice_id}'.")
        return FileResponse(
            mp3_path,
            media_type="audio/mpeg",
            filename=f"{voice_id}.mp3",
            headers={"Accept-Ranges": "bytes"}
        )
    except Exception as e:
        logger.error(f"Error generating preview for voice '{voice_id}': {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate voice preview: {str(e)}")



@app.get("/", response_class=FileResponse)
async def serve_dashboard():
    """
    Serve the single-page HTML/CSS/JS web dashboard.
    """
    if not INDEX_HTML.exists():
        raise HTTPException(status_code=404, detail="Dashboard index.html template not found.")
    return FileResponse(str(INDEX_HTML), media_type="text/html")


@app.post("/start")
async def start_production(payload: StartRequest):
    """
    Initiate Script-to-Video production in a background thread.
    Enforces a single concurrent production run to protect CPU/RAM resources.
    """
    if global_tracker.is_running:
        return JSONResponse(
            status_code=409,
            content={
                "error": "A video production is already currently running. Please wait for it to complete."
            }
        )

    project_name = (payload.project_name or "").strip()
    script_text = (payload.script_text or "").strip()

    if not project_name:
        raise HTTPException(status_code=400, detail="Please enter a Project Name.")

    if not script_text:
        raise HTTPException(status_code=400, detail="Please paste your narration script.")

    # Quick word count check
    words = script_text.split()
    if len(words) < 50:
        raise HTTPException(
            status_code=400,
            detail=f"Script is too short ({len(words)} words). Please provide a complete narration script of at least 50 words."
        )

    base_config = load_config(str(BASE_DIR / "config.yaml"))
    overrides = {
        "project_name": project_name,
        "visual_style": payload.visual_style or "Cinematic",
        "image_provider": payload.image_provider or "agnes",
        "voice": payload.voice or "Auto",
        "language": payload.language or "Auto",
        "format": payload.format or "landscape"
    }
    runtime_config = build_runtime_config(base_config, overrides)

    global_tracker.start_production(
        project_name=project_name,
        visual_style=payload.visual_style or "Cinematic",
        format_name=(payload.format or "landscape").capitalize()
    )

    worker_thread = threading.Thread(
        target=_run_pipeline_worker,
        args=(project_name, script_text, runtime_config),
        daemon=True
    )
    worker_thread.start()

    return {
        "status": "started",
        "project_name": project_name,
        "message": f"Script-to-Video production pipeline initiated for '{project_name}'."
    }


@app.get("/progress")
async def sse_progress(request: Request):
    """
    Server-Sent Events (SSE) endpoint streaming real-time ProgressTracker state every 1 second.
    """
    async def event_generator():
        while True:
            if await request.is_disconnected():
                break

            state_snapshot = global_tracker.get_state()
            yield f"data: {json.dumps(state_snapshot)}\n\n"
            await asyncio.sleep(1.0)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@app.get("/result")
async def get_result():
    """
    Get the status and path of the finished master video.
    """
    state = global_tracker.get_state()
    return {
        "is_running": state["is_running"],
        "final_video_path": state["final_video_path"],
        "error_message": state["error_message"],
        "elapsed_seconds": state["elapsed_seconds"],
        "overall_percent": state["overall_percent"]
    }


@app.get("/video")
async def get_video():
    """
    Stream or download the finished final_video.mp4.
    """
    final_path = global_tracker.final_video_path
    if not final_path:
        # Fallback to any recent finished video
        output_base = BASE_DIR / "output"
        candidate_videos = list(output_base.glob("*/final_video.mp4")) if output_base.exists() else []
        if candidate_videos:
            final_path = str(sorted(candidate_videos, key=os.path.getmtime, reverse=True)[0])
        else:
            raise HTTPException(status_code=404, detail="No completed video found yet.")

    path_obj = Path(final_path)
    if not path_obj.exists():
        raise HTTPException(status_code=404, detail=f"Video file not found at: {final_path}")

    return FileResponse(
        str(path_obj),
        media_type="video/mp4",
        filename=path_obj.name
    )


if __name__ == "__main__":
    print("=" * 70)
    print("[*] UNCOVERED POWER STUDIO - SCRIPT-TO-VIDEO SERVER")
    print("=" * 70)
    print("[-] Dashboard URL : http://127.0.0.1:8000")
    print("[-] Telemetry SSE : http://127.0.0.1:8000/progress")
    print("=" * 70)
    uvicorn.run("web_ui:app", host="127.0.0.1", port=8000, log_level="info")
