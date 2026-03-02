import json
from pathlib import Path
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from backend.models.schemas import ProcessRequest, UploadRequest
from backend.services import youtube_upload
from backend.services.settings_service import PROJECT_ROOT
from backend.services.supabase_client import get_current_user, get_supabase
from backend.services.transcript import extract_video_id
from backend.tasks.process_video import process_video_task

router = APIRouter()


def _resolve_output_base(video_id: str, project_output_dir: Optional[str]) -> Path:
    out_dir = project_output_dir or "output"
    path = Path(out_dir)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path / video_id


@router.post("/process")
def process_video(body: ProcessRequest, user_id: UUID = Depends(get_current_user)):
    """Create job and enqueue processing. Returns job_id for polling."""
    video_id = extract_video_id(body.video_url)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    supabase = get_supabase()
    row = (
        supabase.table("jobs")
        .insert(
            {
                "user_id": str(user_id),
                "video_url": body.video_url,
                "status": "pending",
            }
        )
        .execute()
    )
    if not row.data or len(row.data) == 0:
        raise HTTPException(status_code=500, detail="Failed to create job")
    job_id = str(row.data[0]["id"])
    process_video_task.delay(job_id, str(user_id), body.video_url)
    return {"job_id": job_id}


@router.get("/jobs/{job_id}")
def get_job(job_id: str, user_id: UUID = Depends(get_current_user)):
    """Return job status and result. Only own jobs."""
    supabase = get_supabase()
    row = (
        supabase.table("jobs")
        .select("*")
        .eq("id", job_id)
        .eq("user_id", str(user_id))
        .maybe_single()
        .execute()
    )
    if not row.data:
        raise HTTPException(status_code=404, detail="Job not found")
    return row.data


@router.post("/process/upload")
def upload_to_youtube(body: UploadRequest, user_id: UUID = Depends(get_current_user)):
    if body.job_id:
        supabase = get_supabase()
        row = (
            supabase.table("jobs")
            .select("result")
            .eq("id", body.job_id)
            .eq("user_id", str(user_id))
            .maybe_single()
            .execute()
        )
        if not row.data or not row.data.get("result"):
            raise HTTPException(status_code=404, detail="Job not found or not completed")
        result = row.data["result"]
        output_dir = Path(result.get("output_dir", ""))
        if not output_dir.exists():
            raise HTTPException(status_code=404, detail="Job output no longer available")
        base = output_dir
    else:
        base = _resolve_output_base(body.video_id, body.project_output_dir)
    metadata_dir = base / "metadata"
    srt_dir = base / "srt"
    if not metadata_dir.exists():
        raise HTTPException(status_code=404, detail="Run /process first for this video")
    title = body.title or (metadata_dir / "title.txt").read_text(encoding="utf-8")
    description = body.description or (metadata_dir / "description.txt").read_text(encoding="utf-8")
    tags = body.tags
    if tags is None:
        tags = json.loads((metadata_dir / "tags.json").read_text(encoding="utf-8"))
    srt_ru = srt_dir / "subtitles_ru.srt"
    srt_en = srt_dir / "subtitles_en.srt"
    if not srt_ru.exists() or not srt_en.exists():
        raise HTTPException(status_code=404, detail="SRT files not found")
    youtube_upload.upload_metadata_and_captions(
        video_id=body.video_id,
        title=title,
        description=description,
        tags=tags,
        srt_ru_path=srt_ru,
        srt_en_path=srt_en,
        user_id=user_id,
    )
    return {"status": "ok", "video_id": body.video_id}
