from backend.app.services.prompt_builder import PromptBuilder,HOOK_LAYOUT_RULE


def test_same_hook_in_all_scenes_and_separate_from_private_labels():
    hook='Vì sao càng tốt bụng, bạn càng kiệt sức?'
    data={'hook_tagline':hook,'phan_doan':[{'animation':'Chalk drawing','loi_thoai':'Lời thoại ngắn.'} for _ in range(4)]}
    prompt=PromptBuilder.build_muse_prompt(data,{})
    assert HOOK_LAYOUT_RULE in prompt
    assert prompt.count(hook.upper())==5
    assert 'Center-Lower' in prompt and '15–20%' in prompt
    assert 'Top Header' in prompt and 'cách mép trên' in prompt
    assert 'mép dưới' not in prompt
    assert 'không đọc câu hook thành tiếng' in prompt
    assert 'khoảng lặng và fade-out' in prompt
    assert all(scene['loi_thoai']=='Lời thoại ngắn.' for scene in data['phan_doan'])
    note=PromptBuilder.identity_note('ARS-P1-J1-R1','Private title')
    assert 'không dùng ID hoặc tên lưu trữ làm hook' in note
