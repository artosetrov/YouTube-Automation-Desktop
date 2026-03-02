from pathlib import Path
from uuid import UUID

from backend.services.youtube_auth import get_authenticated_service


def update_video_metadata(
    video_id: str, title: str, description: str, tags: list[str], user_id: UUID
) -> None:
    youtube = get_authenticated_service(user_id)
    request = youtube.videos().list(part="snippet", id=video_id)
    response = request.execute()
    items = response.get("items", [])
    if not items:
        raise ValueError(f"Video {video_id} not found")
    snippet = items[0]["snippet"]
    category_id = snippet.get("categoryId", "22")

    youtube.videos().update(
        part="snippet",
        body={
            "id": video_id,
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": category_id,
                "tags": tags[:500],
            },
        },
    ).execute()


def upload_caption(
    video_id: str, srt_path: Path, language: str, name: str, user_id: UUID
) -> None:
    youtube = get_authenticated_service(user_id)
    body = {
        "snippet": {
            "videoId": video_id,
            "language": language,
            "name": name,
        }
    }
    with open(srt_path, "rb") as f:
        youtube.captions().insert(
            part="snippet",
            body=body,
            media_body=f,
            media_mime_type="application/octet-stream",
        ).execute()


def upload_metadata_and_captions(
    video_id: str,
    title: str,
    description: str,
    tags: list[str],
    srt_ru_path: Path,
    srt_en_path: Path,
    user_id: UUID,
) -> None:
    update_video_metadata(video_id, title, description, tags, user_id)
    upload_caption(video_id, srt_ru_path, "ru", "Russian", user_id)
    upload_caption(video_id, srt_en_path, "en", "English", user_id)
