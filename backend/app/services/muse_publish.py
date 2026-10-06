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


async def wait_approved_history(page,payload,timeout=90,settle_s=2,poll_s=.5):
    """The composer becomes ready before persisted message history has hydrated."""
    loop=asyncio.get_running_loop()
    deadline=loop.time()+timeout
    signature=None;stable_since=None;current=None;matched=[];has_id=False;has_name=False
    while loop.time()<deadline:
        await check_chat(page,payload['chat_url'])
        try:
            current=await snapshot(page)
        except MuseError as error:
            if error.error_type!='giao_dien_doi': raise
            signature=stable_since=None
            await asyncio.sleep(poll_s)
            continue
        matched=[v for group in current['videos'] for v in group
                 if v.get('message_id')==payload['message_id'] and v['video_index']==payload['video_index']]
        text='\n'.join(current['texts'])
        has_id=payload['video_id'] in text
        has_name=payload['video_name'] in text
        if len(matched)==1 and has_id and has_name and not current['busy']:
            value=(tuple(current['texts']),tuple((v.get('message_id'),v['video_index'],v['src'])
                   for group in current['videos'] for v in group))
            if value!=signature: signature=value;stable_since=loop.time()
            elif loop.time()-stable_since>=settle_s: return current
        else: signature=stable_since=None
        await asyncio.sleep(poll_s)
    messages=len(current['texts']) if current else 0
    raise MuseError('khong_xac_minh_video',
        f'Hết thời gian tải lịch sử chat: {messages} tin Muse, {len(matched)} video khớp tin nhắn; '
        f'ID: {"có" if has_id else "chưa thấy"}, tên: {"có" if has_name else "chưa thấy"}. Chưa gửi yêu cầu đăng.')


async def wait_publish_json(page,payload,baseline=0,timeout=900,settle_s=3,poll_s=2):
    loop=asyncio.get_running_loop();deadline=loop.time()+timeout
    previous=None;stable=None;reply=''
    while loop.time()<deadline:
        await check_chat(page,payload['chat_url'])
        try: current=await snapshot(page)
        except MuseError as error:
            if error.error_type!='giao_dien_doi': raise
            await asyncio.sleep(poll_s)
            continue
        reply='\n'.join(current['texts'][baseline:])
        result=extract_result(reply,payload)
        # Progress prose and completed tool widgets are not the final response.
        if result and not current['busy']:
            if reply!=previous: previous=reply;stable=loop.time()
            elif loop.time()-stable>=settle_s: return result,reply
        else: previous=stable=None
        await asyncio.sleep(poll_s)
    return None,reply


async def send_publish_request(payload,on_event,before_send,recover_only=False):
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
                await forward(on_event,'publish.history','Đang chờ lịch sử chat tải đủ để đối chiếu video, ID và tên đã duyệt.')
                if recover_only:
                    result,reply=await wait_publish_json(page,payload,timeout=120)
                    return {'status':'dang_chua_ro','url':result['post_url'] if result else None,'reply':reply,
                            'detail':'Đã nhận JSON và link bài đăng từ Muse; cần xác nhận Facebook.' if result else 'Chưa nhận JSON kết quả; không gửi lại yêu cầu đăng.'}
                initial=await wait_approved_history(page,payload)
                await forward(on_event,'publish.verified','Đã đối chiếu đúng tin nhắn video và nhãn đã duyệt trong chat gốc.')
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
                result,reply=await wait_publish_json(page,payload,baseline=len(initial['texts']))
                if result:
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
                return {'status':'dang_chua_ro','reply':reply,'detail':'Hết giờ sau khi gửi yêu cầu đăng; không tự gửi lại.'}
            finally: await browser.close()
    if sys.platform=='win32':
        def threaded():
            with asyncio.Runner(loop_factory=asyncio.ProactorEventLoop) as runner: return runner.run(execute())
        return await asyncio.to_thread(threaded)
    return await execute()
