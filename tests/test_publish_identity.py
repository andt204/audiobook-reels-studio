import hashlib
import json
import pytest
from backend.app.services.publish_identity import freeze_payload, extract_result, public_payload
from backend.app.services.prompt_builder import PromptBuilder


def test_labels_and_approved_payload(tmp_path):
    file=tmp_path/'video.mp4'; file.write_bytes(b'approved video fixture')
    video={'muse_video_id':'ARS-P1-J16-R1','muse_video_name':'Bình yên',
           'muse_identity_ack':1,'muse_message_id':'message-1','muse_video_index':0,
           'chat_url':'https://muse.ai/thread/35934e9d-842a-4c5c-8202-4c70a9651c65',
           'path_video':str(file),'video_sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
    payload,error=freeze_payload(video,{'facebook_page_target':'Sách Nói - Bạn Nghe'},'Caption',['#sach'],'publish-16')
    assert not error and payload['page']=='Sách Nói - Bạn Nghe'
    assert 'file_path' not in public_payload(payload)
    prompt=PromptBuilder.publish_prompt(public_payload(payload))
    assert video['muse_video_id'] in prompt and video['muse_video_name'] in prompt
    assert 'không tạo lại' in prompt and 'nhiều trang cùng tên' in prompt
    note=PromptBuilder.identity_note(video['muse_video_id'],video['muse_video_name'])
    assert 'Video ID' in note and 'phụ đề' in note and 'lời đọc' in note
    result={**public_payload(payload),'status':'published','post_id':'12345','post_url':'https://www.facebook.com/reel/12345'}
    assert extract_result(json.dumps(result),payload)==result
    for key,value in [('video_id','other'),('page','other'),('post_id','999'),('post_url','https://example.com/reel/12345')]:
        assert extract_result(json.dumps({**result,key:value}),payload) is None
    file.write_bytes(b'changed')
    assert freeze_payload(video,{'facebook_page_target':'Sách Nói - Bạn Nghe'},'',[],'publish-16')[0] is None


@pytest.mark.asyncio
async def test_approval_freezes_identity_and_caption(repo,tmp_path):
    profile=await repo.create_profile({'name':'test','prompt_mau':'{topic}','facebook_page_target':'Sách Nói - Bạn Nghe'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'Bình yên','thong_diep':'test'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    await repo.update_video(video['id'],{'status':'dang_tao'})
    label,name=await repo.reserve_muse_identity(video['id'])
    assert label==f"ARS-P{profile['id']}-J{video['id']}-R1" and name=='Bình yên'
    file=tmp_path/'approved.mp4';file.write_bytes(b'fixture')
    await repo.conn.execute("UPDATE videos SET status='cho_duyet_video',path_video=?,chat_url=?,muse_identity_ack=1,muse_message_id='m1',video_sha256=? WHERE id=?",(str(file),'https://muse.ai/thread/35934e9d-842a-4c5c-8202-4c70a9651c65',hashlib.sha256(file.read_bytes()).hexdigest(),video['id']))
    _,post=await repo.atomic_approve_video(video['id'],caption='Approved caption',hashtags=['#sach'])
    payload=json.loads(post['publish_payload'])
    assert post['publish_requested']==1
    assert payload['caption']=='Approved caption' and payload['hashtags']==['#sach']
    assert payload['video_id']==label and payload['page']=='Sách Nói - Bạn Nghe'
    await repo.update_video(video['id'],{'caption':'changed'})
    assert json.loads((await repo.get_post_by_video_id(video['id']))['publish_payload'])['caption']=='Approved caption'


@pytest.mark.asyncio
async def test_dispatch_never_resends_uncertain_post(repo,test_db_path,monkeypatch):
    from backend.app.services import publisher
    profile=await repo.create_profile({'name':'test','prompt_mau':'{topic}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'test','thong_diep':'test'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    await repo.update_video(video['id'],{'status':'cho_duyet_video'})
    await repo.atomic_approve_video(video['id'])
    cursor=await repo.conn.execute('SELECT id FROM posts WHERE video_id=?',(video['id'],))
    post_id=(await cursor.fetchone())[0]
    calls=[]
    async def fake_send(payload,event,before_send):
        calls.append(payload)
        assert await before_send()
        raise RuntimeError('connection lost after submission')
    monkeypatch.setattr(publisher,'send_publish_request',fake_send)
    # Legacy approvals are never automatically published.
    await publisher.dispatch_publish_once(test_db_path)
    assert not calls
    from backend.app.services.publish_schedule import utcnow,iso
    from datetime import timedelta
    now=utcnow()
    await repo.conn.execute("UPDATE posts SET publish_requested=1,publish_payload='{}',scheduled_at=?,window_end=? WHERE id=?",(iso(now),iso(now+timedelta(minutes=5)),post_id))
    await publisher.dispatch_publish_once(test_db_path)
    await publisher.dispatch_publish_once(test_db_path)
    assert len(calls)==1
    cursor=await repo.conn.execute('SELECT status,publish_sent_at FROM posts WHERE id=?',(post_id,))
    row=await cursor.fetchone()
    assert row['status']=='dang_chua_ro' and row['publish_sent_at']
    from backend.app.db import InvalidStateTransitionError
    with pytest.raises(InvalidStateTransitionError):
        await repo.confirm_post_status(post_id,'retry_publish')
    # A saved matching Muse JSON can resolve the state without browser submission.
    payload={'publish_request_id':'publish-17','video_id':'ARS-P1-J17-R1',
             'video_name':'test','page':'Sách Nói - Bạn Nghe'}
    response={**payload,'status':'published','post_id':'12345','post_url':'https://www.facebook.com/reel/12345'}
    await repo.conn.execute('UPDATE posts SET publish_payload=?,publish_reply=? WHERE id=?',
                            (json.dumps(payload),json.dumps(response),post_id))
    await publisher.recover_publish_once(test_db_path)
    assert len(calls)==1
    post=await repo.get_post_by_video_id(video['id'])
    assert post['status']=='da_dang' and post['posted_at']
    assert post['platform_post_url']==response['post_url']
    assert post['error_message'] is None
