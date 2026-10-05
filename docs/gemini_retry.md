# Khôi phục lỗi Gemini

Sinh ý tưởng và prompt dùng cùng cơ chế: model chính rồi dự phòng, tối đa 5 vòng; chờ 5/10/20/40 giây cộng độ lệch ngẫu nhiên, ưu tiên Retry-After dạng số khi server trả. 429, 5xx và lỗi mạng là tạm thời. 401/403/400 yêu cầu sửa cấu hình; 404/410 bỏ model khỏi vòng thử hiện tại. Nội dung sai cấu trúc vẫn phải được kiểm tra và không coi là lỗi quá tải.

Khi sinh prompt vẫn quá tải, trả video về cho_tao, bỏ started_at để không chiếm hạn mức tạo ngày, lưu gemini_retry_at và gemini_retry_count trong SQLite. Tiến trình nền kiểm tra mỗi 15 giây, chỉ chạy job Gemini đã hoãn đến hạn, tôn trọng tạm dừng pipeline, hồ sơ và hạn mức. Các lần hoãn chờ 60/120/240/480/900 giây. Sau 5 lần hoãn vẫn thất bại thì báo lỗi, cần Thử lại; Thử lại xóa bộ đếm. Prompt hợp lệ đã lưu được dùng lại, không gọi Gemini lần nữa. Giao diện hiển thị thông báo chờ; log nêu model và vòng thử. API key gửi qua header, không nằm trong URL gọi sinh nội dung.

Không bảo đảm loại bỏ 503 phía Google. Kiểm thử dùng phản hồi HTTP giả lập, không tạo video hoặc tính phí Gemini.
