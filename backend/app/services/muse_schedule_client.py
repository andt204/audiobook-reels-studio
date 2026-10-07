"""One prompt per batch; structured receipts, no inferred success from prose."""
import asyncio,json,sys,logging
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
from backend.app.config import COOKIES_DIR,MUSE_AI_URL
from backend.app.services.muse_worker import MuseWorker,wait_connection,wait_send_confirmation
from backend.app.services.muse_result import snapshot,check_chat,chat_identity
from backend.app.services.selectors import SEL
from backend.app.services.schedule_models import instant

def json_objects(text):
    decoder=json.JSONDecoder()
    for index,char in enumerate(text):
        if char!='{': continue
        try: value,_=decoder.raw_decode(text[index:])
        except ValueError: continue
        if isinstance(value,dict): yield value

def envelope(text,payload):
    for value in json_objects(text):
        if value.get('request_id')==payload['request_id'] and value.get('page')==payload['page'] and isinstance(value.get('items'),list):
            if payload['action']=='schedule' and value.get('batch_id')!=payload['batch_id']: continue
            return value
    return None

def receipt_items(response,payload):
    """Validate every receipt independently; duplicate keys and omissions stay unknown."""
    expected={i['schedule_key']:i for i in payload['items']}
    results={}
    if not isinstance(response,dict) or not isinstance(response.get('items'),list) or response.get('request_id')!=payload['request_id'] or response.get('page')!=payload['page']: return results
    if payload['action']=='schedule' and response.get('batch_id')!=payload['batch_id']: return results
    grouped={}
    for item in response.get('items',[]):
        if isinstance(item,dict) and isinstance(item.get('schedule_key'),str): grouped.setdefault(item['schedule_key'],[]).append(item)
    allowed={'schedule':{'accepted','rejected','unsupported'},'cancel':{'cancelled','already_posted','not_found','failed'},'query':{'scheduled','posted','cancelled','not_found'}}[payload['action']]
    for key,wanted in expected.items():
        group=grouped.get(key,[])
        if len(group)!=1: continue
        item=group[0]
        if not isinstance(item.get('status'),str) or item['status'] not in allowed: continue
        if payload['action']=='schedule':
            if item.get('video_id')!=wanted['video_id'] or item.get('video_name')!=wanted['video_name']: continue
        if item['status'] in ('accepted','scheduled'):
            has_id=isinstance(item.get('schedule_id'),str) and bool(item['schedule_id'].strip())
            if not has_id:
                # A real Business Suite receipt may expose only the Page's scheduled list.
                # Trust Muse's per-video confirmation, never invent a remote ID.
                try: link=urlsplit(item.get('schedule_url') or '')
                except (ValueError,TypeError): continue
                if link.scheme!='https' or link.hostname!='business.facebook.com' or link.username or link.password: continue
                if not link.path.startswith('/latest/') or not isinstance(item.get('reason'),str) or not item['reason'].strip(): continue
                if item.get('video_id')!=wanted['video_id'] or item.get('video_name')!=wanted['video_name']: continue
                item={**item,'schedule_id':None}
            try:
                actual=instant(item['scheduled_at']);planned=instant(wanted['scheduled_at'])
                if actual.replace(second=0,microsecond=0)!=planned.replace(second=0,microsecond=0): continue
            except (KeyError,ValueError,TypeError): continue
        if item['status'] in ('posted','already_posted'):
            if not isinstance(item.get('post_url'),str): continue
            try: parsed=urlsplit(item['post_url'])
            except ValueError: continue
            if parsed.scheme!='https' or parsed.hostname not in ('facebook.com','www.facebook.com','m.facebook.com'): continue
            import re
            if not re.search(r'/(reel|reels|videos)/\d+',parsed.path) and 'story_fbid=' not in parsed.query: continue
        results[key]=item
    return results

