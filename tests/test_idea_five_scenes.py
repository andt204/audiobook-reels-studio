from unittest.mock import AsyncMock
import pytest
from backend.app.services.gemini_client import GeminiClient

def idea(count):
    return {'chu_de':'Vì sao ta im lặng', 'thong_diep':'Hiểu và chia sẻ',
            'dien_bien':[f'Cảnh {i}' for i in range(count)],
            'cau_chot':'Lắng nghe nhau là bước đầu để tìm lại bình yên',
            'sach_tham_khao':'Book - Author'}

def test_generated_summary_requires_five_scenes():
    client=GeminiClient('test')
    assert len(client._validate_and_clean_summary(idea(5),[])['dien_bien'])==5
    with pytest.raises(ValueError,match='5 phân cảnh'):
        client._validate_and_clean_summary(idea(4),[])

@pytest.mark.asyncio
async def test_summary_and_video_prompts_include_all_five_scenes(monkeypatch):
    client=GeminiClient('test');generate=AsyncMock(return_value={})
    monkeypatch.setattr(client,'_generate_json',generate)
    await client.generate_idea_summary({'name':'Channel'})
    prompt=generate.await_args.args[0]
    assert 'ĐÚNG 5' in prompt and 'Cảnh 5 (30.5-38s)' in prompt
    summary=idea(5);summary['dien_bien'][4]='FIFTH_SCENE_CONTEXT'
    await client.generate_full_prompt(summary,{})
    assert 'FIFTH_SCENE_CONTEXT' in generate.await_args.args[0]
