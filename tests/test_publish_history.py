from unittest.mock import AsyncMock
import pytest
from backend.app.services import muse_publish
from backend.app.services.muse_types import MuseError

PAYLOAD={'chat_url':'https://muse.ai/thread/example','message_id':'approved',
         'video_index':0,'video_id':'ARS-P1-J17-R1','video_name':'Approved title'}
EMPTY={'texts':[],'videos':[],'busy':False}
READY={'texts':['ARS-P1-J17-R1 Approved title'],
       'videos':[[{'message_id':'approved','video_index':0,'src':'blob:video'}]],'busy':False}


@pytest.mark.asyncio
async def test_waits_for_delayed_history_and_separate_label(monkeypatch):
    player_only={**READY,'texts':['']}
    snapshots=[EMPTY,EMPTY,player_only,READY]
    async def read(page): return snapshots.pop(0) if snapshots else READY
    monkeypatch.setattr(muse_publish,'snapshot',read)
    check=AsyncMock();monkeypatch.setattr(muse_publish,'check_chat',check)
    assert await muse_publish.wait_approved_history(None,PAYLOAD,timeout=.2,settle_s=.002,poll_s=.001)==READY
    assert check.await_count>=5


@pytest.mark.asyncio
@pytest.mark.parametrize('state',[
    EMPTY,
    {**READY,'texts':['ARS-P1-J17-R1 Wrong title']},
    {**READY,'videos':[[{'message_id':'wrong','video_index':0,'src':'blob:video'}]]},
    {**READY,'videos':[READY['videos'][0]*2]},
    {**READY,'busy':True},
])
async def test_never_accepts_empty_wrong_or_ambiguous_history(monkeypatch,state):
    monkeypatch.setattr(muse_publish,'snapshot',AsyncMock(return_value=state))
    monkeypatch.setattr(muse_publish,'check_chat',AsyncMock())
    with pytest.raises(MuseError,match='Chưa gửi yêu cầu đăng'):
        await muse_publish.wait_approved_history(None,PAYLOAD,timeout=.015,settle_s=.002,poll_s=.001)


@pytest.mark.asyncio
async def test_progress_message_does_not_end_json_wait(monkeypatch):
    import json
    from backend.app.services.publish_identity import extract_result
    payload={**PAYLOAD,'publish_request_id':'publish-17','page':'Sách Nói - Bạn Nghe'}
    result={**payload,'status':'published','post_id':'12345','post_url':'https://www.facebook.com/reel/12345'}
    states=[{'texts':['Mình đã bắt đầu đăng'], 'videos':[],'busy':False}]*8
    final={'texts':['Mình đã bắt đầu đăng',json.dumps(result)],'videos':[],'busy':False}
    async def read(page): return states.pop(0) if states else final
    monkeypatch.setattr(muse_publish,'snapshot',read)
    monkeypatch.setattr(muse_publish,'check_chat',AsyncMock())
    found,reply=await muse_publish.wait_publish_json(None,payload,timeout=.2,settle_s=.002,poll_s=.001)
    assert found==result and extract_result(reply,payload)==result


@pytest.mark.asyncio
async def test_wrong_json_times_out_without_success(monkeypatch):
    payload={**PAYLOAD,'publish_request_id':'publish-17','page':'Sách Nói - Bạn Nghe'}
    monkeypatch.setattr(muse_publish,'snapshot',AsyncMock(return_value={'texts':['{"status":"published","video_id":"wrong"}'],'videos':[],'busy':False}))
    monkeypatch.setattr(muse_publish,'check_chat',AsyncMock())
    result,_=await muse_publish.wait_publish_json(None,payload,timeout=.015,settle_s=.002,poll_s=.001)
    assert result is None
