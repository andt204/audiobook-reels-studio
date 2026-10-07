import json
import math
from typing import Dict, Any

PROMPT_FORMAT = "[Global Style & Audio-Visual Flow]"
BOOK_SOURCE_RULE = "- Quy tắc dẫn chứng sách:"
BOOK_REVIEW_RULE = "- Tên sách tương đương:"
HOOK_LAYOUT_RULE = "- Bố cục 2 tầng phụ đề (BẮT BUỘC — Top Header):"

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
        background=config.get('boi_canh') or config.get('fixed_background') or 'Mặt bảng đen mờ vân xước tự nhiên, bụi phấn li ti bay nhẹ, gam tối tương phản cao (High Contrast).'
        topic=config.get('chu_de_co_dinh') or 'Bài học từ sách trên thế giới, không giới hạn chủ đề.'
        tone=config.get('giong_van') or 'ấm áp, chân thành, gần gũi'
        hook=' '.join(str(prompt_data.get('hook_tagline') or '').split()).upper()
        layout=f'''{HOOK_LAYOUT_RULE}
  1. Curiosity Hook Tagline cố định: "{hook}". Ghim cùng một câu từ giây 00 đến hết video, kể cả chuyển cảnh, khoảng lặng và fade-out; không đọc câu hook thành tiếng. Sans-serif IN HOA đậm, màu vàng phấn nhạt viền đen hoặc nền mờ nhẹ, tối đa 2 dòng. Đặt ở góc trên cùng màn hình (Top Header), cách mép trên khoảng 15–20% chiều cao khung hình trong vùng an toàn; chừa lề hai bên, không cắt chữ.
  2. Dynamic Voiceover Subtitles: Montserrat đậm trắng viền đen, hiện theo cụm từ đồng bộ lời đọc ở Center-Lower phía dưới hook. Hai vùng không chồng lên nhau hoặc che mặt nhân vật; nhãn sách–tác giả ở góc bảng riêng, không chồng lên Top Header.
- Câu hook là lớp chữ biên tập riêng, không phải tên lưu trữ video hay Video ID. Dựng chữ bằng lớp text chính xác tiếng Việt; không nhờ nét vẽ AI tạo chữ. Không thêm tiền tố "CHỦ ĐỀ:".''' if hook else ''
        parts=[f"""{PROMPT_FORMAT}
- Thể loại: Minimalist Chalkboard Line-Art Animation, khung hình dọc 9:16.
- Chủ đề xuyên suốt: {topic}
- Bối cảnh xuyên suốt: {background}
- Phong cách vẽ & Phụ đề: Phác thảo phấn trắng nét vẽ tay (white chalk line-art), nhân vật tối giản ẩn mặt (faceless), phủ hạt phim nhẹ (film grain). Phụ đề Montserrat in đậm chữ trắng viền đen xuất hiện mượt theo cụm từ, đúng chính tả tiếng Việt và đồng bộ lời đọc.
{layout}
- Quy tắc dựng & Lồng tiếng: Luồng thoại chảy liền mạch (Continuous Stream of Consciousness), không ngắt cơ học theo từng cảnh. Câu thoại vắt ngang các điểm chuyển cảnh; một giọng đọc nhất quán, {tone}, như đang tâm sự với một người thật. Thở nhẹ, nhấn từ khóa và đổi tốc độ theo cảm xúc; không giọng đều đều, không cường điệu, không tăng tốc để nhồi lời.
{BOOK_SOURCE_RULE} Nguồn đã duyệt: {source or 'Chưa có nguồn sách; không tự đặt tên sách hay tác giả'}. Mở bằng nỗi đau, không đọc tên sách ngay câu đầu. Nhắc tên sách và tác giả một lần ở cuối cảnh 1 hoặc đầu cảnh 2, như một chỗ dựa cho câu chuyện. Đồng thời hiện hình cuốn sách phác thảo và tên sách – tác giả bằng nét phấn ở góc bảng, chính xác theo nguồn, không che phụ đề. Diễn giải ý tưởng, không trình bày như trích dẫn nguyên văn hay khẳng định đã nghiên cứu nếu chưa có dẫn chứng. Giữ câu dẫn ngắn, không quảng cáo hay đọc báo cáo.
{BOOK_REVIEW_RULE} Giữ cách dẫn nguồn trong lời thoại đã cho; cho phép tên dịch hoặc tên gọi tương đương cùng một cuốn sách. Không tự thay sách hay tác giả, không bắt buộc đọc tên theo đúng từng ký tự của nhãn nguồn.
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
- Phụ đề hook cố định: "{hook}" (giữ nguyên vị trí và nội dung đến hết cảnh; không đọc thành tiếng).
- Hình ảnh: {scene['animation']}
- Kịch bản lồng tiếng & Phụ đề ({scene.get('voice_label') or labels[i]}):
  "{scene['loi_thoai']}"
- Ngữ điệu: {scene.get('voice_direction') or directions[i]}{pause}""")
        return '\n---\n\n'.join(parts)

    @staticmethod
    def build_muse_prompt_json(prompt_data: Dict[str, Any]) -> str:
        return json.dumps(prompt_data,ensure_ascii=False,indent=2)


    @staticmethod
    def identity_note(video_id, video_name):
        labels=json.dumps({'video_id':video_id,'video_name':video_name},ensure_ascii=False)
        return f"""[Nhãn lưu trữ riêng — không phải nội dung video]
{labels}
Ghi nhớ hai nhãn này gắn với đúng video đầu ra trong chat này; không đổi tên, không gắn với video cũ.
Tuyệt đối không đưa Video ID hoặc tên video vào hình ảnh, phụ đề, lời đọc, tiêu đề mở đầu hoặc màn hình kết thúc. Không đọc thành tiếng nhãn lưu trữ.
Quy định này không áp dụng cho tên sách và tác giả: vẫn dẫn nguồn tự nhiên theo kịch bản.
Quy định này không cấm câu hook_tagline biên tập đã chỉ định: vẫn hiển thị hook xuyên suốt video, nhưng không dùng ID hoặc tên lưu trữ làm hook.
Sau khi dựng xong, trả thêm nhãn video_id và video_name bằng văn bản riêng bên ngoài video để xác nhận đã lưu. Nếu có mã nội bộ khác, ghi kèm mã đó. Chưa đăng cho đến khi nhận yêu cầu đăng sau khi duyệt."""

    @staticmethod
    def publish_prompt(payload):
        return """[Yêu cầu đăng Reels cho video đã duyệt]
Dữ liệu dưới đây là nhãn video đã tạo trong CHÍNH chat này, trang đích và nội dung đã duyệt:
"""+json.dumps(payload,ensure_ascii=False,indent=2)+"""
Chỉ đăng đúng video_id và video_name đã ghi nhớ, phiên bản hiện có trong chat này. Giữ nguyên video, không tạo lại, không sửa cảnh/âm thanh/phụ đề, không chọn video khác hoặc trang khác. Không đưa ID hay tên nhãn lưu trữ vào video hoặc caption; dùng nguyên caption và hashtags đã duyệt. Tên sách/tác giả trong kịch bản vẫn giữ nguyên.
Nhãn AI theo ai_label: true thì bật, false thì tắt.
Nếu không tìm thấy đúng nhãn, có nhiều bản hoặc không truy cập đúng trang, DỪNG và báo lỗi, không tự đoán. Nếu có nhiều trang cùng tên thì hỏi lại, không tự chọn. Không đăng lại nếu yêu cầu publish_request_id này đã thực hiện.
Sau khi thao tác xong, trả kết quả JSON bằng văn bản: publish_request_id, video_id, video_name, page, status (published/failed/unknown), post_id, post_url. Chỉ status=published khi đã đăng thật; không bịa URL hoặc báo thành công khi chỉ đang xử lý."""
