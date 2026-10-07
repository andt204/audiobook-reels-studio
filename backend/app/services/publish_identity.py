"""Freeze the approved labels, destination and file; never infer labels for old videos."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit,parse_qs


def valid_page(value):
    value=str(value or '').strip()
    if value.isdigit(): return value
    parsed=urlsplit(value)
    if parsed.scheme=='https' and parsed.hostname in ('facebook.com','www.facebook.com','m.facebook.com') and parsed.path.strip('/'):
        return value
    if value and len(value)<=250 and '://' not in value: return value
    return ''


def freeze_payload(video,profile,caption,hashtags,request_id,verify_file=True):
    page=valid_page((profile or {}).get('facebook_page_target'))
    if not page: return None,'Chưa có trang Facebook đích. Điền tên trang, URL hoặc Page ID trong hồ sơ rồi yêu cầu đăng.'
    if not video.get('muse_video_id') or not video.get('muse_video_name'):
        return None,'Video cũ chưa có ID/tên lưu Muse. Không tự gán nhãn để đăng.'
    if not video.get('muse_identity_ack') or not video.get('muse_message_id'):
        return None,'Muse chưa xác nhận nhãn hoặc thiếu định danh tin nhắn video. Chưa gửi yêu cầu đăng.'
    chat=urlsplit(video.get('chat_url') or '')
    if chat.scheme!='https' or chat.hostname!='muse.ai' or not chat.path.startswith('/thread/') or chat.path.endswith('/new'):
        return None,'Chưa có side chat gốc hợp lệ.'
    path=Path(video.get('path_video') or '')
    if verify_file and not path.is_file(): return None,'Không tìm thấy file video đã duyệt.'
    digest=hashlib.sha256(path.read_bytes()).hexdigest() if verify_file else video.get('video_sha256')
    if not digest: return None,'Thiếu mã kiểm chứng file video.'
    if digest!=video.get('video_sha256'): return None,'File đã thay đổi so với video nhận từ Muse; cần kiểm tra lại.'
    if isinstance(hashtags,str):
        try: hashtags=json.loads(hashtags)
        except ValueError: hashtags=[]
    schedule_config=json.loads((profile or {}).get('schedule_config_json') or '{}')
    return {'publish_request_id':request_id,'video_id':video['muse_video_id'],
            'video_name':video['muse_video_name'],'page':page,'caption':caption or '',
            'hashtags':hashtags or [],'chat_url':video['chat_url'],
            'message_id':video['muse_message_id'],'video_index':video.get('muse_video_index') or 0,
            'file_path':str(path),'sha256':digest,'ai_label':schedule_config.get('ai_label',True)},None


def public_payload(payload):
    return {**{key:payload[key] for key in ('publish_request_id','video_id','video_name','page','caption','hashtags')},'ai_label':payload.get('ai_label',True)}


def extract_result(text,payload):
    decoder=json.JSONDecoder()
    for index,char in enumerate(text):
        if char!='{': continue
        try: result,_=decoder.raw_decode(text[index:])
        except ValueError: continue
        if not isinstance(result,dict): continue
        if any(result.get(key)!=payload[key] for key in ('publish_request_id','video_id','video_name','page')): continue
        url=result.get('post_url') or ''
        parsed=urlsplit(url)
        query=parse_qs(parsed.query)
        if result.get('status')!='published': return None
        if parsed.scheme!='https' or parsed.hostname not in ('facebook.com','www.facebook.com','m.facebook.com'): return None
        import re
        match=re.search(r'/(?:reel|reels|videos)/(\d+)',parsed.path)
        post_id=match.group(1) if match else (query.get('story_fbid') or [''])[0]
        if not post_id or str(result.get('post_id'))!=post_id: return None
        return result
    return None
