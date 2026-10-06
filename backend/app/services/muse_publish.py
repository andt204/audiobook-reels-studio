"""Send one approved publishing request in its original Muse side chat."""
import asyncio
import hashlib
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
from backend.app.config import COOKIES_DIR
from backend.app.services.muse_worker import MuseWorker,wait_connection,wait_send_confirmation
from backend.app.services.muse_result import snapshot,check_chat
from backend.app.services.muse_types import MuseError
from backend.app.services.selectors import SEL
from backend.app.services.prompt_builder import PromptBuilder
from backend.app.services.publish_identity import public_payload,extract_result


async def send_publish_request(payload,on_event,before_send):
    caller=asyncio.get_running_loop()
    async def forward(callback,*args):
        if sys.platform=='win32':
            return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(callback(*args),caller))
        return await callback(*args)
    async def execute():
        worker=MuseWorker()
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=worker.headless,slow_mo=worker.slow_mo,
                args=['--start-maximized','--disable-background-timer-throttling'])
            try:
                state=COOKIES_DIR/'muse_state.json'
                context=await browser.new_context(accept_downloads=True,no_viewport=True,
                    storage_state=str(state) if state.exists() else None)
                cookies=worker._load_cookies()
                if cookies: await context.add_cookies(cookies)
                page=await context.new_page()
                await forward(on_event,'publish.opening','Đang mở chat gốc để đăng video đã duyệt.')
                await page.goto(payload['chat_url'],wait_until='domcontentloaded',timeout=45000)
                await page.locator(SEL.input).wait_for(timeout=30000)
                await page.bring_to_front()
                await wait_connection(page)
                await check_chat(page,payload['chat_url'])
                initial=await snapshot(page)
                players=[video for group in initial['videos'] for video in group
                    if video.get('message_id')==payload['message_id'] and video['video_index']==payload['video_index']]
                if len(players)!=1 or payload['video_id'] not in '\n'.join(initial['texts']):
                    raise MuseError('khong_xac_minh_video','Không xác minh được video và nhãn đã duyệt trong chat gốc. Chưa gửi yêu cầu đăng.')
                digest=await asyncio.to_thread(lambda:hashlib.sha256(Path(payload['file_path']).read_bytes()).hexdigest())
                if digest!=payload['sha256']: raise MuseError('file_da_doi','File video đã thay đổi. Chưa gửi yêu cầu đăng.')
                prompt=PromptBuilder.publish_prompt(public_payload(payload))
                await page.locator(SEL.input).fill(prompt)
                if not await forward(before_send): raise MuseError('publish_paused','Pipeline hoặc hồ sơ đã tạm dừng; chưa gửi yêu cầu đăng.')
                # Journal persisted before the first potentially irreversible browser action.
                if SEL.send: await page.locator(SEL.send).click()
                else: await page.locator(SEL.input).press('Enter')
                await wait_send_confirmation(page,prompt)
                await forward(on_event,'publish.sent','Đã gửi yêu cầu đăng theo ID và tên video; đang chờ bằng chứng bài đăng.')
                baseline=len(initial['texts']);deadline=asyncio.get_running_loop().time()+300
                previous=None;stable=None;reply=''
                while asyncio.get_running_loop().time()<deadline:
                    await check_chat(page,payload['chat_url'])
                    current=await snapshot(page)
                    reply='\n'.join(current['texts'][baseline:])
                    if reply and not current['busy']:
                        if reply!=previous: previous=reply;stable=asyncio.get_running_loop().time()
                        elif stable and asyncio.get_running_loop().time()-stable>=10:
                            result=extract_result(reply,payload)
                            if not result: return {'status':'dang_chua_ro','reply':reply,'detail':'Muse chưa trả bằng chứng bài đăng khớp ID, tên và trang đích.'}
                            # A response from Muse alone is insufficient proof of publication.
                            verify=await context.new_page()
                            verified=False
                            try:
                                await verify.goto(result['post_url'],wait_until='domcontentloaded',timeout=30000)
                                await verify.wait_for_timeout(3000)
                                visible=await verify.locator('body').inner_text()
                                targets=await verify.locator('a[href]').evaluate_all('nodes => nodes.map(n=>n.href)')
                                target=payload['page'].rstrip('/')
                                page_match=any(link.rstrip('/')==target for link in targets) if target.startswith('https:') else any('id='+target in link for link in targets)
                                caption=payload['caption'].strip()
                                verified=bool(page_match and caption and caption in visible and await verify.locator('video').count())
                                if urlsplit(verify.url).hostname not in ('facebook.com','www.facebook.com','m.facebook.com'): verified=False
                            except Exception: verified=False
                            return {'status':'da_dang' if verified else 'dang_chua_ro','url':result['post_url'],
                                'reply':reply,'detail':'' if verified else 'Muse trả link bài đăng; chưa đọc đủ bằng chứng từ Facebook. Cần xác nhận thủ công.'}
                    await asyncio.sleep(2)
                return {'status':'dang_chua_ro','reply':reply,'detail':'Hết giờ sau khi gửi yêu cầu đăng; không tự gửi lại.'}
            finally: await browser.close()
    if sys.platform=='win32':
        def threaded():
            with asyncio.Runner(loop_factory=asyncio.ProactorEventLoop) as runner: return runner.run(execute())
        return await asyncio.to_thread(threaded)
    return await execute()
