# Tự động tạo video

Trong Cài đặt → Pipeline tự động, bật “Tự động tạo video sau khi duyệt ý tưởng” và lưu.
Backend quét hàng đợi mỗi 5 giây, lấy tối đa số job theo `max_concurrent` mỗi đợt.
Chỉ xử lý hồ sơ đang bật, không tạm dừng, job `cho_tao` đã tới hạn thử lại.
Không tự tạo hoặc duyệt ý tưởng; không tự duyệt video. Lịch đăng có cấu hình riêng.

Tắt Auto để không nhận/gửi thêm job mới. Video đã gửi Muse tiếp tục hoàn tất.
Run now vẫn chạy khi Auto tắt, nhưng phải bỏ tạm dừng pipeline trước.
Các lượt từ chối và tạo lại được xử lý như job chờ tạo khi Auto bật.

Gemini quá tải được thử lại có giới hạn theo thời gian lưu trong DB, kể cả khi Auto tắt.
Lỗi kết nối Muse trước khi gửi chỉ mở lại phiên một lần. Job lỗi khác không được Auto gửi lại.
Cookie hết hạn hoặc giao diện đổi sẽ tạm dừng pipeline; cần sửa nguyên nhân trước.

Trước khi bấm gửi Muse, backend ghi `muse_prompt_attempted_at`.
Nếu backend khởi động lại sau bước này, job chuyển sang lỗi cần kiểm tra, không tự gửi trùng.
Khi muốn thử lại thủ công, kiểm tra chat Muse trước nếu chưa rõ kết quả, rồi dùng nút Thử lại render.
Lỗi hệ thống không tăng số lượt tạo lại của người duyệt.
