from __future__ import annotations

from pathlib import Path
from uuid import UUID

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from backend.services.supabase_client import get_supabase
from backend.services.youtube_auth import get_credentials

DRIVE_FOLDER_MIME = "application/vnd.google-apps.folder"
ROOT_FOLDER_NAME = "YouTube Automation"


def _get_drive_service(user_id: UUID):
    creds = get_credentials(user_id)
    return build("drive", "v3", credentials=creds)


def _find_or_create_folder(
    service, name: str, parent_id: str | None
) -> str:
    query_parts = ["trashed = false", f"name = '{name}'"]
    if parent_id:
        query_parts.append(f"'{parent_id}' in parents")
    else:
        query_parts.append("'root' in parents")
    query = " and ".join(query_parts)
    result = service.files().list(q=query, spaces="drive", fields="files(id, name)").execute()
    files = result.get("files", [])
    if files:
        return files[0]["id"]
    body = {"name": name, "mimeType": DRIVE_FOLDER_MIME}
    if parent_id:
        body["parents"] = [parent_id]
    folder = service.files().create(body=body, fields="id").execute()
    return folder["id"]


def _get_file_link(service, file_id: str) -> str:
    f = service.files().get(fileId=file_id, fields="webViewLink").execute()
    return f.get("webViewLink", "") or f"https://drive.google.com/drive/folders/{file_id}"


def create_folder(user_id: UUID, name: str, parent_id: str | None = None) -> str:
    service = _get_drive_service(user_id)
    return _find_or_create_folder(service, name, parent_id)


def upload_to_drive(
    user_id: UUID,
    file_path: Path,
    folder_id: str,
    filename: str | None = None,
) -> str:
    """Upload file to Drive folder. Returns webViewLink of the created file."""
    service = _get_drive_service(user_id)
    name = filename or file_path.name
    body = {"name": name, "parents": [folder_id]}
    media = MediaFileUpload(str(file_path), resumable=True)
    file = service.files().create(body=body, media_body=media, fields="id, webViewLink").execute()
    link = file.get("webViewLink")
    return link or f"https://drive.google.com/file/d/{file['id']}/view"


def ensure_project_structure(
    user_id: UUID, video_id: str, parent_folder_id: str | None = None
) -> dict[str, str]:
    """Create YouTube Automation/{video_id}/srt and metadata on Drive. Return folder ids and video_folder_link."""
    service = _get_drive_service(user_id)
    root_id = _find_or_create_folder(service, ROOT_FOLDER_NAME, parent_folder_id)
    video_folder_id = _find_or_create_folder(service, video_id, root_id)
    srt_id = _find_or_create_folder(service, "srt", video_folder_id)
    metadata_id = _find_or_create_folder(service, "metadata", video_folder_id)
    video_folder_link = _get_file_link(service, video_folder_id)
    return {
        "video_folder_id": video_folder_id,
        "srt_folder_id": srt_id,
        "metadata_folder_id": metadata_id,
        "video_folder_link": video_folder_link,
    }
