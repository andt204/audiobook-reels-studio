# Prompt Muse theo nhịp thoại tự nhiên

Prompt bắt đầu bằng [Global Style & Audio-Visual Flow], xác định chalkboard line-art 9:16, faceless, film grain, phụ đề Montserrat trắng viền đen theo cụm từ và giọng đọc nhất quán theo hồ sơ kênh.

Gemini viết một mạch thoại rồi chia vế theo hình ảnh. Cảnh 1 treo lửng, cảnh 2 nối câu và hạ nhịp, cảnh 3 ngắn dứt khoát, cảnh 4 nối ý và lắng đọng. Không còn bắt buộc 12–15 từ cho từng cảnh hoặc 5 giây/cảnh.

Các trường phân cảnh: title, duration_s, animation, loi_thoai, voice_label, voice_direction, silence_tail_s. Tổng 16–26 giây; 3.5 / 4 / 3.5 / 5.5 là mốc tham khảo. Cảnh 2 mặc định 1 giây im lặng hoàn toàn, cảnh 4 giữ hình ảnh 1.5 giây sau lời kết rồi tối dần. Giới hạn mật độ thoại tổng giúp từ chối kịch bản quá dài so với thời gian có lời.

Builder tính start_s, end_s, time_range, segment_index và word_count từ nội dung thực, kiểm tra thời gian hữu hạn và khoảng lặng nhỏ hơn thời lượng. Màn duyệt hiển thị thời lượng file thật; mốc phân cảnh là mốc dự kiến theo kịch bản.

Job đang chờ dùng prompt cũ được sinh lại khi Run now nếu chưa có marker định dạng mới. Video đã tạo không bị thay đổi. Các giới hạn ffprobe vẫn áp dụng, với mức thời lượng tối thiểu mặc định mới là 16 giây. Nội dung tạo thực tế và ngữ điệu cần người dùng duyệt sau khi Muse render.


Kịch bản mới qua một lượt Gemini review và sửa trước khi gửi Muse. Không còn so khớp cứng tên sách/tác giả trong builder; review được cấp nguồn gốc, chấp nhận tên dịch/tên tương đương và sửa nếu thiếu. Code kiểm tra JSON, 4 cảnh, lời thoại/hình ảnh không trống, thời lượng và mật độ thoại. Gemini trả approved=true cùng prompt_data hoàn chỉnh; nếu không duyệt thì dừng, không gửi bản nháp. Nguồn sách lưu trong kết quả luôn lấy từ ý tưởng đã duyệt.

Bản nháp được lưu trong gemini_draft_json trước lượt review; lỗi mạng/503 dùng lại nháp khi thử lại. Prompt đã review lưu trong full_prompt_text được dùng lại. Prompt cũ chưa review được lấy các phân cảnh đã lưu để review, không viết lại nháp khi còn dùng được. Review cũng có cơ chế model dự phòng và backoff; thường thêm một lượt API, có thể có các lượt thử lại khi lỗi.
