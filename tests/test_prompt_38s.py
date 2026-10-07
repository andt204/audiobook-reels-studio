import pytest
from backend.app.services.prompt_builder import PromptBuilder
from backend.app.services.muse_result import validate
from backend.app.services.muse_types import MuseConfig

def script():
    return {'hook_tagline':'Vì sao ta im lặng?', 'sach_tham_khao':'Book - Author',
            'phan_doan':[{'animation':f'Hình ảnh {i}', 'loi_thoai':f'Lời thoại {i}'} for i in range(5)]}

def test_exact_template_and_five_scene_timing():
    data=script()
    scenes=PromptBuilder.normalize_scenes(data)
    assert [s['end_s'] for s in scenes]==[6.5,14.5,23,30.5,38]
    assert [s['silence_tail_s'] for s in scenes]==[0,0,0,0,2.5]
    prompt=PromptBuilder.build_muse_prompt(data,{'chu_de_co_dinh':'Đời sống','boi_canh':'Bảng đen'})
    assert 'Tổng thời lượng dự kiến: 38.0 giây.' in prompt
    assert 'Mọi khoảng ngưng chỉ dừng lời thoại' in prompt
    assert '- Ngữ điệu:' not in prompt
    assert 'Một câu có thể tiếp tục xuyên qua điểm chuyển cảnh' in prompt
    assert 'câu đang đọc được phép tiếp tục qua chuyển cảnh' in prompt
    assert '0.8s im lặng' not in prompt
    assert '[PHỤ ĐỀ KARAOKE THEO TỪ]' in prompt
    assert 'giọng đọc đến từ nào, từ đó chuyển màu vàng' in prompt
    assert 'không chia đều thời gian' in prompt
    assert 'Phân đoạn 5 (30.5 - 38.0 giây)' in prompt
    assert 'Thoại dứt điểm ở giây 35.5' in prompt
    assert 'Nguồn đã duyệt: Book - Author' in prompt
    assert '[HOOK CỦA VIDEO]' not in prompt and 'Hình ảnh 4' in prompt
    data['phan_doan'][0]['duration_s']=5
    with pytest.raises(ValueError): PromptBuilder.normalize_scenes(data)

def test_download_validation_accepts_38_second_video():
    assert not validate({'width':720,'height':1280,'duration':38,'has_audio':True,'size':300000},MuseConfig())

def test_cached_scene_pause_and_direction_do_not_split_narration():
    data=script()
    data['phan_doan'][2].update(silence_tail_s=.8,voice_direction='Nghỉ ở cuối cảnh',voice_label='Đổi giọng')
    scenes=PromptBuilder.normalize_scenes(data)
    assert scenes[2]['silence_tail_s']==0
    assert 'voice_direction' not in scenes[2] and 'voice_label' not in scenes[2]
    assert scenes[4]['silence_tail_s']==2.5
