from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from backend.app.schemas.video import VideoStatus

class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    task_code: str
    topic: str
    book_title: Optional[str] = None
    profile_name: str
    profile_id: Optional[int] = None
    post_id: Optional[int] = None
    scheduled_at: Optional[str] = None
    schedule_state: Optional[str] = None
    schedule_owner: Optional[str] = None
    generation: Optional[int] = None
    batch_id: Optional[int] = None
    publish_sent_at: Optional[str] = None
    status: VideoStatus
    created_at: str
    updated_at: str
    error_code: Optional[str] = None
    error_description: Optional[str] = None
    retry_at: Optional[str] = None

class JobDetailResponse(JobResponse):
    platform_post_url: Optional[str] = None
    logs: List[str] = []
    screenshot_url: Optional[str] = None
    error_code: Optional[str] = None
    error_description: Optional[str] = None
    review_note: Optional[str] = None

class JobConfirmRequest(BaseModel):
    result: str  # "posted" | "retry_publish"
    platform_post_url: Optional[str] = None
