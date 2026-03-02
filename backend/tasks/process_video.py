import json
import os
from pathlib import Path
from uuid import UUID

from backend.services import claude, srt_generator, transcript
from backend.services import google_drive as gdrive
from backend.services.settings_service import PROJECT_ROOT, load_settings
from backend.services.supabase_client import get_supabase
from backend.services.transcript import extract_video_id

from backend.worker import app

JOBS_DATA_DIR = PROJECT_ROOT / "data" / "jobs"


def _ensure_output_structure(base: Path) -> tuple[Path, Path, Path]:
    srt_dir = base / "srt"
    metadata_dir = base / "metadata"
    srt_dir.mkdir(parents=True, exist_ok=True)
    metadata_dir.mkdir(parents=True, exist_ok=True)
    return srt_dir, base / "thumbnails", metadata_dir


def _write_metadata(metadata_dir: Path, title: str, description: str, tags: list[str]) -> None:
    (metadata_dir / "title.txt").write_text(title, encoding="utf-8")
    (metadata_dir / "description.txt").write_text(description, encoding="utf-8")
    (metadata_dir / "tags.json").write_text(
        json.dumps(tags, ensure_ascii=False, indent=2), encoding="utf-8"
    )


@app.task(bind=True)
def process_video_task(self, job_id: str, user_id: str, video_url: str):
    supabase = get_supabase()
    try:
        supabase.table("jobs").update({"status": "processing"}).eq("id", job_id).eq(
            "user_id", user_id
        ).execute()
    except Exception:
        pass

    video_id = extract_video_id(video_url)
    if not video_id:
        supabase.table("jobs").update({"status": "failed", "error": "Invalid YouTube URL"}).eq(
            "id", job_id
        ).execute()
        return

    base = JOBS_DATA_DIR / job_id / video_id
    base.mkdir(parents=True, exist_ok=True)
    try:
        srt_dir, _thumbnails_dir, metadata_dir = _ensure_output_structure(base)

        segments = transcript.get_transcript(video_url)
        settings = load_settings(UUID(user_id))
        api_key = settings.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY")
        claude_result = claude.process_transcript(segments, api_key=api_key)

        srt_ru_path, srt_en_path = srt_generator.write_srt_files(
            srt_dir,
            claude_result["transcript_ru"],
            claude_result["transcript_en"],
        )
        _write_metadata(
            metadata_dir,
            claude_result["title"],
            claude_result["description"],
            claude_result["tags"],
        )

        drive_links = None
        parent_folder_id = settings.google_drive_folder_id.strip() or None
        try:
            uid = UUID(user_id)
            structure = gdrive.ensure_project_structure(uid, video_id, parent_folder_id)
            srt_folder_id = structure["srt_folder_id"]
            metadata_folder_id = structure["metadata_folder_id"]
            srt_ru_link = gdrive.upload_to_drive(
                uid, srt_ru_path, srt_folder_id, "subtitles_ru.srt"
            )
            srt_en_link = gdrive.upload_to_drive(
                uid, srt_en_path, srt_folder_id, "subtitles_en.srt"
            )
            gdrive.upload_to_drive(uid, metadata_dir / "title.txt", metadata_folder_id, "title.txt")
            gdrive.upload_to_drive(
                uid, metadata_dir / "description.txt", metadata_folder_id, "description.txt"
            )
            gdrive.upload_to_drive(uid, metadata_dir / "tags.json", metadata_folder_id, "tags.json")
            drive_links = {
                "video_folder": structure["video_folder_link"],
                "srt_ru": srt_ru_link,
                "srt_en": srt_en_link,
            }
        except Exception:
            pass

        result = {
            "video_id": video_id,
            "title": claude_result["title"],
            "description": claude_result["description"],
            "tags": claude_result["tags"],
            "srt_ru_path": str(srt_ru_path),
            "srt_en_path": str(srt_en_path),
            "metadata_dir": str(metadata_dir),
            "output_dir": str(base),
            "drive_links": drive_links,
        }
        supabase.table("jobs").update(
            {
                "status": "completed",
                "video_id": video_id,
                "result": result,
                "error": None,
            }
        ).eq("id", job_id).eq("user_id", user_id).execute()
    except Exception as e:
        supabase.table("jobs").update({"status": "failed", "error": str(e)}).eq(
            "id", job_id
        ).eq("user_id", user_id).execute()
