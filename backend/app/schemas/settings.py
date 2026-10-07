from typing import Optional,Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

class PipelineSettings(BaseModel):
    publish_mode: Literal['app','manual'] = 'app'
    auto_mode: bool = False
    max_concurrent: int = Field(2, ge=1, le=4)
    video_timeout_min: int = 15
    action_delay_min: int = 2
    action_delay_max: int = 6
    video_timeout_s: Optional[int] = Field(None, ge=1)
    settle_s: float = Field(10, gt=0)
    text_only_grace_s: float = Field(180, gt=0)
    poll_interval_s: float = Field(2, gt=0)
    duration_min_s: float = Field(16, gt=0)
    duration_max_s: float = Field(45, gt=0)
    max_file_mb: float = Field(300, gt=0)
    download_retries: int = Field(2, ge=0, le=2)

    @model_validator(mode='after')
    def valid_ranges(self):
        if self.duration_min_s > self.duration_max_s or not 0 <= self.action_delay_min <= self.action_delay_max:
            raise ValueError('Khoảng thời lượng hoặc độ trễ không hợp lệ')
        return self

class ReviewSettings(BaseModel):
    summary_remind_hours: int = 12
    summary_expire_days: int = 3
    max_reject_streak: int = 3
    max_video_regen: int = 2

class StorageSettings(BaseModel):
    auto_cleanup_days: int = 7
    video_folder_size_mb: float = 0.0
    max_storage_mb: float = 100000.0

class SettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    pipeline: PipelineSettings
    review: ReviewSettings
    storage: StorageSettings
    muse_session_valid: bool = True
    muse_cookie_expiry: Optional[str] = None
    gemini_connected: bool = True
    telegram_connected: bool = True
    telegram_chat_id: Optional[str] = None
    pipeline_paused: bool = False

class SettingsUpdate(BaseModel):
    pipeline: Optional[PipelineSettings] = None
    review: Optional[ReviewSettings] = None
    storage: Optional[StorageSettings] = None
    telegram_chat_id: Optional[str] = None
    pipeline_paused: Optional[bool] = None
