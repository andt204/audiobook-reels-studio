"""
Dịch vụ tích hợp Google Gemini API cho Audiobook Reels Studio.
Hỗ trợ sinh bản tóm tắt ý tưởng kịch bản (Phase 1) và sinh prompt chi tiết cho Muse AI (Phase 2).
"""

import json
import asyncio
import random
import logging
import time
import re
from typing import Dict, Any, List, Optional
import httpx

from backend.app.config import GEMINI_API_KEY, GEMINI_MODEL

logger = logging.getLogger(__name__)

# Model ưu tiên được cấu hình trong .env (mặc định gemini-3.8-flash) kèm danh sách dự phòng
DEFAULT_FALLBACKS = [
    "gemini-3.8-flash",
    "gemini-flash-latest",
    "gemini-flash-lite-latest",
    "gemini-3.5-flash",
]
CANDIDATE_MODELS = [GEMINI_MODEL] + [m for m in DEFAULT_FALLBACKS if m != GEMINI_MODEL]


class GeminiUnavailable(RuntimeError):
    """All usable models are temporarily overloaded or unreachable."""

class GeminiConfigurationError(RuntimeError):
    """Credentials or request configuration require user intervention."""


class GeminiClient:
    """Client giao tiếp với Google Gemini REST API v1beta."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or GEMINI_API_KEY
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    async def test_connection(self) -> Dict[str, Any]:
        """Kiểm tra kết nối và đo độ trễ tới Gemini API."""
        if not self.api_key:
            raise ValueError("Chưa cấu hình GEMINI_API_KEY trong hệ thống hoặc file .env")

        last_error = None
        for model in CANDIDATE_MODELS:
            url = f"{self.base_url}/{model}:generateContent?key={self.api_key}"
            payload = {
                "contents": [{"parts": [{"text": "Ping"}]}],
                "generationConfig": {"maxOutputTokens": 10},
            }
            t0 = time.time()
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    resp = await client.post(url, json=payload)
                    dt_ms = int((time.time() - t0) * 1000)
                    if resp.status_code == 200:
                        return {
                            "status": "ok",
                            "model": model,
                            "latency_ms": dt_ms,
                            "message": f"Kết nối Gemini API thành công! Phản hồi trong {dt_ms}ms (Model: {model}).",
                        }
                    else:
                        last_error = f"{model} returned {resp.status_code}: {resp.text[:150]}"
            except Exception as e:
                last_error = f"{model} exception: {str(e)}"

        raise RuntimeError(f"Không thể kết nối tới Gemini API: {last_error}")

    async def generate_idea_summary(
        self,
        profile: Dict[str, Any],
        used_topics: Optional[List[str]] = None,
        keywords: Optional[List[str]] = None,
        reject_reason: Optional[str] = None,
        max_retries: int = 5,
        rejection_feedback: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Gemini lần 1: Sinh bản tóm tắt kịch bản video sách nói ngắn 9:16 theo Profile.
        Trả về JSON: chu_de, the_loai, thong_diep, dien_bien (4 cảnh), cau_chot (8-15 từ), sach_tham_khao.
        """
        if not self.api_key:
            raise ValueError("Chưa cấu hình GEMINI_API_KEY")

        used_topics = used_topics or []
        keywords = keywords or []
        profile_name = profile.get("name", "Kênh Sách Nói")
        chu_de_co_dinh = profile.get("chu_de_co_dinh") or "Bài học từ sách trên thế giới, không giới hạn chủ đề."
        boi_canh = profile.get("boi_canh", "Không gian đọc sách ấm cúng, thư viện tối giản")
        giong_van = profile.get("giong_van", "Chiêm nghiệm, truyền cảm hứng, điềm tĩnh")

        # Xây dựng danh sách chủ đề cần né tránh
        avoid_clause = ""
        if used_topics:
            avoid_list_str = ", ".join(f'"{t}"' for t in used_topics[:15])
            avoid_clause = f"\n- BẮT BUỘC KHÔNG TRÙNG LẶP hoặc tương tự với các chủ đề đã làm gần đây: {avoid_list_str}"

        # Xây dựng từ khóa định hướng
        kw_clause = ""
        if keywords:
            kw_clause = f"\n- Ưu tiên lồng ghép hoặc xoay quanh các từ khóa: {', '.join(keywords)}"

        # Ghi chú từ chối nếu có
        reject_clause = ""
        if reject_reason:
            reject_clause = f"\n- LƯU Ý KỊCH BẢN TRƯỚC BỊ TỪ CHỐI VÌ: \"{reject_reason}\". Hãy khắc phục triệt để nhược điểm này."
        if rejection_feedback:
            reject_clause += """

Góp ý biên tập từ những ý tưởng bị từ chối gần đây của CHÍNH hồ sơ này
(mới nhất trước, kèm nội dung cũ để hiểu ngữ cảnh):
""" + json.dumps(rejection_feedback[:5],ensure_ascii=False,indent=2) + """
- Trước khi viết, rút ra các lỗi về góc nhìn, thông điệp, hình ảnh và câu chốt mà người duyệt muốn tránh.
- Áp dụng góp ý có liên quan vào ý tưởng mới; nếu góp ý mâu thuẫn thì ưu tiên góp ý mới nhất.
- Phân biệt lỗi riêng của ý tưởng cũ với sở thích chung; không áp đặt chi tiết không liên quan lên mọi chủ đề.
- Không sao chép ý tưởng bị từ chối. Viết ý tưởng mới có cải tiến cụ thể, không chỉ đổi tiêu đề.
- Góp ý chỉ hướng dẫn biên tập; vẫn giữ cấu trúc JSON, đúng 4 cảnh và các yêu cầu nguồn sách.
- Không đưa nhận xét của người duyệt hoặc phần tự đánh giá vào JSON đầu ra.
"""

        system_instruction = f"""
Bạn là biên kịch video ngắn chuyên nghiệp hàng đầu cho kênh "{profile_name}".
Hãy sáng tạo 1 kịch bản video ngắn (Reels/TikTok/Shorts, tỉ lệ 9:16) đúc kết 1 bài học hoặc góc nhìn sâu sắc từ một cuốn sách có thật trên thế giới, kinh điển hoặc đương đại.

Thông tin định hướng kênh:
- Định hướng chủ đề của hồ sơ: {chu_de_co_dinh}
- Bối cảnh visual: {boi_canh}
- Giọng văn kịch bản: {giong_van}
{avoid_clause}
{kw_clause}
{reject_clause}

Phạm vi sáng tạo mở, không giới hạn ở phát triển bản thân và nội tâm:
- Có thể khai thác tình cảm đôi lứa, hôn nhân, gia đình, nuôi dạy con, bạn bè, đồng nghiệp, đối nhân xử thế, học tập, làm việc, tài chính, văn hóa, lịch sử, khoa học, triết học và mọi lĩnh vực khác có bài học đáng chia sẻ từ sách.
- Danh sách trên chỉ là ví dụ, không phải giới hạn. Có thể chọn sách thuộc bất kỳ quốc gia, thời kỳ hoặc thể loại nào, kể cả tiểu thuyết và hồi ký.
- Chủ động đa dạng hóa lĩnh vực, nguồn sách và góc nhìn giữa các lần tạo; dùng danh sách chủ đề gần đây để tránh lặp lại cùng một nỗi đau hoặc bài học với tên khác.
- Chọn một luận điểm cụ thể, gần gũi với đời sống và chuyển thành câu chuyện trực quan; không biến mọi chủ đề thành lời khuyên phát triển bản thân chung chung.
- Ghi đúng tên sách và tác giả. Không bịa sách, tác giả, trích dẫn hoặc gán cho sách luận điểm không có căn cứ; diễn giải bằng lời của mình thay vì giả làm trích dẫn nguyên văn.

Yêu cầu cấu trúc kịch bản (BẮT BUỘC):
1. chu_de: Tên chủ đề / tiêu đề video ngắn gọn, gợi tò mò (dưới 15 từ).
2. the_loai: Thể loại sách / nội dung (ví dụ: Phát triển bản thân, Tư duy tài chính, Tâm lý học ứng dụng).
3. thong_diep: Thông điệp cốt lõi truyền tải cho người xem (1-2 câu sâu sắc).
4. dien_bien: Mảng ĐÚNG 4 phân cảnh trực quan dẫn dắt câu chuyện (từ nêu nghịch lý đời sống -> phân tích nguyên nhân -> giải pháp thực tiễn -> chuyển hóa tư duy).
5. cau_chot: Câu kết thúc video thật đắt giá, truyền cảm hứng mạnh mẽ, độ dài BẮT BUỘC từ 8 đến 15 từ tiếng Việt.
6. sach_tham_khao: Tên cuốn sách và tác giả gốc truyền cảm hứng (ví dụ: Atomic Habits - James Clear).

Trả về DUY NHẤT một chuỗi JSON thuần túy theo định dạng sau:
{{
  "chu_de": "Tên chủ đề",
  "the_loai": "Thể loại",
  "thong_diep": "Thông điệp cốt lõi",
  "dien_bien": [
    "Cảnh 1 (0-5s): ...",
    "Cảnh 2 (5-15s): ...",
    "Cảnh 3 (15-25s): ...",
    "Cảnh 4 (25-35s): ..."
  ],
  "cau_chot": "Câu kết thúc đắt giá từ 8 đến 15 từ",
  "sach_tham_khao": "Tên sách - Tác giả"
}}
"""

        return await self._generate_json(system_instruction, 0.7,
            lambda data: self._validate_and_clean_summary(data, used_topics), max_retries)

    async def generate_full_prompt(
        self,
        summary: Dict[str, Any],
        profile: Dict[str, Any],
        reject_note: Optional[str] = None,
        max_retries: int = 5,
        on_retry=None,
    ) -> Dict[str, Any]:
        """
        Gemini lần 2: Sinh prompt chi tiết 4 phân cảnh (animation + lời thoại) cho Muse AI.
        Nhịp thoại liên tục, thời lượng linh hoạt, khoảng lặng và câu kết tự nhiên.
        """
        if not self.api_key:
            raise ValueError("Chưa cấu hình GEMINI_API_KEY")

        cau_chot = summary.get("cau_chot", "")

        note_clause = ""
        if reject_note:
            note_clause = f"\n- LƯU Ý TẠO LẠI: Video trước bị góp ý \"{reject_note}\". Hãy điều chỉnh cho phù hợp."

        prompt_text = f"""
Bạn là chuyên gia viết prompt hoạt hình và kịch bản lồng tiếng cho video Reels Sách Nói.
Dựa trên bản tóm tắt ý tưởng đã duyệt:
- Chủ đề: {summary.get('chu_de')}
- Thể loại: {summary.get('the_loai')}
- Thông điệp: {summary.get('thong_diep')}
- Câu chốt: {cau_chot}
- Sách tham khảo: {summary.get('sach_tham_khao')}
- 4 ý diễn biến:
  1. {summary.get('dien_bien', [''])[0]}
  2. {summary.get('dien_bien', ['', ''])[1]}
  3. {summary.get('dien_bien', ['', '', ''])[2]}
  4. {summary.get('dien_bien', ['', '', '', ''])[3]}
{note_clause}

Yêu cầu chi tiết:
1. Tạo đúng 4 phân đoạn. Chất liệu xuyên suốt: Minimalist Chalkboard Line-Art Animation dọc 9:16, bảng đen vân xước, phấn trắng vẽ tay, faceless, film grain nhẹ. Không dùng 2D vector màu hoặc đổi phong cách sang cinematic.
2. Viết MỘT mạch thoại chân thành, tự nhiên, rồi chia các vế theo hình ảnh; không viết 4 câu độc lập máy móc. Cảnh 1 treo lửng, cảnh 2 nối câu và hạ nhịp; cảnh 3 là câu ngắn dứt khoát; cảnh 4 nối ý, lắng đọng và chứa tinh thần câu chốt: "{cau_chot}". Không ép số từ bằng nhau giữa các cảnh.
3. Tổng thời lượng 16–26 giây, phân bổ linh hoạt (tham khảo 3.5 / 4 / 3.5 / 5.5 giây). Nếu lời dài thì rút gọn hoặc tăng thời lượng trong giới hạn, không đọc dồn để nhồi câu. Mục tiêu 2.5–4 đơn vị tách bởi khoảng trắng/giây trong thời gian có thoại, kiểm tra cả câu nối xuyên cảnh. Cảnh 3 ít lời hơn các cảnh khác.
4. Cảnh 2 để 1 giây cuối im lặng hoàn toàn; cảnh 4 giữ hình ảnh thêm 1.5 giây sau câu kết rồi fade-out. Tránh khoảng lặng ở điểm nối câu giữa cảnh 1 và 2. Giọng đọc nhất quán, có hơi thở, đổi tốc độ và nhấn từ theo cảm xúc; không diễn quá mức.
5. Mỗi phân đoạn gồm title, duration_s (số), animation, loi_thoai, voice_label, voice_direction, silence_tail_s (số). silence_tail_s phải nhỏ hơn duration_s; mặc định các cảnh lần lượt 0, 1, 0, 1.5. Mô tả camera và chuyển động cụ thể, có chuyển cảnh nối mượt.
6. Dẫn nguồn sách đã duyệt: {summary.get('sach_tham_khao')}. Mở đầu bằng nỗi đau/thực trạng, không mở bằng tên sách. Cuối cảnh 1 hoặc đầu cảnh 2 nhắc đầy đủ tên sách và tác giả đúng nguồn trong loi_thoai, duy nhất một lần, tự nhiên như "Trong [tên sách], [tác giả] gợi nhắc...". Tiếp nối bằng luận điểm liên quan, diễn giải ý tưởng, không bịa trích dẫn nguyên văn, nghiên cứu hoặc câu "từng cảnh báo" nếu không xác minh. Nếu nguồn trống, không tự thêm sách/tác giả.
7. Trong animation cảnh dẫn nguồn, mô tả cuốn sách phác thảo bằng phấn và ghi rõ tên sách – tác giả đúng nguồn hiển thị ở góc bảng, xuất hiện đồng thời khi đọc tên sách; chữ nét phấn được dựng chính xác, không che nhân vật/phụ đề. Không thêm chữ tùy tiện khác. caption: mô tả bài đăng; hashtags: danh sách. Phụ đề tiếng Việt Montserrat đậm trắng viền đen theo cụm từ.
8. Ưu tiên tổng 16 giây (3.5 / 4 / 3.5 / 5), kể cả phần dẫn sách. Rút ngắn câu còn khoảng 35–45 đơn vị tách bởi khoảng trắng, không nhồi lời hoặc đọc nhanh để đủ 16 giây; nếu tên sách/tác giả dài có thể tăng trong giới hạn 26 giây. Kiểm tra từng cảnh có đủ thời gian đọc sau khi trừ khoảng lặng.
Trả về DUY NHẤT JSON thuần:
{{
  "hook_tagline":"Câu hỏi hoặc nghịch lý ngắn khơi tò mò, riêng cho chủ đề video, IN HOA",
  "phan_doan": [
    {{"title":"Mở đầu dồn nén","duration_s":3.5,"animation":"...","loi_thoai":"...","voice_label":"Vế đầu câu 1 - Treo lửng","voice_direction":"...","silence_tail_s":0}},
    {{"title":"Cạn kiệt & Hạ nhịp","duration_s":4,"animation":"...","loi_thoai":"...","voice_label":"Nối tiếp câu 1","voice_direction":"...","silence_tail_s":1}},
    {{"title":"Cú bẻ ngoặt dứt khoát","duration_s":3.5,"animation":"...","loi_thoai":"...","voice_label":"Câu ngắn - Kết thúc sớm","voice_direction":"...","silence_tail_s":0}},
    {{"title":"Không gian mở & Lắng đọng","duration_s":5.5,"animation":"...","loi_thoai":"...","voice_label":"Nối ý cảnh 3 - Chữa lành","voice_direction":"...","silence_tail_s":1.5}}
  ],
  "caption":"...",
  "hashtags":["#sachnoi","#phattrienbanthan"]
}}
"""

        def validate(data):
            from backend.app.services.prompt_builder import PromptBuilder
            data['phan_doan']=PromptBuilder.normalize_scenes(data)
            data['sach_tham_khao']=str(summary.get('sach_tham_khao') or '').strip()
            PromptBuilder.build_muse_prompt(data,profile)
            return data
        return await self._generate_json(prompt_text,0.6,validate,max_retries,on_retry)

    async def review_full_prompt(self, draft, summary, profile, max_retries=5, on_retry=None):
        """One semantic review stage; transport retries reuse the same draft."""
        if not self.api_key:
            raise ValueError('Chưa cấu hình GEMINI_API_KEY')
        source=str(summary.get('sach_tham_khao') or '').strip()
        review_input=json.dumps({'nguon_sach_goc':source,
            'y_tuong_da_duyet':summary,'giong_van':profile.get('giong_van',''),
            'kich_ban_nhap':draft},ensure_ascii=False)
        instructions="""Bạn là biên tập viên review kịch bản Reels, đánh giá nội dung theo ngữ nghĩa.
Review và sửa trực tiếp kịch bản nháp sau đây trong MỘT phản hồi, không yêu cầu một lượt viết lại riêng.
- Giữ thông điệp, đúng sách và tác giả theo nguon_sach_goc. Chấp nhận tên dịch tiếng Việt, tên rút gọn rõ nghĩa, cách viết/phát âm tương đương nếu chắc chắn là cùng sách/tác giả. Không đối chiếu từng ký tự. Khi không chắc tên tương đương, sửa thành tên từ nguồn gốc thay vì tự đoán.
- Mở bằng nỗi đau, nhắc tên sách và tác giả tự nhiên cuối cảnh 1 hoặc đầu cảnh 2, cùng hình cuốn sách nét phấn và nhãn nguồn ở góc bảng. Nếu thiếu, thêm hoặc viết lại ngắn gọn; không chuyển sang sách khác. Nếu nguồn trống, không tự thêm nguồn.
- Kiểm tra cả nhịp kể, ngữ điệu, tính chân thật, độ khớp lời thoại và hình ảnh. Diễn giải ý sách, không bịa trích dẫn nguyên văn, nghiên cứu hoặc lời tác giả chưa có dẫn chứng.
- Tạo hoặc sửa hook_tagline: một câu hỏi/nghịch lý khơi tò mò đúng chủ đề và nỗi đau người xem, khoảng 6–14 từ, IN HOA, tối đa 2 dòng. Không dùng câu tóm tắt chung chung, tiền tố CHỦ ĐỀ, hứa hẹn sai, thông tin giật gân vô căn cứ; câu trả lời phải có trong kịch bản. Không sao chép cùng một hook cho mọi video. Không dùng nguyên tên lưu trữ/chu_de làm hook. Hook là chữ ghim xuyên suốt ở Top Header, cách mép trên 15–20% chiều cao trong vùng an toàn, không thuộc lời đọc, tách phụ đề động ở Center-Lower và nhãn sách ở góc bảng.
- Giữ đúng 4 cảnh chalkboard 9:16, tổng 16–26 giây, ưu tiên khoảng 16 giây, câu nối mượt; 1 giây lặng cuối cảnh 2, 1.5 giây hình ảnh cuối cảnh 4. Rút gọn lời để đọc tự nhiên, tối đa 4.5 đơn vị tách bởi khoảng trắng/giây có thoại. Không thay chỉ dẫn hình ảnh bằng nhận xét review.
Trả DUY NHẤT JSON gồm approved (boolean), review_notes (danh sách nhận xét ngắn), prompt_data (toàn bộ kịch bản đã sửa, gồm hook_tagline, phan_doan, caption, hashtags).
Trong phan_doan mỗi cảnh có title, duration_s, animation, loi_thoai, voice_label, voice_direction, silence_tail_s.
approved=true khi bản đã sửa đáp ứng yêu cầu. Chỉ approved=false khi không thể sửa do thiếu nguồn thiết yếu hoặc mâu thuẫn không thể giải quyết; giải thích trong review_notes.
Dữ liệu để review:
"""+review_input
        def validate_review(response):
            if not isinstance(response,dict) or not isinstance(response.get('approved'),bool):
                raise ValueError('Phản hồi review thiếu approved dạng boolean.')
            notes=response.get('review_notes',[])
            if not isinstance(notes,list) or any(not isinstance(note,str) for note in notes):
                raise ValueError('review_notes phải là danh sách văn bản.')
            if not response['approved']:
                raise RuntimeError('Gemini review chưa duyệt kịch bản: '+'; '.join(notes))
            result=response.get('prompt_data')
            if not isinstance(result,dict): raise ValueError('Review thiếu kịch bản đã sửa.')
            from backend.app.services.prompt_builder import PromptBuilder
            result['phan_doan']=PromptBuilder.normalize_scenes(result)
            if not isinstance(result.get('hook_tagline'),str) or not result['hook_tagline'].strip():
                raise ValueError('Review thiếu câu hook_tagline ghim xuyên suốt.')
            result['sach_tham_khao']=source
            result['gemini_review_notes']=notes
            PromptBuilder.build_muse_prompt(result,profile)
            return result
        return await self._generate_json(instructions,0.2,validate_review,max_retries,on_retry)

    async def _generate_json(self, text, temperature, validate, max_retries=5, on_retry=None):
        last_error='Gemini chưa trả nội dung.'
        transient=False
        invalid_content=False
        disabled=set()
        retry_after=0
        async with httpx.AsyncClient(timeout=35.0) as client:
            for attempt in range(max_retries):
                transient=False
                invalid_content=False
                for model in CANDIDATE_MODELS:
                    if model in disabled: continue
                    try:
                        response=await client.post(f'{self.base_url}/{model}:generateContent',
                            headers={'x-goog-api-key':self.api_key},
                            json={'contents':[{'parts':[{'text':text}]}],
                                  'generationConfig':{'response_mime_type':'application/json','temperature':temperature}})
                    except httpx.TransportError:
                        transient=True
                        last_error=f'{model}: kết nối Gemini tạm thời gián đoạn.'
                        continue
                    status=response.status_code
                    if status in (401,403,400):
                        raise GeminiConfigurationError(f'Gemini HTTP {status}: kiểm tra API key, quyền truy cập và cấu hình yêu cầu.')
                    if status in (404,410):
                        disabled.add(model)
                        last_error=f'{model}: không khả dụng (HTTP {status}).'
                        continue
                    if status==429 or status>=500:
                        transient=True
                        last_error=f'{model}: tạm thời quá tải (HTTP {status}).'
                        try: retry_after=max(retry_after,min(120,float(response.headers.get('Retry-After','0'))))
                        except ValueError: pass
                        continue
                    if status!=200:
                        raise GeminiConfigurationError(f'Gemini HTTP {status}: yêu cầu không hợp lệ.')
                    try:
                        data=json.loads(response.json()['candidates'][0]['content']['parts'][0]['text'])
                        result=validate(data)
                        if on_retry: await on_retry(f'Gemini đã trả nội dung bằng {model}.')
                        return result
                    except (ValueError,KeyError,IndexError,TypeError) as error:
                        invalid_content=True
                        last_error=f'{model}: nội dung chưa hợp lệ: {error}'
                if len(disabled)==len(CANDIDATE_MODELS):
                    raise GeminiConfigurationError('Không có model Gemini khả dụng. Kiểm tra tên model đã cấu hình.')
                if attempt+1<max_retries:
                    seconds=max(retry_after,min(40,5*2**attempt))+random.uniform(0,1)
                    retry_after=0
                    if on_retry: await on_retry(f'Gemini đang bận hoặc nội dung chưa đạt; thử lại sau {seconds:.0f} giây (vòng {attempt+2}/{max_retries}).')
                    await asyncio.sleep(seconds)
        if transient and not invalid_content: raise GeminiUnavailable(last_error)
        raise RuntimeError(f'Không thể sinh nội dung Gemini: {last_error}')

    def _validate_and_clean_summary(self, data: Dict[str, Any], used_topics: List[str]) -> Dict[str, Any]:
        """Kiểm tra và chuẩn hóa dữ liệu kịch bản trả về từ Gemini."""
        required = ["chu_de", "thong_diep", "dien_bien", "cau_chot"]
        for r in required:
            if not data.get(r):
                raise ValueError(f"Thiếu trường dữ liệu bắt buộc: {r}")

        dien_bien = data.get("dien_bien", [])
        if not isinstance(dien_bien, list) or len(dien_bien) != 4:
            raise ValueError(f"dien_bien phải chứa đúng 4 phân cảnh, nhận được {len(dien_bien) if isinstance(dien_bien, list) else 0}")

        # Kiểm tra trùng lặp chủ đề
        topic = str(data["chu_de"]).strip()
        norm_topic = re.sub(r"[^\w\s]", "", topic.lower())
        for u in used_topics:
            norm_u = re.sub(r"[^\w\s]", "", str(u).lower())
            if norm_topic == norm_u or (norm_topic and norm_topic in norm_u):
                raise ValueError(f"Chủ đề '{topic}' đã từng được sử dụng")

        # Kiểm tra câu chốt (8-15 từ)
        cau_chot = str(data.get("cau_chot", "")).strip()
        words = cau_chot.split()
        if len(words) < 5 or len(words) > 25:
            logger.warning(f"cau_chot có {len(words)} từ (khuyến nghị 8-15 từ): {cau_chot}")

        return {
            "chu_de": topic,
            "the_loai": str(data.get("the_loai", "Phát triển bản thân")).strip(),
            "thong_diep": str(data["thong_diep"]).strip(),
            "dien_bien": [str(s).strip() for s in dien_bien],
            "cau_chot": cau_chot,
            "sach_tham_khao": str(data.get("sach_tham_khao", "")).strip(),
        }


# Singleton instance để tái sử dụng
gemini_client = GeminiClient()
