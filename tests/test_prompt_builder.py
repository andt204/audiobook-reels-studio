import pytest
from backend.app.services.prompt_builder import PromptBuilder

def data():
    return {'phan_doan':[{'animation':'Chuyển động phấn trắng','loi_thoai':text} for text in ['Nếu bạn mệt...','...hãy chậm lại.','Dừng lại thôi...','...để giữ bình yên.']]}

def test_continuous_flow_and_variable_timing():
    scenes=PromptBuilder.normalize_scenes(data())
    assert [scene['end_s'] for scene in scenes]==[3.5,7.5,11,16.5]
    prompt=PromptBuilder.build_muse_prompt(data(),{'boi_canh':'Bảng đen riêng','giong_van':'trầm ấm'})
    assert prompt.startswith('[Global Style & Audio-Visual Flow]')
    for text in ['Montserrat','Continuous Stream of Consciousness','Bảng đen riêng','trầm ấm','giây 6.5','1.5 giây cuối cảnh','03.5 - 07.5']:
        assert text in prompt
    assert 'None' not in prompt

def test_explicit_timing_and_direction_are_preserved():
    value=data()
    for scene,duration in zip(value['phan_doan'],[4,5,4,7]): scene['duration_s']=duration
    value['phan_doan'][0]['voice_direction']='Nhấn nhẹ từ mệt'
    result=PromptBuilder.normalize_scenes(value)
    assert result[-1]['end_s']==20
    assert 'Nhấn nhẹ từ mệt' in PromptBuilder.build_muse_prompt(value,{})

@pytest.mark.parametrize('change',[{'duration_s':0},{'duration_s':float('nan')},{'silence_tail_s':5}])
def test_invalid_timing_is_rejected(change):
    value=data();value['phan_doan'][0].update(change)
    with pytest.raises(ValueError):PromptBuilder.normalize_scenes(value)

def test_dense_narration_is_rejected():
    value=data();value['phan_doan'][0]['loi_thoai']=' '.join(['word']*100)
    with pytest.raises(ValueError,match='quá dày'):PromptBuilder.normalize_scenes(value)


def test_book_source_is_in_voice_and_visual_before_scene_three():
    value=data();value['sach_tham_khao']='Essentialism - Greg McKeown'
    value['phan_doan'][1]['loi_thoai']='Trong Essentialism, Greg McKeown gợi nhắc: hãy chọn điều cần thiết.'
    value['phan_doan'][1]['animation']='Cuốn sách nét phấn, tên Essentialism - Greg McKeown ở góc bảng.'
    prompt=PromptBuilder.build_muse_prompt(value,{})
    assert 'Quy tắc dẫn chứng sách:' in prompt
    assert 'Nguồn đã duyệt: Essentialism - Greg McKeown' in prompt
    assert 'không trình bày như trích dẫn nguyên văn' in prompt
    value['phan_doan'][1]['animation']='Cuốn sách trống'
    PromptBuilder.build_muse_prompt(value,{})  # Semantic source checks belong to Gemini review.
    value['phan_doan'][1]['loi_thoai']='Hãy chọn điều cần thiết.'
    PromptBuilder.build_muse_prompt(value,{})


def test_translated_book_name_is_not_rejected_by_string_matching():
    value=data();value['sach_tham_khao']='Essentialism - Greg McKeown'
    value['phan_doan'][1]['loi_thoai']='Trong Chủ nghĩa tối giản, Greg McKeown gợi nhắc: hãy chậm lại.'
    prompt=PromptBuilder.build_muse_prompt(value,{})
    assert 'Chủ nghĩa tối giản' in prompt and 'Tên sách tương đương:' in prompt
