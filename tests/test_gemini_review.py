import json
from pathlib import Path
from unittest.mock import AsyncMock
import pytest
from backend.app.services.gemini_client import GeminiClient,GeminiUnavailable
from backend.app.services.prompt_builder import PromptBuilder
from backend.app.services import pipeline_runner
from backend.app.services.muse_worker import muse_worker
from backend.app.services.muse_types import MuseError


def draft():
    return {'phan_doan':[{'animation':'Phấn trắng chuyển động','loi_thoai':text} for text in
        ['Nếu bạn mệt...','...hãy chậm lại.','Dừng lại thôi...','...để giữ bình yên.','Bình an đến từ lựa chọn.']],
        'caption':'caption','hashtags':['#sachnoi'],'hook_tagline':'VÌ SAO CÀNG CỐ, BẠN CÀNG MỆT?'}

@pytest.mark.asyncio
async def test_review_uses_original_source_and_accepts_equivalent_name(monkeypatch):
    client=GeminiClient('test');requests=[]
    corrected=draft()
    corrected['phan_doan'][1]['loi_thoai']='Trong Chủ nghĩa tối giản, Greg McKeown gợi nhắc...'
    corrected['phan_doan'][1]['animation']='Cuốn sách nét phấn: Chủ nghĩa tối giản – Greg McKeown.'
    corrected['sach_tham_khao']='invented source'
    async def generate(text,temperature,validate,max_retries,on_retry):
        requests.append(text)
        return validate({'approved':True,'review_notes':['Đã sửa cách dẫn nguồn.'],'prompt_data':corrected})
    monkeypatch.setattr(client,'_generate_json',generate)
    result=await client.review_full_prompt(draft(),{'sach_tham_khao':'Essentialism - Greg McKeown'},{})
    assert len(requests)==1 and 'Essentialism - Greg McKeown' in requests[0]
    assert result['sach_tham_khao']=='Essentialism - Greg McKeown'
    assert 'Chủ nghĩa tối giản' in PromptBuilder.build_muse_prompt(result,{})

@pytest.mark.asyncio
async def test_rejected_review_does_not_return_draft(monkeypatch):
    client=GeminiClient('test')
    async def generate(text,temperature,validate,max_retries,on_retry):
        return validate({'approved':False,'review_notes':['Nguồn mâu thuẫn.'],'prompt_data':draft()})
    monkeypatch.setattr(client,'_generate_json',generate)
    with pytest.raises(RuntimeError,match='Nguồn mâu thuẫn'):
        await client.review_full_prompt(draft(),{'sach_tham_khao':'Book - Author'},{})

@pytest.mark.asyncio
async def test_review_rejects_invalid_structure(monkeypatch):
    client=GeminiClient('test')
    async def generate(text,temperature,validate,max_retries,on_retry):
        return validate({'approved':True,'prompt_data':{'phan_doan':[]}})
    monkeypatch.setattr(client,'_generate_json',generate)
    with pytest.raises(ValueError,match='5 phân đoạn'):
        await client.review_full_prompt(draft(),{}, {})

@pytest.mark.asyncio
async def test_review_outage_preserves_draft_and_retry_skips_generation(repo,monkeypatch):
    profile=await repo.create_profile({'name':'review','prompt_mau':'{topic} {message} {outline} {closing_line} {used_topics} {keywords}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message','sach_tham_khao':'Essentialism - Greg McKeown'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    generation=AsyncMock(return_value=draft())
    review=AsyncMock(side_effect=GeminiUnavailable('503'))
    worker=AsyncMock()
    monkeypatch.setattr(pipeline_runner.gemini_client,'generate_full_prompt',generation)
    monkeypatch.setattr(pipeline_runner.gemini_client,'review_full_prompt',review)
    monkeypatch.setattr(muse_worker,'run_jobs',worker)
    await pipeline_runner._run_pipeline_step(repo)
    stored=await repo.get_video_with_details(video['id'])
    assert stored['status']=='cho_tao' and json.loads(stored['gemini_draft_json'])==draft()
    assert not worker.called
    await repo.retry_video_render(video['id'])
    result=draft();result['sach_tham_khao']=idea['sach_tham_khao']
    review.side_effect=None;review.return_value=result
    worker.return_value=[MuseError('test','fake worker')]
    await pipeline_runner._run_pipeline_step(repo)
    assert generation.await_count==1 and review.await_count==2
    assert worker.await_count==1
    stored=await repo.get_video_with_details(video['id'])
    assert stored['gemini_draft_json'] is None and 'Tổng thời lượng dự kiến: 38.0 giây.' in stored['full_prompt_text']


@pytest.mark.asyncio
async def test_existing_prompt_is_reviewed_without_regenerating_draft(repo,monkeypatch):
    from backend.app.services.prompt_builder import BOOK_SOURCE_RULE
    profile=await repo.create_profile({'name':'legacy','prompt_mau':'{topic} {message} {outline} {closing_line} {used_topics} {keywords}'})
    idea=await repo.create_idea({'profile_id':profile['id'],'chu_de':'topic','thong_diep':'message'})
    _,video=await repo.atomic_approve_idea(idea['id'])
    await repo.update_video(video['id'],{'full_prompt_text':'[Global Style & Audio-Visual Flow]\n'+BOOK_SOURCE_RULE,'phan_doan':json.dumps(draft()['phan_doan'])})
    generation=AsyncMock(return_value=draft());review=AsyncMock(return_value=draft());worker=AsyncMock(return_value=[])
    monkeypatch.setattr(pipeline_runner.gemini_client,'generate_full_prompt',generation)
    monkeypatch.setattr(pipeline_runner.gemini_client,'review_full_prompt',review)
    monkeypatch.setattr(muse_worker,'run_jobs',worker)
    await pipeline_runner._run_pipeline_step(repo)
    assert generation.await_count==1 and review.await_count==1
    assert review.await_args.args[0]['phan_doan']==draft()['phan_doan']
