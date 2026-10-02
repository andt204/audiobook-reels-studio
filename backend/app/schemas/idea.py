from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict

class IdeaStatus(str, Enum):
    cho_duyet = "cho_duyet"
    da_duyet = "da_duyet"
    tu_choi = "tu_choi"
    bo_qua = "bo_qua"

class IdeaBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    profile_id: int
    chu_de: str
    the_loai: str
    thong_diep: str
    dien_bien: List[str]
    cau_chot: str
    sach_tham_khao: Optional[str] = None

class IdeaCreate(IdeaBase):
    pass

class IdeaUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    chu_de: Optional[str] = None
    the_loai: Optional[str] = None
    thong_diep: Optional[str] = None
    dien_bien: Optional[List[str]] = None
    cau_chot: Optional[str] = None
    sach_tham_khao: Optional[str] = None
    draft_edit: Optional[Dict[str, Any]] = None

class IdeaResponse(IdeaBase):
    id: int
    status: IdeaStatus
    ly_do_tu_choi: Optional[str] = None
    reject_streak: int = 0
    draft_edit: Optional[Dict[str, Any]] = None
    profile_name: Optional[str] = None
    created_at: str
    updated_at: str

class IdeaApproveRequest(BaseModel):
    edits: Optional[Dict[str, Any]] = None

class IdeaRejectRequest(BaseModel):
    reason: Optional[str] = None

class IdeaGenerateRequest(BaseModel):
    profile_id: int
    keywords: Optional[List[str]] = None
