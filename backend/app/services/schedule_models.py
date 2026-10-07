"""Validated per-profile scheduling configuration and canonical UTC timestamps."""
from datetime import date,datetime,timedelta,timezone
from typing import Literal
from pydantic import BaseModel,Field,model_validator,field_validator

VN=timezone(timedelta(hours=7),'Asia/Ho_Chi_Minh')
def now(): return datetime.now(timezone.utc)
def stamp(value=None): return (value or now()).astimezone(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def instant(value):
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    if parsed.tzinfo is None: raise ValueError('Timestamp phải có múi giờ.')
    return parsed
def clock(value):
    import re
    if not re.fullmatch(r'\d{2}:\d{2}',value): raise ValueError('Giờ phải theo HH:MM.')
    h,m=map(int,value.split(':'))
    if not 0<=h<24 or not 0<=m<60: raise ValueError('Giờ không hợp lệ.')
    return h*60+m

class Window(BaseModel):
    name:str=Field(min_length=1,max_length=60)
    start:str
    end:str
    capacity:Literal[1]=1
    @model_validator(mode='after')
    def valid(self):
        if clock(self.start)>=clock(self.end): raise ValueError('Bắt đầu phải trước kết thúc, trong cùng ngày.')
        return self

class ScheduleConfig(BaseModel):
    publish_mode:Literal['app','manual','scheduled_muse']='app'
    schedule_enabled:bool=True
    windows:list[Window]=Field(default_factory=lambda:[Window(name='Sáng',start='06:45',end='07:30'),Window(name='Tối',start='20:00',end='21:15')],min_length=1,max_length=8)
    handoff_every_days:int=Field(3,ge=1,le=7)
    batch_anchor_date:date=Field(default_factory=lambda:(now().astimezone(VN)+timedelta(days=1)).date())
    handoff_time:str='22:00'
    partial_batch_policy:Literal['partial','wait']='partial'
    min_lead_minutes:int=Field(30,ge=5,le=1440)
    cancel_cutoff_min:int=Field(5,ge=1,le=120)
    page_name:str=Field('Sách Nói - Bạn Nghe',min_length=1,max_length=250)
    ai_label:bool=True
    verify_after_min:int=Field(15,ge=1,le=1440)
    late_tolerance_min:int=Field(60,ge=1,le=1440)
    @field_validator('page_name')
    @classmethod
    def page_valid(cls,value):
        from backend.app.services.publish_identity import valid_page
        page=valid_page(value)
        if not page: raise ValueError('Trang đích không hợp lệ.')
        return page
    @model_validator(mode='after')
    def valid(self):
        clock(self.handoff_time)
        ranges=sorted((clock(w.start),clock(w.end)) for w in self.windows)
        if any(left[1]>=right[0] for left,right in zip(ranges,ranges[1:])): raise ValueError('Các khung giờ không được chồng nhau.')
        if len({w.name for w in self.windows})!=len(self.windows): raise ValueError('Tên khung không được trùng.')
        if self.cancel_cutoff_min>=self.min_lead_minutes: raise ValueError('Khoảng hủy phải nhỏ hơn thời gian giao trước.')
        if self.verify_after_min>self.late_tolerance_min: raise ValueError('Thời gian xác minh không được vượt ngưỡng trễ.')
        return self
    def snapshot(self): return self.model_dump(mode='json')

LIVE_FIELDS={'partial_batch_policy','cancel_cutoff_min','verify_after_min','late_tolerance_min'}
LOCKED={'dang_len_lich','dang_chua_ro','dang_huy','huy_chua_ro'}
