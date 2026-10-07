import json
import math
import re
from pathlib import Path
from typing import Dict, Any

PROMPT_FORMAT = "[Global Style & Audio-Visual Flow]"
BOOK_SOURCE_RULE = "- Quy tắc dẫn chứng sách:"
BOOK_REVIEW_RULE = "- Tên sách tương đương:"
SUBTITLE_TIMING_RULE = '[QUY TẮC PHỤ ĐỀ NGHIÊM NGẶT]'
TEMPLATE_PATH = Path(__file__).resolve().parent.parent / 'templates' / 'muse_video_prompt.txt'

HOOK_LAYOUT_RULE = "- Bố cục 2 tầng phụ đề (BẮT BUỘC — Top Header):"

class PromptBuilder:
    """Compose continuous narration with flexible visual timing."""
    @staticmethod
    def normalize_scenes(data):
        scenes=data.get('phan_doan',[])
        if not isinstance(scenes,list) or len(scenes) not in (4,5):
            raise ValueError('Cần 4 phân đoạn cũ hoặc 5 phân đoạn 38 giây.')
        long_form=len(scenes)==5
        defaults=[6.5,8,8.5,7.5,7.5] if long_form else [3.5,4,3.5,5.5]
        titles=['Mở đầu dồn nén','Cạn kiệt & Hạ nhịp','Cú bẻ ngoặt dứt khoát','Không gian mở & Lắng đọng']
        if long_form: titles=['Khởi đầu trăn trở','Dẫn chứng từ trang sách','Sự thật & Điểm nghẽn tâm lý','Bước ngoặt hành động','Đúc kết & Không gian chữa lành']
        normalized=[]; cursor=0
        for i,scene in enumerate(scenes):
            scene=dict(scene)
            duration=float(scene.get('duration_s',defaults[i]))
            silence=float(scene.get('silence_tail_s',([0,0,0,0,2.5][i] if long_form else 0.6 if i==1 else 1.5 if i==3 else 0)))
            if long_form:
                silence=2.5 if i==4 else 0
                scene.pop('voice_direction',None)
                scene.pop('voice_label',None)
            if long_form and abs(duration-defaults[i])>.001:
                raise ValueError('5 phân đoạn phải giữ đúng mốc thời gian và khoảng lặng của mẫu 38 giây.')
            if not math.isfinite(duration) or duration<=0 or not math.isfinite(silence) or not 0<=silence<duration:
                raise ValueError('Thời lượng hoặc khoảng lặng phân đoạn không hợp lệ.')
            if not str(scene.get('animation','')).strip() or not str(scene.get('loi_thoai','')).strip():
                raise ValueError('Phân đoạn thiếu hình ảnh hoặc lời thoại.')
            end=round(cursor+duration,3)
            scene.update(segment_index=i+1,duration_s=duration,start_s=cursor,end_s=end,
                time_range=f'{cursor:04.1f} - {end:04.1f} giây',silence_tail_s=silence,
                title=scene.get('title') or titles[i],word_count=len(scene['loi_thoai'].split()))
            normalized.append(scene);cursor=end
        if not (abs(cursor-38)<.001 if long_form else 16<=cursor<=26):
            raise ValueError('Tổng thời lượng phải 38 giây cho 5 cảnh hoặc 16–26 giây cho mẫu cũ.')
        spoken=cursor-sum(scene['silence_tail_s'] for scene in normalized)
        if sum(scene['word_count'] for scene in normalized)>4.5*spoken:
            raise ValueError('Lời thoại quá dày; cần rút gọn hoặc tăng thời lượng để đọc tự nhiên.')
        return normalized

    @staticmethod
    def build_muse_prompt(prompt_data: Dict[str, Any], config: Dict[str, Any]) -> str:
        scenes=PromptBuilder.normalize_scenes(prompt_data)
        if len(scenes)==5:
            return PromptBuilder.build_long_prompt(prompt_data,config,scenes)
        template=TEMPLATE_PATH.read_text(encoding='utf-8').split('[Nhãn lưu trữ riêng — không phải nội dung video]')[0]
        # Keep the supplied template verbatim; substitute only its placeholders.
        template=template.rsplit('\n---',1)[0]
        values={
            '[Chủ đề cố định của hồ sơ]': config.get('chu_de_co_dinh') or config.get('fixed_topic',''),
            '[Bối cảnh trong hồ sơ]': config.get('boi_canh') or config.get('fixed_background',''),
            '[Giọng văn của hồ sơ]': config.get('giong_van') or 'ấm áp, chân thành, gần gũi',
            '[HOOK CỦA VIDEO]': ' '.join(str(prompt_data.get('hook_tagline') or '').split()).upper(),
            '[Tên sách – Tác giả]': str(prompt_data.get('sach_tham_khao') or ''),
            '[Tổng thời lượng 4 cảnh]': f"{scenes[-1]['end_s']:g}",
        }
        chunks=re.split(r'(?=Phân đoạn [1-4] \()',template)
        rendered=[chunks[0]]
        for scene,chunk in zip(scenes,chunks[1:]):
            chunk=chunk.replace('[Mốc thời gian]',scene['time_range'])
            chunk=re.sub(r'\[Tên cảnh[^\]]*\]',lambda _:scene['title'],chunk)
            chunk=re.sub(r'\[Số giây[^\]]*\]',lambda _:f"{scene['duration_s']:g} giây",chunk)
            chunk=re.sub(r'\[Mô tả chuyển động do Gemini viết[^\]]*\]',lambda _:scene['animation'],chunk)
            chunk=re.sub(r'\[(?:\.\.\.)?Lời thoại cảnh[^\]]*\]',lambda _:scene['loi_thoai'],chunk)
            rendered.append(chunk)
        output=''.join(rendered)
        # One pass prevents injected placeholders in generated text being substituted.
        return re.sub('|'.join(re.escape(key) for key in values),lambda m:str(values[m.group()]),output)

    @staticmethod
    def build_long_prompt(data,config,scenes):
        template=Path(__file__).with_name('muse_prompt_38s.txt').read_text(encoding='utf-8')
        values={
            '[Chủ đề cố định của hồ sơ]': config.get('chu_de_co_dinh') or config.get('fixed_topic',''),
            '[Bối cảnh trong hồ sơ]': config.get('boi_canh') or config.get('fixed_background',''),
            '[HOOK CỦA VIDEO]': ' '.join(str(data.get('hook_tagline','')).split()).upper(),
            '[Tên sách – Tác giả]': str(data.get('sach_tham_khao','')),
        }
        # Replace template slots in one pass: generated content is never interpreted as a template.
        parts=template.split('---')
        parts[0]=re.sub(r'\[[^\]\n]+\]',lambda match:values.get(match.group(),match.group()),parts[0])
        for i,scene in enumerate(scenes):
            slots=re.findall(r'\[[^\]\n]+\]',parts[i+1])
            mapping={slots[0]:values['[HOOK CỦA VIDEO]'],slots[1]:scene['animation'],slots[2]:scene['loi_thoai']}
            parts[i+1]=re.sub(r'\[[^\]\n]+\]',lambda match:mapping.get(match.group(),match.group()),parts[i+1])
        return '---'.join(parts).rstrip()

    @staticmethod
    def build_muse_prompt_json(prompt_data: Dict[str, Any]) -> str:
        return json.dumps(prompt_data,ensure_ascii=False,indent=2)


    @staticmethod
    def identity_note(video_id, video_name):
        template=TEMPLATE_PATH.read_text(encoding='utf-8')
        note='[Nhãn lưu trữ riêng — không phải nội dung video]'+template.split('[Nhãn lưu trữ riêng — không phải nội dung video]',1)[1]
        note=note.replace('"[ID video]"',json.dumps(video_id,ensure_ascii=False))
        return note.replace('"[Tên video]"',json.dumps(video_name,ensure_ascii=False)).rstrip('\n')

    @staticmethod
    def regeneration_note(video_id, review_note):
        return f"""[YÊU CẦU TẠO LẠI — ĐÃ XÁC NHẬN]
Video trước đã bị người duyệt từ chối.
Góp ý cần khắc phục: {review_note.strip() if review_note else 'Người duyệt yêu cầu dựng mới hoàn toàn, không tái sử dụng bản cũ.'}

Tôi xác nhận chọn “Dựng mới hoàn toàn bản {video_id}” và chấp nhận chi phí tạo lại.
Hãy bắt đầu dựng mới ngay theo kịch bản bên trên.
Không hỏi lại lựa chọn giữa dùng bản cũ và dựng mới.
Không trả video cũ, đổi tên hoặc gắn ID mới vào file đã dựng.
Phải tạo một file video đầu ra mới và áp dụng góp ý đã nêu,
kể cả khi một phần kịch bản giống phiên bản trước.
Chỉ gửi video mới để duyệt sau khi dựng xong. Chưa đăng."""

    @staticmethod
    def publish_prompt(payload):
        return """[Yêu cầu đăng Reels cho video đã duyệt]
Dữ liệu dưới đây là nhãn video đã tạo trong CHÍNH chat này, trang đích và nội dung đã duyệt:
"""+json.dumps(payload,ensure_ascii=False,indent=2)+"""
Chỉ đăng đúng video_id và video_name đã ghi nhớ, phiên bản hiện có trong chat này. Giữ nguyên video, không tạo lại, không sửa cảnh/âm thanh/phụ đề, không chọn video khác hoặc trang khác. Không đưa ID hay tên nhãn lưu trữ vào video hoặc caption; dùng nguyên caption và hashtags đã duyệt. Tên sách/tác giả trong kịch bản vẫn giữ nguyên.
Nhãn AI theo ai_label: true thì bật, false thì tắt.
Nếu không tìm thấy đúng nhãn, có nhiều bản hoặc không truy cập đúng trang, DỪNG và báo lỗi, không tự đoán. Nếu có nhiều trang cùng tên thì hỏi lại, không tự chọn. Không đăng lại nếu yêu cầu publish_request_id này đã thực hiện.
Sau khi thao tác xong, trả kết quả JSON bằng văn bản: publish_request_id, video_id, video_name, page, status (published/failed/unknown), post_id, post_url. Chỉ status=published khi đã đăng thật; không bịa URL hoặc báo thành công khi chỉ đang xử lý."""
