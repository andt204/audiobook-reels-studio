import asyncio
from unittest.mock import AsyncMock,Mock
from pathlib import Path
import pytest
from backend.app.services.muse_types import MuseConfig,MuseError
from backend.app.services.muse_result import ReplyTracker,validate,safe_url,safe_detail,check_chat,download_video


def current(texts,urls=None,busy=False):
    groups=[[] for _ in texts]
    for index,url in enumerate(urls or []):
        groups[-1].append({'message_index':len(texts)-1,'video_index':index,'src':url})
    return {'texts':texts,'videos':groups,'busy':busy}

def test_video_settles_ten_seconds():
    tracker=ReplyTracker(0,MuseConfig())
    state=current(['arbitrary final prose'],['one.mp4'])
    assert tracker.update(state,0) is None
    assert tracker.update(state,9) is None
    assert tracker.update(state,10)[0]['src']=='one.mp4'

def test_text_only_grace_180():
    tracker=ReplyTracker(0,MuseConfig())
    state=current(['Muse question'])
    assert tracker.update(state,0) is None
    assert tracker.update(state,10) is None
    assert tracker.update(state,179) is None
    with pytest.raises(MuseError) as error:tracker.update(state,180)
    assert error.value.error_type=='muse_khong_tra_video' and error.value.reply=='Muse question'

def test_intermediate_text_then_last_of_multiple_videos():
    tracker=ReplyTracker(1,MuseConfig())
    assert tracker.update(current(['old','creating']),0) is None
    state=current(['old','creating','note reused scene'],['first.mp4','last.mp4'])
    assert tracker.update(state,120) is None
    result=tracker.update(state,130)
    assert result[0]['src']=='last.mp4' and result[2]==2 and result[1]=='creating\nnote reused scene'

def test_busy_and_equal_length_edits_reset_stability():
    tracker=ReplyTracker(0,MuseConfig())
    tracker.update(current(['abc'],['one.mp4']),0)
    assert tracker.update(current(['abc'],['one.mp4'],True),11) is None
    assert tracker.update(current(['xyz'],['one.mp4']),12) is None
    assert tracker.update(current(['xyz'],['one.mp4']),21) is None
    assert tracker.update(current(['xyz'],['one.mp4']),22)

def meta(**updates):
    data={'width':720,'height':1280,'duration':24,'has_audio':True,'size':200000,'fps':29.97}
    data.update(updates);return data

@pytest.mark.parametrize('data',[meta(width=1280,height=720),meta(duration=15.5),meta(duration=27),meta(has_audio=False),meta(size=199999),meta(size=400*1024*1024)])
def test_invalid_video(data):assert validate(data,MuseConfig())
@pytest.mark.parametrize('duration',[16,16.5,18,20,24,26])
def test_valid_duration(duration):assert validate(meta(duration=duration),MuseConfig())==[]

def test_tokens_are_removed():
    assert safe_url('https://host.test/video.mp4?token=secret#secret')=='https://host.test/video.mp4'
    assert 'secret' not in safe_detail('failed https://host.test/file.mp4?token=secret')

@pytest.mark.asyncio
async def test_chat_changed_and_login_detected():
    page=Mock();page.url='https://muse.ai/chat/new'
    marker=Mock();marker.count=AsyncMock(return_value=0);page.locator.return_value=marker
    with pytest.raises(MuseError) as error:await check_chat(page,'https://muse.ai/chat/old')
    assert error.value.error_type=='chat_bi_doi'
    page.url='https://muse.ai/login'
    with pytest.raises(MuseError) as error:await check_chat(page,'https://muse.ai/chat/old')
    assert error.value.error_type=='cookie_het_han'

@pytest.mark.asyncio
async def test_direct_download_uses_context_cookie_and_size_limit(tmp_path):
    page=Mock();page.url='https://muse.ai/chat/job'
    marker=Mock();marker.count=AsyncMock(return_value=0);page.locator.return_value=marker
    response=Mock();response.status=200;response.headers={'content-length':'200001'}
    response.body=AsyncMock(return_value=b'x'*200001);response.dispose=AsyncMock()
    page.context.request.get=AsyncMock(return_value=response)
    part=tmp_path/'video.part'
    method=await download_video(page,{'src':'https://host/video?token=secret'},part,MuseConfig(),page.url)
    assert method=='src' and part.stat().st_size==200001
    response.dispose.assert_awaited_once()
    response.headers={'content-length':str(301*1024*1024)}
    with pytest.raises(MuseError) as error:await download_video(page,{'src':'https://host/video'},part,MuseConfig(),page.url)
    assert error.value.error_type=='video_khong_hop_le'
