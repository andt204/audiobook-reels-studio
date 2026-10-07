import json
from unittest.mock import AsyncMock
import pytest
from backend.app.services.gemini_client import GeminiClient

async def rejected(repo,pid,topic,reason):
    idea=await repo.create_idea({'profile_id':pid,'chu_de':topic,'thong_diep':'Old message','dien_bien':['A','B','C','D'],'cau_chot':'Old closing','sach_tham_khao':'Book - Author'})
    await repo.atomic_reject_idea(idea['id'],reason,max_streak=100)
    return idea

@pytest.mark.asyncio
async def test_feedback_is_scoped_recent_bounded_and_persistent(repo,test_db_path):
    from backend.app.db import get_db_repo
    first=await repo.create_profile({'name':'first','prompt_mau':'{topic}'})
    second=await repo.create_profile({'name':'second','prompt_mau':'{topic}'})
    for n in range(7): await rejected(repo,first['id'],f'topic-{n}',f'feedback-{n}')
    await rejected(repo,second['id'],'other-profile','Never leak this feedback')
    await rejected(repo,first['id'],'blank','   ')
    last=await rejected(repo,first['id'],'long','x'*5000)
    feedback=await repo.list_recent_rejection_feedback(first['id'])
    assert len(feedback)==5 and feedback[0]['id']==last['id']
    assert len(feedback[0]['ly_do_tu_choi'])==1000
    assert [p['chu_de'] for p in feedback[1:]]==['topic-6','topic-5','topic-4','topic-3']
    assert feedback[1]['dien_bien']==['A','B','C','D']
    async with get_db_repo(test_db_path) as restarted:
        assert await restarted.list_recent_rejection_feedback(first['id'])==feedback

@pytest.mark.asyncio
async def test_generate_api_passes_comment_and_original_context(repo,async_client,monkeypatch):
    from backend.app.api.ideas import gemini_client
    profile=await repo.create_profile({'name':'feedback','prompt_mau':'{topic}'})
    original=await rejected(repo,profile['id'],'Original topic','Câu chốt quá sáo rỗng; hãy cụ thể hơn.')
    generate=AsyncMock(return_value={'chu_de':'New topic','thong_diep':'Concrete message','dien_bien':['A','B','C','D'],'cau_chot':'New closing','sach_tham_khao':'Book - Author'})
    monkeypatch.setattr(gemini_client,'generate_idea_summary',generate)
    response=await async_client.post('/api/ideas/generate',json={'profile_id':profile['id']})
    assert response.status_code==202
    feedback=generate.await_args.kwargs['rejection_feedback']
    assert feedback[0]['id']==original['id']
    assert feedback[0]['chu_de']=='Original topic'
    assert feedback[0]['ly_do_tu_choi']=='Câu chốt quá sáo rỗng; hãy cụ thể hơn.'
    assert generate.await_args.kwargs['used_topics']

@pytest.mark.asyncio
async def test_gemini_prompt_contains_editor_feedback_without_changing_schema(monkeypatch):
    client=GeminiClient();client.api_key='test-key'
    generate=AsyncMock(return_value={'chu_de':'test'})
    monkeypatch.setattr(client,'_generate_json',generate)
    feedback=[{'chu_de':'Old topic','ly_do_tu_choi':'Bớt sáo rỗng','dien_bien':['A','B','C','D']}]
    await client.generate_idea_summary({'name':'test'},rejection_feedback=feedback)
    prompt=generate.await_args.args[0]
    assert 'Bớt sáo rỗng' in prompt and 'Old topic' in prompt
    assert 'ưu tiên góp ý mới nhất' in prompt
    assert 'Không đưa nhận xét của người duyệt' in prompt
    assert 'Trả về DUY NHẤT' in prompt and 'ĐÚNG 5' in prompt
    generate.reset_mock()
    await client.generate_idea_summary({'name':'fresh'},rejection_feedback=[])
    assert 'Góp ý biên tập từ những ý tưởng' not in generate.await_args.args[0]
