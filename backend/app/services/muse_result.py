"""Structured Muse reply tracking, authenticated download and ffprobe validation."""
import asyncio
import json
import os
import re
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from backend.app.config import PROJECT_ROOT
from backend.app.services.muse_types import MuseConfig, MuseError, MuseResult
from backend.app.services.selectors import SEL


def safe_url(url):
    value=urlsplit(url)
    if value.scheme not in ('http','https'):
        return None
    return urlunsplit((value.scheme,value.hostname or '',value.path,'',''))


def safe_detail(detail):
    return re.sub(r'https?://[^\s<>"\']+',lambda m:safe_url(m.group(0)) or '[URL]',str(detail))


async def active_chat_root(page):
    roots=page.locator(SEL.chat_root)
    active=[]
    for i in range(await roots.count()):
        node=roots.nth(i)
        # An empty log has zero height. Check hidden ancestors, not its bounding box.
        if await node.evaluate("""n => { for(let e=n;e;e=e.parentElement){
            const s=getComputedStyle(e);
            if(e.hidden || e.getAttribute('aria-hidden')==='true' || s.display==='none' || s.visibility==='hidden') return false;
        } return true; }"""):
            active.append(node)
    if len(active)!=1:
        raise MuseError('giao_dien_doi','Không xác định được duy nhất vùng chat đang hoạt động.')
    return active[0]


async def snapshot(page):
    if not SEL.assistant_msg:
        raise MuseError('giao_dien_doi','Chưa xác minh selector tin nhắn Muse. Điền assistant_msg trong selectors.py trước khi gửi prompt.')
    root=await active_chat_root(page)
    messages=root.locator(SEL.assistant_msg)
    texts,videos=[],[]
    for i in range(await messages.count()):
        message=messages.nth(i)
        texts.append((await message.inner_text()).strip())
        players=message.locator(SEL.video)
        group=[]
        for j in range(await players.count()):
            player=players.nth(j)
            src=await player.get_attribute('src')
            source=player.locator('source')
            if not src and await source.count():
                src=await source.last.get_attribute('src')
            group.append({'message_index':i,'video_index':j,'src':src or '',
                          'message_id':await message.get_attribute('data-message-id')})
        videos.append(group)
    busy=False
    if SEL.busy_indicator:
        indicators=root.locator(SEL.busy_indicator)
        busy=any([await indicators.nth(i).is_visible() for i in range(await indicators.count())])
    return {'texts':texts,'videos':videos,'busy':busy}


class ReplyTracker:
    def __init__(self,baseline,cfg):
        self.baseline,self.cfg=baseline,cfg
        self.signature,self.stable_since=None,None
    def update(self,current,now):
        texts=current['texts'][self.baseline:]
        videos=[v for group in current['videos'][self.baseline:] for v in group]
        if len(current['texts'])<=self.baseline or current['busy']:
            self.signature=self.stable_since=None
            return None
        # Include actual text and URLs as well as required counts/lengths, so equal-length edits reset stability.
        sig=(len(current['texts']),bool(videos),len(videos),sum(map(len,texts)),tuple(texts),tuple(v['src'] for v in videos))
        if sig!=self.signature:
            self.signature,self.stable_since=sig,now
            return None
        grace=self.cfg.settle_s if videos else self.cfg.text_only_grace_s
        if now-self.stable_since<grace:
            return None
        reply='\n'.join(texts)
        if not videos:
            raise MuseError('muse_khong_tra_video',reply[:500] or 'Muse không trả video.',reply)
        return videos[-1],reply,len(videos)


async def chat_identity(page):
    if SEL.chat_identity:
        node=page.locator(SEL.chat_identity)
        if await node.count()!=1:
            raise MuseError('chat_bi_doi','Không đọc được định danh side chat.')
        identity=await node.get_attribute(SEL.chat_identity_attribute)
        if not identity:
            raise MuseError('chat_bi_doi','Side chat thiếu định danh.')
        return identity
    return None


async def check_chat(page,chat_url,identity=None):
    marker=page.locator(SEL.login_marker) if SEL.login_marker else None
    login=urlsplit(page.url).path.lower()
    if any(part in login.split('/') for part in ('login','signin','sign-in','auth')) or (marker and await marker.count() and await marker.first.is_visible()):
        raise MuseError('cookie_het_han','Phiên Muse hết hạn. Hãy tải cookie mới.')
    if page.url!=chat_url or (identity is not None and await chat_identity(page)!=identity):
        raise MuseError('chat_bi_doi','Tab đã rời khỏi side chat của job.')


def media_binary(name):
    found=os.getenv(name.upper()+'_PATH') or shutil.which(name)
    if found and Path(found).is_file():
        return str(found)
    matches=sorted((PROJECT_ROOT/'tools'/'ffmpeg').glob('**/'+name+'.exe'))
    if matches:
        return str(matches[-1])
    raise MuseError('khac','Chưa tìm thấy '+name+'. Cấu hình '+name.upper()+'_PATH.')


