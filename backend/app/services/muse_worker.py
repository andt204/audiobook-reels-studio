"""Muse worker: isolated job contexts, separate side chats and parallel waiting."""
import asyncio
import hashlib
import json
import logging
import random
import re
import sys
from typing import Any, Dict, List
from pathlib import Path
from datetime import datetime, timezone
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from backend.app.config import PLAYWRIGHT_HEADLESS, PLAYWRIGHT_SLOW_MO, MUSE_AI_URL, COOKIES_DIR, SCREENSHOTS_DIR, VIDEOS_DIR
from backend.app.services.muse_session import normalize_muse_cookies
from backend.app.services.muse_types import MuseJob, MuseResult, MuseError, MuseConfig
from backend.app.services.muse_result import snapshot,wait_for_reply,download_video,probe,validate,media_binary,chat_identity,safe_url,safe_detail
from backend.app.services.selectors import SEL

logger=logging.getLogger(__name__)

async def emit(cfg,job,event_type,message,level='info'):
    if getattr(cfg,'_on_event',None):
        await cfg._on_event(job.video_id,event_type,level,safe_detail(message))

async def delay(cfg):
    await asyncio.sleep(random.uniform(cfg.action_delay_min,cfg.action_delay_max))

async def wait_connection(page, timeout=90, required_selector=None):
    deadline=asyncio.get_running_loop().time()+timeout
    connecting=page.get_by_text(re.compile(r'^Connecting(?:\.\.\.|…)?$',re.I))
    pending=page.get_by_text(re.compile(r'^Still sending$',re.I))
    stable=None
    while asyncio.get_running_loop().time()<deadline:
        if page.is_closed():
            raise MuseError('trinh_duyet_da_dong','Cửa sổ hoặc tab Muse đã đóng.')
        blocked=False
        for status in (connecting,pending):
            for index in range(await status.count()):
                if await status.nth(index).is_visible(): blocked=True
        if required_selector and not await page.locator(required_selector).is_visible():
            blocked=True
        if blocked:
            stable=None
        elif stable is None:
            stable=asyncio.get_running_loop().time()
        elif asyncio.get_running_loop().time()-stable>=1:
            return
        await asyncio.sleep(.5)
    raise MuseError('muse_ket_noi_loi','Muse còn Connecting hoặc Still sending; chưa xác nhận prompt được gửi. Không gửi lại tự động.')


async def wait_send_confirmation(page, prompt_text, timeout=90):
    deadline=asyncio.get_running_loop().time()+timeout
    expected=' '.join(prompt_text.split())
    await wait_connection(page,timeout)
    while asyncio.get_running_loop().time()<deadline:
        roots=page.locator(SEL.chat_root)
        for i in range(await roots.count()):
            users=roots.nth(i).locator('[data-message-role="user"]')
            for j in range(await users.count()):
                node=users.nth(j)
                if await node.is_visible() and expected in ' '.join((await node.inner_text()).split()):
                    await wait_connection(page,max(1,deadline-asyncio.get_running_loop().time()))
                    return
        await asyncio.sleep(.5)
    raise MuseError('muse_gui_chua_xac_nhan','Chưa thấy tin nhắn prompt trong side chat. Không gửi lại tự động.')


