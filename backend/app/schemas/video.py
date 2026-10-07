from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, field_validator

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
    cho_xep_lich = "cho_xep_lich"
    da_xep_gio = "da_xep_gio"
    dang_len_lich = "dang_len_lich"
    da_len_lich = "da_len_lich"
    dang_huy = "dang_huy"
    huy_chua_ro = "huy_chua_ro"
    da_huy = "da_huy"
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
    @field_validator('phan_doan', mode='before')
    @classmethod
    def normalize_generated_scenes(cls, value):
        if not isinstance(value, list):
            return value
        normalized=[]
        for index, scene in enumerate(value, 1):
            if isinstance(scene, dict):
                scene=dict(scene)
                scene.setdefault('segment_index',index)
                scene.setdefault('time_range','Chưa có mốc thời gian')
                scene.setdefault('word_count',len(str(scene.get('loi_thoai','')).split()))
            normalized.append(scene)
        return normalized

    phan_doan: List[PhanDoanItem] = []
    caption: str = ""
    hashtags: List[str] = []
    video_url: Optional[str] = None
    duration_sec: float = 20.0
    resolution: str = "1080x1920"
    fps: float = 60
    muse_video_id: Optional[str] = None
    muse_video_name: Optional[str] = None
    muse_identity_ack: bool = False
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