def validate(meta,cfg):
    reasons=[]
    width,height=meta.get('width',0),meta.get('height',0)
    if not width or not 1.70<=height/width<=1.80:
        reasons.append(f'sai tỉ lệ {width}x{height}')
    if not cfg.duration_min_s<=meta.get('duration',0)<=cfg.duration_max_s:
        reasons.append('thời lượng ngoài khoảng cho phép')
    if not meta.get('has_audio'):
        reasons.append('không có luồng âm thanh')
    if meta.get('size',0)<200000:
        reasons.append('file nhỏ hơn 200 KB')
    if meta.get('size',0)>cfg.max_file_mb*1024*1024:
        reasons.append('file vượt giới hạn dung lượng')
    return reasons


def probe(path):
    process=subprocess.run([media_binary('ffprobe'),'-v','error','-print_format','json','-show_streams','-show_format',str(path)],
        capture_output=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    if process.returncode:
        raise MuseError('video_khong_hop_le','ffprobe không đọc được file video.')
    try:
        data=json.loads(process.stdout)
        video=next(s for s in data['streams'] if s.get('codec_type')=='video')
        rate=video.get('avg_frame_rate','0/1')
        return {'width':int(video['width']),'height':int(video['height']),
            'fps':float(Fraction(rate)) if rate!='0/0' else 0.0,
            'duration':float(data['format']['duration']),
            'size':path.stat().st_size,'has_audio':any(s.get('codec_type')=='audio' for s in data['streams'])}
    except (ValueError,KeyError,StopIteration,ZeroDivisionError):
        raise MuseError('video_khong_hop_le','ffprobe trả metadata không hợp lệ.') from None


async def download_video(page,video,part,cfg,chat_url,identity=None):
    maximum=int(cfg.max_file_mb*1024*1024)
    for method in ('src','button'):
        if method=='src' and not video['src'].startswith(('http://','https://')):
            continue
        for attempt in range(cfg.download_retries+1):
            await check_chat(page,chat_url,identity)
            try:
                if method=='src':
                    response=await page.context.request.get(video['src'],timeout=60000)
                    try:
                        if response.status!=200:
                            raise OSError('HTTP '+str(response.status))
                        length=int(response.headers.get('content-length','0'))
                        if length>maximum:
                            raise MuseError('video_khong_hop_le','File vượt giới hạn dung lượng.')
                        body=await response.body()
                        if len(body)>maximum:
                            raise MuseError('video_khong_hop_le','File vượt giới hạn dung lượng.')
                        if body.lstrip().startswith(b'#EXTM3U'):
                            raise OSError('HLS chưa được khảo sát; dùng nút tải MP4.')
                        part.write_bytes(body)
                    finally:
                        await response.dispose()
                else:
                    root=await active_chat_root(page)
                    message=root.locator(SEL.assistant_msg).nth(video['message_index'])
                    player=message.locator(SEL.video).nth(video['video_index'])
                    await player.hover(timeout=5000)
                    widget=player.locator(SEL.video_widget)
                    if await widget.count()!=1:
                        raise MuseError('giao_dien_doi','Không xác định được khung thao tác của video đã chọn.')
                    button=widget.locator(SEL.download_btn)
                    if await button.count()!=1:
                        raise MuseError('giao_dien_doi','Không tìm thấy duy nhất nút tải trong khung video đã chọn.')
                    if not await button.count():
                        raise MuseError('giao_dien_doi','Không thấy nút tải trong tin nhắn chứa video mới.')
                    async with page.expect_download(timeout=60000) as info:
                        await button.click()
                    download=await info.value
                    # Abort oversized browser downloads while the temporary file grows.
                    save=asyncio.create_task(download.save_as(str(part)))
                    try:
                        while not save.done():
                            if part.exists() and part.stat().st_size>maximum:
                                await download.cancel()
                                raise MuseError('video_khong_hop_le','File vượt giới hạn dung lượng.')
                            await asyncio.sleep(.1)
                        await save
                    finally:
                        if not save.done():
                            save.cancel()
                            await asyncio.gather(save,return_exceptions=True)
                    if part.stat().st_size>maximum:
                        raise MuseError('video_khong_hop_le','File vượt giới hạn dung lượng.')
                await check_chat(page,chat_url,identity)
                return method
            except MuseError:
                raise
            except Exception:
                part.unlink(missing_ok=True)
                if attempt<cfg.download_retries:
                    await asyncio.sleep(3)
    raise MuseError('khac','Tải video thất bại sau khi thử URL và nút tải.')


async def wait_for_reply(page,baseline,cfg,chat_url,identity=None):
    tracker=ReplyTracker(baseline,cfg)
    loop=asyncio.get_running_loop()
    deadline=loop.time()+cfg.video_timeout_s
    while loop.time()<deadline:
        await check_chat(page,chat_url,identity)
        current=await snapshot(page)
        result=tracker.update(current,loop.time())
        if result:
            return result
        await asyncio.sleep(cfg.poll_interval_s)
    raise MuseError('het_gio','Hết thời gian chờ video từ Muse.')