async def run_job(page,job:MuseJob,cfg:MuseConfig)->MuseResult:
    part=job.dest_path.with_suffix('.part')
    reply,chat_url='', ''
    try:
        lock=getattr(cfg,'_setup_lock',None)
        if lock is None:
            cfg._setup_lock=asyncio.Lock()
            lock=cfg._setup_lock
        async with lock:
            if getattr(cfg,'_halt',None) and cfg._halt.is_set():
                raise MuseError('worker_stopped','Worker đã dừng do cookie hoặc giao diện thay đổi.')
            if getattr(cfg,'_before_start',None) and not await cfg._before_start(job.video_id):
                raise MuseError('pipeline_paused','Job tạm dừng trước khi gửi prompt.')
            mode='headless' if getattr(cfg,'_headless',False) else 'có cửa sổ'
            await emit(cfg,job,"muse.opening",f"Đã khởi động Chromium ({mode}); đang kết nối Muse.")
            await page.goto(MUSE_AI_URL,wait_until='domcontentloaded',timeout=45000)
            if not SEL.assistant_msg:
                raise MuseError('giao_dien_doi','Chưa xác minh selector tin nhắn Muse. Mở phiên kiểm tra để hoàn thiện; chưa gửi prompt.')
            if await page.locator(SEL.login_marker).first.is_visible():
                raise MuseError('cookie_het_han','Muse yêu cầu đăng nhập lại; cập nhật phiên đăng nhập rồi bỏ tạm dừng pipeline.')
            await page.locator(SEL.input).wait_for(timeout=30000)
            await page.bring_to_front()
            try:
                await wait_connection(page,required_selector=SEL.new_side_chat)
            except MuseError as error:
                if error.error_type=='muse_ket_noi_loi':
                    raise MuseError('muse_chua_san_sang','Muse chưa kết nối hoặc chưa tải nút side chat; chưa gửi prompt.') from None
                raise
            new=page.locator(SEL.new_side_chat)
            previous_url=page.url
            previous_identity=await chat_identity(page)
            try:
                await new.wait_for(timeout=90000)
                await new.click()
                await delay(cfg)
                await page.locator(SEL.chat_root).first.wait_for(state="attached",timeout=30000)
                await wait_connection(page)
            except PlaywrightTimeout:
                raise MuseError('muse_chua_san_sang','Không mở được side chat riêng; chưa gửi prompt. Không sử dụng Main chat.') from None
            if page.url==previous_url and (previous_identity is None or await chat_identity(page)==previous_identity):
                raise MuseError('giao_dien_doi','Chưa xác minh được side chat mới. Không gửi prompt.')

            initial=await snapshot(page)
            if initial['texts'] or any(initial['videos']):
                raise MuseError('giao_dien_doi','Side chat mới còn lịch sử; không gửi prompt.')
            baseline=len(initial['texts'])
            chat_url=page.url
            identity=await chat_identity(page)

            outgoing=job.prompt_text+'\n\ntạo video này cho tôi'
            await page.locator(SEL.input).fill(outgoing)
            await delay(cfg)
            if getattr(cfg,'_before_send',None) and not await cfg._before_send(job.video_id):
                raise MuseError('pipeline_paused','Job chưa gửi prompt; Auto hoặc pipeline đã dừng, hoặc lượt gửi đã được ghi nhận.')
            if SEL.send:
                await page.locator(SEL.send).click()
            else:
                await page.locator(SEL.input).press('Enter')
            await emit(cfg,job,'muse.sending','Đang gửi; chờ Muse hết Connecting và Still sending.')
            await wait_send_confirmation(page,outgoing)
            if page.url.rstrip('/').endswith('/thread/new'):
                try:
                    await page.wait_for_url(lambda url:'/thread/' in str(url) and not str(url).rstrip('/').endswith('/thread/new'),timeout=30000)
                except PlaywrightTimeout:
                    raise MuseError('muse_gui_chua_xac_nhan','Chưa nhận URL chat riêng sau gửi; không gửi lại tự động.') from None
            chat_url=page.url
            identity=await chat_identity(page)
            await emit(cfg,job,'muse.sent','Giao diện Muse đã xác nhận gửi prompt trong side chat riêng.')
        video,reply,count=await wait_for_reply(page,baseline,cfg,chat_url,identity)
        await emit(cfg,job,'muse.reply_detected','Phản hồi mới chứa video đã ổn định.')
        method=await download_video(page,video,part,cfg,chat_url,identity)
        await emit(cfg,job,'muse.downloaded','Đã tải file tạm; đang kiểm chứng ffprobe.')
        meta=await asyncio.to_thread(probe,part)
        meta['message_id']=video.get('message_id')
        meta['video_index']=video.get('video_index',0)
        meta['sha256']=await asyncio.to_thread(lambda:hashlib.sha256(part.read_bytes()).hexdigest())
        reasons=validate(meta,cfg)
        if reasons:
            raise MuseError('video_khong_hop_le','; '.join(reasons))
        await emit(cfg,job,'muse.validated',f"Video hợp lệ: {meta['width']}x{meta['height']}, {meta['duration']:.2f}s.")
        job.dest_path.parent.mkdir(parents=True,exist_ok=True)
        part.replace(job.dest_path)
        return MuseResult(job.dest_path,method,meta,reply,chat_url,count,
                          ['nhieu_video'] if count>1 else [],safe_url(video['src']))
    except asyncio.CancelledError:
        raise
    except Exception as error:
        if isinstance(error,MuseError):
            error.detail=safe_detail(error.detail)
            error.args=(error.detail,)
        else:
            error=MuseError('khac',safe_detail(type(error).__name__+': '+str(error)))
        error.reply=reply or error.reply
        error.chat_url=chat_url or safe_url(page.url) or ''
        if error.error_type in ('cookie_het_han','giao_dien_doi') and getattr(cfg,'_halt',None):
            cfg._halt.set()
        SCREENSHOTS_DIR.mkdir(parents=True,exist_ok=True)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        try: await page.screenshot(path=str(SCREENSHOTS_DIR/f'{job.video_id}_{stamp}.png'))
        except Exception: pass
        raise error from None
    finally:
        part.unlink(missing_ok=True)
        try: await page.close()
        except Exception: pass

