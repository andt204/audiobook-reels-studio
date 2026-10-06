from typing import Optional, List
from pydantic import BaseModel, ConfigDict, field_validator

REQUIRED_PLACEHOLDERS = [
    "{topic}",
    "{message}",
    "{outline}",
    "{closing_line}",
    "{used_topics}",
    "{keywords}",
]

class ProfileBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    chu_de_co_dinh: str
    boi_canh: str
    giong_van: str
    prompt_mau: str
    tu_khoa: List[str] = []
    so_tu_min: int = 12
    so_tu_max: int = 15
    han_muc_ngay: int = 5
    active: bool = True
    facebook_page_target: str = ""

    @field_validator("prompt_mau")
    @classmethod
    def validate_placeholders(cls, v: str) -> str:
        missing = [p for p in REQUIRED_PLACEHOLDERS if p not in v]
        if missing:
            raise ValueError(f"Prompt mẫu thiếu placeholder bắt buộc: {', '.join(missing)}")
        return v

class ProfileCreate(ProfileBase):
    pass

class ProfileUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: Optional[str] = None
    chu_de_co_dinh: Optional[str] = None
    boi_canh: Optional[str] = None
    giong_van: Optional[str] = None
    prompt_mau: Optional[str] = None
    tu_khoa: Optional[List[str]] = None
    so_tu_min: Optional[int] = None
    so_tu_max: Optional[int] = None
    han_muc_ngay: Optional[int] = None
    active: Optional[bool] = None
    facebook_page_target: Optional[str] = None
    is_paused: Optional[bool] = None

    @field_validator("prompt_mau")
    @classmethod
    def validate_placeholders(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            missing = [p for p in REQUIRED_PLACEHOLDERS if p not in v]
            if missing:
                raise ValueError(f"Prompt mẫu thiếu placeholder bắt buộc: {', '.join(missing)}")
        return v

class ProfileResponse(ProfileBase):
    id: int
    reject_streak: int = 0
    is_paused: bool = False
    created_at: str
    updated_at: str
