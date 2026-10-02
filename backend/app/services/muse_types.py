from dataclasses import dataclass, field
from pathlib import Path

@dataclass
class MuseJob:
    video_id: int
    prompt_text: str
    dest_path: Path

@dataclass
class MuseResult:
    path: Path
    method: str
    meta: dict
    muse_reply_text: str
    chat_url: str
    video_count: int
    warnings: list[str] = field(default_factory=list)
    source_url: str | None = None

class MuseError(Exception):
    def __init__(self, error_type, detail, reply='', chat_url=''):
        super().__init__(detail)
        self.error_type,self.detail,self.reply,self.chat_url=error_type,detail,reply,chat_url

@dataclass
class MuseConfig:
    max_concurrent: int = 2
    video_timeout_s: float = 900
    settle_s: float = 10
    text_only_grace_s: float = 180
    poll_interval_s: float = 2
    duration_min_s: float = 18
    duration_max_s: float = 26
    max_file_mb: float = 300
    download_retries: int = 2
    action_delay_min: float = 2
    action_delay_max: float = 6
    def __post_init__(self):
        if not 1 <= self.max_concurrent <= 4:
            raise ValueError('max_concurrent phải từ 1 đến 4')
        if min(self.video_timeout_s,self.settle_s,self.text_only_grace_s,self.poll_interval_s,self.max_file_mb)<=0:
            raise ValueError('Các giới hạn thời gian và dung lượng phải lớn hơn 0')
        if self.duration_min_s<=0 or self.duration_min_s>self.duration_max_s:
            raise ValueError('Khoảng thời lượng không hợp lệ')
        if not 0<=self.download_retries<=2 or not 0<=self.action_delay_min<=self.action_delay_max:
            raise ValueError('Cấu hình retry/action_delay không hợp lệ')