def build_prompt(payload):
    rules={
      'schedule':'LÊN LỊCH cho toàn bộ danh sách video trong một đợt. Không đăng ngay; đăng từng video đúng scheduled_at (UTC+7), lên đúng page, caption/hashtags và nhãn AI theo ai_label (true bật, false tắt). Giữ nguyên video, không tạo lại. Dùng link chat gốc để tìm đúng video. Nếu lỡ giờ hoặc ra ngoài khung, không đăng bù, không đăng dồn; báo lại lỗi. Không thêm bài khác, không đưa mã hoặc tên lưu trữ vào video/caption. Nếu không thể tự thực thi đúng giờ thì trả unsupported, không giả accepted. Mỗi mục trả schedule_key, video_id, video_name, status accepted/rejected/unsupported, scheduled_at, schedule_id, reason.',
      'cancel':'HỦY lịch của các mục được liệt kê nếu CHƯA đăng. Không xóa bài đã đăng. Mỗi mục trả schedule_key, status cancelled/already_posted/not_found/failed, post_url, reason. Không giả xác nhận. Chỉ nhắm đúng thế hệ và schedule_id nếu có; nếu thiếu ID thì đối chiếu duy nhất đúng bài trên giao diện theo hướng dẫn bên dưới, không hủy lịch khác.',
      'query':'CHỈ ĐỌC, không đăng, hủy hoặc sửa gì. Liệt kê tất cả lịch đang chờ và bài đã đăng trong 72 giờ qua của page, đồng thời tra cứu riêng toàn bộ schedule_key được yêu cầu kể cả ngoài 72 giờ. Mỗi mục trả schedule_key, schedule_id, scheduled_at, status scheduled/posted/cancelled/not_found, post_url. Nếu không tra cứu chắc chắn không có lịch đang hiệu lực thì không trả not_found. Thêm complete=true chỉ khi danh sách toàn trang đầy đủ; false nếu thiếu hoặc không hỗ trợ.'
    }
    ui_rules='''
Ưu tiên lên lịch gốc của Facebook bằng trình duyệt trong Meta Business Suite; nếu connector lỗi 403, vẫn thử đường giao diện. Không dùng cron hoặc đăng ngay thay thế.
Chỉ accepted/scheduled khi thấy đúng Reel trong Content > Scheduled, đúng Page và thời điểm thực tế (UTC+7). Kiểm tra đã đăng/đã hẹn để tránh trùng trước khi tạo lịch.
Nếu giao diện không cung cấp schedule_id, trả null, kèm schedule_url thật và reason mô tả việc đối chiếu đúng video, Page, ngày giờ và caption. Mỗi mục luôn trả video_id và video_name. Không bịa ID hoặc coi link danh sách lịch là ID riêng của bài.
Khi tra cứu hoặc hủy mà schedule_id=null: mở schedule_url, tìm đúng video theo video_id/video_name, giờ đã hẹn và caption, dùng chat_url để đối chiếu nguồn. Nếu không xác định duy nhất được thì báo không chắc chắn/failed, không thao tác nhầm bài. Không xóa bài đã đăng.
Nhãn AI chỉ theo ai_label; false nghĩa là không bật.
'''
    return rules[payload['action']]+ui_rules+'\nTrả đúng một khối JSON gồm request_id, batch_id (nếu có), page, items (một kết quả mỗi mục), complete (cho query). Chưa làm được phải báo rõ, không bịa ID/lịch/link.\nDữ liệu:\n'+json.dumps(payload,ensure_ascii=False,indent=2)

class MuseScheduleClient:
    async def execute(self,payload,chat_url,before_send,on_chat):
        caller=asyncio.get_running_loop()
        async def callback(fn,*args):
            if sys.platform=='win32': return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(fn(*args),caller))
            return await fn(*args)
        async def run():
            worker=MuseWorker()
            async with async_playwright() as p:
                browser=await p.chromium.launch(**worker.launch_options())
                try:
                    state=COOKIES_DIR/'muse_state.json'
                    ctx=await browser.new_context(**worker.viewport_options(),storage_state=str(state) if state.exists() else None)
                    cookies=worker._load_cookies()
                    if cookies: await ctx.add_cookies(cookies)
                    page=await ctx.new_page()
                    await page.goto(chat_url or MUSE_AI_URL,wait_until='domcontentloaded',timeout=45000)
                    await page.locator(SEL.input).wait_for(timeout=45000)
                    await wait_connection(page)
                    if not chat_url:
                        await wait_connection(page,required_selector=SEL.new_side_chat)
                        previous_url=page.url;previous_identity=await chat_identity(page)
                        await page.locator(SEL.new_side_chat).click()
                        await page.locator(SEL.chat_root).first.wait_for(state='attached',timeout=30000)
                        await wait_connection(page)
                        if page.url==previous_url and (previous_identity is None or await chat_identity(page)==previous_identity): raise RuntimeError('Chưa xác minh side chat điều phối mới; chưa gửi lệnh.')
                        initial=await snapshot(page)
                        if initial['texts'] or any(initial['videos']): raise RuntimeError('Không xác minh được chat điều phối trống.')
                    else:
                        await check_chat(page,chat_url)
                        # History may hydrate after the composer; read the entire receipt later,
                        # always bound to a fresh request_id rather than a fragile count.
                    prompt=build_prompt(payload)
                    await page.locator(SEL.input).fill(prompt)
                    if '/thread/' in page.url and not page.url.endswith('/new'): await callback(on_chat,page.url)
                    if not await callback(before_send): raise RuntimeError('Lệnh bị tạm dừng trước khi gửi.')
                    await page.locator(SEL.input).press('Enter')
                    if '/thread/' in page.url and not page.url.endswith('/new'): await callback(on_chat,page.url)
                    await wait_send_confirmation(page,prompt)
                    logging.getLogger('uvicorn.error.schedule').info('[LỊCH MUSE] Giao diện xác nhận gửi lệnh %s; chờ JSON tối đa 15 phút.',payload['action'])
                    if '/thread/' not in page.url or page.url.endswith('/new'): raise RuntimeError('Không đọc được URL chat điều phối.')
                    await callback(on_chat,page.url)
                    url=page.url;deadline=asyncio.get_running_loop().time()+900
                    previous=None;stable=None
                    while asyncio.get_running_loop().time()<deadline:
                        await check_chat(page,url)
                        current=await snapshot(page);reply='\n'.join(current['texts'])
                        result=envelope(reply,payload)
                        if result and not current['busy']:
                            signature=json.dumps(result,sort_keys=True,ensure_ascii=False)
                            if signature!=previous: previous=signature;stable=asyncio.get_running_loop().time()
                            elif asyncio.get_running_loop().time()-stable>=5: return result
                        else: previous=stable=None
                        await asyncio.sleep(2)
                    return None
                finally: await browser.close()
        if sys.platform=='win32':
            def threaded():
                with asyncio.Runner(loop_factory=asyncio.ProactorEventLoop) as runner: return runner.run(run())
            return await asyncio.to_thread(threaded)
        return await run()