class MuseWorker:
    def __init__(self,headless=None,slow_mo=None):
        self.headless=PLAYWRIGHT_HEADLESS if headless is None else headless
        self.slow_mo=PLAYWRIGHT_SLOW_MO if slow_mo is None else slow_mo
    def launch_options(self):
        # Full Chromium uses the same browser engine in headed and headless modes.
        # The default headless shell leaves Muse stuck on its loading skeleton.
        options=dict(headless=self.headless,slow_mo=self.slow_mo,
            args=['--start-maximized','--disable-blink-features=AutomationControlled',
                  '--disable-background-timer-throttling'])
        if self.headless:
            options['channel']='chromium'
        return options

    def viewport_options(self):
        return {'viewport':{'width':1440,'height':1000}} if self.headless else {'no_viewport':True}

    def _load_cookies(self) -> List[Dict[str, Any]]:
        """Đọc và chuẩn hóa danh sách cookie cho Playwright."""
        cookie_candidates = [
            COOKIES_DIR / "muse_cookie.json",
            COOKIES_DIR / "facebook_cookie.json",
        ]
        raw_data = None
        for p in cookie_candidates:
            if p.exists() and p.stat().st_size > 5:
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        raw_data = json.load(f)
                    break
                except Exception as e:
                    logger.warning(f"Lỗi đọc cookie {p}: {e}")

        if not raw_data:
            return []

        try:
            return normalize_muse_cookies(raw_data)
        except ValueError as e:
            logger.warning("Không sử dụng được cookie Muse AI: %s", e)
            return []

    async def run_jobs(self,jobs,cfg=None,on_event=None,before_start=None,on_complete=None,before_send=None):
        cfg=cfg or MuseConfig()
        caller=asyncio.get_running_loop()
        async def forward(callback,*args):
            if sys.platform=='win32':
                return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(callback(*args),caller))
            return await callback(*args)
        async def batch():
            cfg._headless=self.headless
            cfg._setup_lock=asyncio.Lock()
            cfg._halt=asyncio.Event()
            cfg._on_event=(lambda *args:forward(on_event,*args)) if on_event else None
            cfg._before_start=(lambda *args:forward(before_start,*args)) if before_start else None
            cfg._before_send=(lambda *args:forward(before_send,*args)) if before_send else None
            semaphore=asyncio.Semaphore(cfg.max_concurrent)
            async with async_playwright() as driver:
                browser=await driver.chromium.launch(**self.launch_options())
                try:
                    state=COOKIES_DIR/'muse_state.json'
                    storage_state=json.loads(state.read_text(encoding='utf-8')) if state.exists() else None
                    cookies=self._load_cookies()
                    tasks=[]
                    async def execute(job):
                        async with semaphore:
                            if cfg._halt.is_set():
                                return MuseError('worker_stopped','Worker đã dừng.')
                            for attempt in range(2):
                                # Separate localStorage, BroadcastChannel and service workers per job.
                                # Copy credentials only; never share the live Muse client session.
                                context=await browser.new_context(**self.viewport_options(),accept_downloads=True,
                                    storage_state=storage_state)
                                try:
                                    if cookies: await context.add_cookies(cookies)
                                    page=await context.new_page()
                                    result=await run_job(page,job,cfg)
                                    if on_complete: await forward(on_complete,job.video_id,result)
                                    return result
                                except MuseError as error:
                                    if error.error_type=='muse_chua_san_sang' and attempt==0 and not cfg._halt.is_set():
                                        await emit(cfg,job,'muse.retry','Muse chưa sẵn sàng; mở lại phiên một lần vì chưa gửi prompt.','warning')
                                        continue
                                    # Let already submitted sibling jobs finish; halt blocks new setup only.
                                    if on_complete: await forward(on_complete,job.video_id,error)
                                    return error
                                finally:
                                    await context.close()
                    tasks=[asyncio.create_task(execute(job)) for job in jobs]
                    return await asyncio.gather(*tasks,return_exceptions=True)
                finally:
                    await browser.close()
        media_binary('ffprobe')
        if sys.platform=='win32':
            def threaded():
                with asyncio.Runner(loop_factory=asyncio.ProactorEventLoop) as runner:
                    return runner.run(batch())
            return await asyncio.to_thread(threaded)
        return await batch()

    async def generate_video(self,video_id,prompt_text,on_log=None,timeout_seconds=900):
        async def event(vid,event_type,level,message):
            if on_log: await on_log(event_type=event_type,level=level,message=message)
        outcomes=await self.run_jobs([MuseJob(video_id,prompt_text,VIDEOS_DIR/f'{video_id}.mp4')],
            MuseConfig(video_timeout_s=timeout_seconds),event)
        result=outcomes[0]
        if isinstance(result,BaseException): raise result
        return result

muse_worker=MuseWorker()
