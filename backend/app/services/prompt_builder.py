import json
import math
from typing import Dict, Any

PROMPT_FORMAT = "[Global Style & Audio-Visual Flow]"
BOOK_SOURCE_RULE = "- Quy tắc dẫn chứng sách:"

class PromptBuilder:
    """Compose continuous narration with flexible visual timing."""
    @staticmethod
    def normalize_scenes(data):
        scenes=data.get('phan_doan',[])
        if not isinstance(scenes,list) or len(scenes)!=4:
            raise ValueError('Cần đúng 4 phân đoạn.')
        defaults=[3.5,4,3.5,5.5]
        titles=['Mở đầu dồn nén','Cạn kiệt & Hạ nhịp','Cú bẻ ngoặt dứt khoát','Không gian mở & Lắng đọng']
        normalized=[]; cursor=0
        for i,scene in enumerate(scenes):
            scene=dict(scene)
            duration=float(scene.get('duration_s',defaults[i]))
            silence=float(scene.get('silence_tail_s',1 if i==1 else 1.5 if i==3 else 0))
            if not math.isfinite(duration) or duration<=0 or not math.isfinite(silence) or not 0<=silence<duration:
                raise ValueError('Thời lượng hoặc khoảng lặng phân đoạn không hợp lệ.')
            if not str(scene.get('animation','')).strip() or not str(scene.get('loi_thoai','')).strip():
                raise ValueError('Phân đoạn thiếu hình ảnh hoặc lời thoại.')
            end=round(cursor+duration,3)
            scene.update(segment_index=i+1,duration_s=duration,start_s=cursor,end_s=end,
                time_range=f'{cursor:04.1f} - {end:04.1f} giây',silence_tail_s=silence,
                title=scene.get('title') or titles[i],word_count=len(scene['loi_thoai'].split()))
            normalized.append(scene);cursor=end
        if not 16<=cursor<=26:
            raise ValueError('Tổng thời lượng kịch bản phải từ 16 đến 26 giây.')
        spoken=cursor-sum(scene['silence_tail_s'] for scene in normalized)
        if sum(scene['word_count'] for scene in normalized)>4.5*spoken:
            raise ValueError('Lời thoại quá dày; cần rút gọn hoặc tăng thời lượng để đọc tự nhiên.')
        return normalized

    @staticmethod
    def build_muse_prompt(prompt_data: Dict[str, Any], config: Dict[str, Any]) -> str:
        scenes=PromptBuilder.normalize_scenes(prompt_data)
        source=str(prompt_data.get('sach_tham_khao') or '').strip()
        if source:
            title, separator, author=source.rpartition(' - ')
            names=[title.strip(),author.strip()] if separator else [source]
            opening=' '.join(scene['loi_thoai'] for scene in scenes[:2]).casefold()
            if any(name.casefold() not in opening for name in names):
                raise ValueError('Tên sách và tác giả phải có trong lời thoại cảnh 1 hoặc 2.')
            visual=' '.join(scene['animation'] for scene in scenes[:2]).casefold()
            if any(name.casefold() not in visual for name in names):
                raise ValueError('Tên sách và tác giả phải có trong hình ảnh cảnh 1 hoặc 2.')
        background=config.get('boi_canh') or config.get('fixed_background') or 'Mặt bảng đen mờ vân xước tự nhiên, bụi phấn li ti bay nhẹ, gam tối tương phản cao (High Contrast).'
        topic=config.get('chu_de_co_dinh') or config.get('fixed_topic','')
        tone=config.get('giong_van') or 'ấm áp, chân thành, gần gũi'
        parts=[f"""{PROMPT_FORMAT}
- Thể loại: Minimalist Chalkboard Line-Art Animation, khung hình dọc 9:16.
- Chủ đề xuyên suốt: {topic}
- Bối cảnh xuyên suốt: {background}
- Phong cách vẽ & Phụ đề: Phác thảo phấn trắng nét vẽ tay (white chalk line-art), nhân vật tối giản ẩn mặt (faceless), phủ hạt phim nhẹ (film grain). Phụ đề Montserrat in đậm chữ trắng viền đen xuất hiện mượt theo cụm từ, đúng chính tả tiếng Việt và đồng bộ lời đọc.
- Quy tắc dựng & Lồng tiếng: Luồng thoại chảy liền mạch (Continuous Stream of Consciousness), không ngắt cơ học theo từng cảnh. Câu thoại vắt ngang các điểm chuyển cảnh; một giọng đọc nhất quán, {tone}, như đang tâm sự với một người thật. Thở nhẹ, nhấn từ khóa và đổi tốc độ theo cảm xúc; không giọng đều đều, không cường điệu, không tăng tốc để nhồi lời.
{BOOK_SOURCE_RULE} Nguồn đã duyệt: {source or 'Chưa có nguồn sách; không tự đặt tên sách hay tác giả'}. Mở bằng nỗi đau, không đọc tên sách ngay câu đầu. Nhắc tên sách và tác giả một lần ở cuối cảnh 1 hoặc đầu cảnh 2, như một chỗ dựa cho câu chuyện. Đồng thời hiện hình cuốn sách phác thảo và tên sách – tác giả bằng nét phấn ở góc bảng, chính xác theo nguồn, không che phụ đề. Diễn giải ý tưởng, không trình bày như trích dẫn nguyên văn hay khẳng định đã nghiên cứu nếu chưa có dẫn chứng. Giữ câu dẫn ngắn, không quảng cáo hay đọc báo cáo.
- Ngắt nhịp: Dấu ba chấm là khoảng ngừng tự nhiên hoặc nối ý, không đọc tên dấu câu. Chỉ đọc phần lời thoại trong ngoặc kép; không đọc tiêu đề hay chỉ dẫn dựng. Khoảng lặng dành cho hình ảnh tự kể chuyện, không chèn lời mới.
- Nhạc nền: Piano nhẹ, thấp hơn lời thoại, chuyển nhịp mượt; tại khoảng im lặng hoàn toàn thì tắt cả lời và nhạc. Giữ giọng và không khí nhất quán xuyên suốt.
- Tổng thời lượng dự kiến: {scenes[-1]['end_s']:g} giây. Ưu tiên lời đọc tự nhiên và đúng khoảng lặng.
"""]
        labels=['Vế đầu câu mở - Treo lửng','Nối tiếp câu mở - Hạ nhịp','Câu ngắn dứt khoát - Kết thúc sớm','Nối ý từ cảnh 3 - Ngắt nhịp chữa lành']
        directions=['Mở lời gần gũi, dồn nén nhẹ; không kết câu máy móc ở điểm chuyển cảnh.','Hạ giọng, nhấn vào ý cạn kiệt; hoàn thành câu trước khoảng lặng.','Dứt khoát nhưng không quát; để chuyển động hình ảnh tiếp tục sau câu ngắn.','Chậm và dịu dần; kết câu như một lời nhắn chân thành, không lên giọng quảng cáo.']
        for i,scene in enumerate(scenes):
            silence=scene['silence_tail_s']
            pause=''
            if silence:
                stop=scene['end_s']-silence
                pause=f"\n  (Thoại kết thúc trước giây {stop:g}; dành {silence:g} giây cuối cảnh " + ('im lặng hoàn toàn.' if i==1 else 'để hình ảnh tiếp tục, không thêm lời; cảnh cuối tối dần.') + ')'
            parts.append(f"""Phân đoạn {i+1} ({scene['time_range']}): {scene['title']}
- Thời lượng: {scene['duration_s']:g} giây.
- Hình ảnh: {scene['animation']}
- Kịch bản lồng tiếng & Phụ đề ({scene.get('voice_label') or labels[i]}):
  "{scene['loi_thoai']}"
- Ngữ điệu: {scene.get('voice_direction') or directions[i]}{pause}""")
        return '\n---\n\n'.join(parts)

    @staticmethod
    def build_muse_prompt_json(prompt_data: Dict[str, Any]) -> str:
        return json.dumps(prompt_data,ensure_ascii=False,indent=2)
