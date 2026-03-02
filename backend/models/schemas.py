from typing import List, Optional

from pydantic import BaseModel, Field


class Settings(BaseModel):
    anthropic_api_key: str = ""
    google_drive_folder_id: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""


class ProcessRequest(BaseModel):
    video_url: str = Field(..., description="YouTube video URL")
    photos_dir: Optional[str] = None
    project_output_dir: Optional[str] = None


class UploadRequest(BaseModel):
    video_id: str
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    project_output_dir: Optional[str] = None
    job_id: Optional[str] = None


class ProcessResponse(BaseModel):
    video_id: str
    title: str
    description: str
    tags: List[str]
    srt_ru_path: str
    srt_en_path: str
    metadata_dir: str
    uploaded: bool = False
    drive_links: Optional[dict] = None
