from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, ConfigDict

class IdeaStatus(str, Enum):
    cho_duyet = "cho_duyet"
    da_duyet = "da_duyet"
    tu_choi = "tu_choi"
    bo_qua = "bo_qua"

class VideoStatus(str, Enum):
    cho_tao = "cho_tao"
    dang_tao = "dang_tao"
    cho_duyet_video = "cho_duyet_video"
    da_duyet = "da_duyet"
    tu_choi_video = "tu_choi_video"
    dang_dang = "dang_dang"
    da_dang = "da_dang"
    dang_chua_ro = "dang_chua_ro"
    loi = "loi"

class PostStatus(str, Enum):
    cho_dang = "cho_dang"
    dang_dang = "dang_dang"
    da_dang = "da_dang"
    dang_chua_ro = "dang_chua_ro"
    loi = "loi"

class EventLevel(str, Enum):
    info = "info"
    warning = "warning"
    error = "error"

class ErrorType(str, Enum):
    cookie_het_han = "cookie_het_han"
    chinh_sach = "chinh_sach"
    het_gio = "het_gio"
    het_luot = "het_luot"
    giao_dien_doi = "giao_dien_doi"
    khac = "khac"

class PhanDoan(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    animation: str
    loi_thoai: str

class GeminiPrompt(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    phan_doan: List[PhanDoan]
    caption: str
    hashtags: str

class GeminiSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    chu_de: str
    thong_diep: str
    dien_bien: List[str]
    cau_chot: str

class IdeaCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    truyen_id: str
    chu_ong_id: str
    phan_doan_id: str
    tom_tat_nguon: str
    tom_tat_gemini: Optional[GeminiSummary] = None
    prompt_gemini: Optional[GeminiPrompt] = None

class IdeaResponse(IdeaCreate):
    id: int
    status: IdeaStatus
    created_at: datetime
    updated_at: datetime
    ly_do_tu_choi: Optional[str] = None
    
class IdeaApprove(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    tom_tat_gemini_edit: Optional[GeminiSummary] = None
    prompt_gemini_edit: Optional[GeminiPrompt] = None

class IdeaReject(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    reason: str

class VideoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    idea_id: int
    status: VideoStatus
    path_video_final: Optional[str] = None
    path_thumbnail: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class VideoApprove(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    caption_edit: Optional[str] = None

class VideoReject(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    note: str

class PostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    video_id: int
    channel_id: int
    status: PostStatus
    platform_post_id: Optional[str] = None
    platform_post_url: Optional[str] = None
    error_type: Optional[ErrorType] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class PostConfirm(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    status: PostStatus
    platform_post_url: Optional[str] = None

class ChannelCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    platform: str
    login_info: str

class ChannelUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: Optional[str] = None
    platform: Optional[str] = None
    login_info: Optional[str] = None

class ChannelResponse(ChannelCreate):
    id: int
    created_at: datetime
    updated_at: datetime

class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    level: EventLevel
    message: str
    details: Optional[str] = None
    created_at: datetime

class StatusOverview(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    ideas_cho_duyet: int
    videos_cho_duyet: int
    videos_loi: int
    posts_loi: int
