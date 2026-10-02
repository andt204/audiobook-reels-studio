from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, ConfigDict

class VideoStatus(str, Enum):
    cho_tao = "cho_tao"
    dang_tao = "dang_tao"
    cho_duyet_video = "cho_duyet_video"
    da_duyet = "da_duyet"
    tu_choi_video = "tu_choi_video"
    cho_dang = "cho_dang"
    dang_dang = "dang_dang"
    da_dang = "da_dang"
    dang_chua_ro = "dang_chua_ro"
    loi = "loi"

class PhanDoanItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    segment_index: int
    time_range: str
    animation: str
    loi_thoai: str
    word_count: int

class VideoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    idea_id: int
    profile_id: int
    status: VideoStatus
    topic: str
    phan_doan: List[PhanDoanItem] = []
    caption: str = ""
    hashtags: List[str] = []
    video_url: Optional[str] = None
    duration_sec: float = 20.0
    resolution: str = "1080x1920"
    fps: float = 60
    muse_reply_text: Optional[str] = None
    muse_chat_url: Optional[str] = None
    chat_url: Optional[str] = None
    warnings: List[str] = []
    source_video_url: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    file_size_mb: float = 0.0
    regen_count: int = 0
    max_regen: int = 2
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class VideoApproveRequest(BaseModel):
    caption: Optional[str] = None
    hashtags: Optional[List[str]] = None

class VideoRejectRequest(BaseModel):
    note: str

class CaptionSuggestResponse(BaseModel):
    caption: str
    hashtags: List[str]
