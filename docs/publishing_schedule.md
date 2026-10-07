# Lịch đăng Reels

## Sử dụng

Cài đặt → Lịch đăng → chọn hồ sơ → chọn chế độ. Đặt số ngày mỗi đợt, ngày neo chu kỳ, giờ giao đợt và các khung giờ Việt Nam. Mỗi khung nhận một video. Mặc định 3 ngày × 2 khung = 6 video; sáng 06:45–07:30, tối 20:00–21:15. Giờ từng video được chọn ngẫu nhiên, lưu SQLite và chỉ đọc trên lịch.

Nhấn **Lưu & xem trước thay đổi**, kiểm tra các bài giữ/hủy/xếp lại/khóa rồi **Xác nhận áp dụng lịch**. Lưu cấu hình chưa hủy lịch đang hoạt động. Tiến trình áp dụng chạy nền và tiếp tục từ bước đã lưu sau khi app khởi động lại. Tham số partial/cutoff/xác minh/trễ được lưu ngay; cấu hình thay đổi lịch tạo bản nháp.

**Duyệt video** chỉ ghi quyết định và caption/hashtags, trả ngay. Trong chế độ Muse, bài vào Chờ xếp lịch, không gửi prompt trong request duyệt. FIFO theo thời điểm duyệt.

## Chế độ

- **App tự đăng:** backend cần chạy. Worker mở chat gốc và gửi yêu cầu khi đến giờ. Không gửi nếu tắt lịch, pause hoặc profile đang áp dụng cấu hình. Bài lỡ giờ chuyển sang khung tương lai, không đăng bù. Hồ sơ đã cấu hình dùng khung/lead riêng; hồ sơ chưa cấu hình giữ hai khung và lead 15 phút cũ.
- **Giao lịch theo đợt cho Muse:** một prompt cho toàn bộ đợt; top-up chỉ gửi bài mới trong một prompt bổ sung. App giao theo giờ đã cấu hình ở ngày trước chu kỳ; khi áp dụng thay đổi, đợt mới có thể được giao ngay sau đối chiếu/hủy. Backend cần chạy để giao lệnh và đọc kết quả. Muse tự thực thi sau khi nhận lịch còn phải kiểm chứng thực tế.
- **Chỉ xếp lịch trong app:** giữ hàng chờ, không gửi lệnh cho Muse. Chuyển chế độ bằng quy trình áp dụng cấu hình, không sửa mã.

Hồ sơ cũ mặc định giữ chế độ app. Dropdown trong tab Pipeline chỉ là mặc định cho hồ sơ chưa có cấu hình lịch riêng.

## Xác nhận và chống trùng

Mỗi bài có `schedule_key = v{video_id}:g{generation}`, ID/tên Muse và link chat/tin nhắn gốc. Receipt JSON đợt phải khớp request_id, batch_id, page; từng mục phải khớp key, ID/tên, giờ UTC+7 và có schedule_id. Thiếu/trùng/sai mục chỉ khóa mục đó. Các mục được nhận không gửi lại. Không dùng câu văn để đoán thành công.

Journal được ghi trước Enter. Yêu cầu có thể đã gửi mà chưa rõ kết quả luôn được đối chiếu bằng lệnh chỉ đọc; không tự gửi lại. Chỉ cancelled hoặc not_found cụ thể đúng key mới giải phóng bài. Danh sách thiếu không chứng minh lịch không tồn tại. Lịch mồ côi được cảnh báo trong màn Lịch đăng.

Áp dụng cấu hình: đóng băng → đối chiếu Muse → phân loại → hủy lịch có thể hủy → tính slot mới → giao lịch mới → báo cáo. Bài đã đăng là trạng thái cuối; bài sát giờ, gửi/hủy chưa rõ vẫn chiếm sức chứa ngày. Tối đa một thế hệ lịch hiệu lực mỗi video. Retry hủy tối đa một lần, chỉ sau đối chiếu xác nhận lịch còn tồn tại. Slot của bài đã đăng/khóa được tính kể cả khi giờ cũ nằm ngoài khung mới.

Màn **Lịch đăng** hiển thị đợt/phiên bản, giờ Việt Nam, trạng thái và key. Bài khóa có xác nhận thủ công đã hủy/đã đăng kèm URL/vẫn còn lịch kèm schedule_id; API kiểm tra thế hệ, từ chối khi lệnh đang chạy và lưu audit.

Tắt lịch dùng **Xem trước hủy toàn bộ lịch** hoặc bỏ Bật lịch rồi áp dụng. Bài hủy chưa rõ vẫn có thể được Muse thực thi; app không chuyển các bài đó sang đăng trực tiếp. Chuyển về app chỉ nhận bài chưa gửi hoặc đã xác nhận hủy/không có lịch. Việc kiểm tra sau giờ đăng dựa trên JSON Muse; không mở Facebook để xác minh độc lập.

## Vận hành và kiểm chứng

Migration v3 giữ post/video ID, lịch cũ, khóa idempotency và sequence; tạo bảng batch/slot/history/run/command cùng constraints. Sao lưu trước nâng cấp. Giờ lưu UTC có timezone; hiển thị UTC+7. Scheduler giao đợt quét 15 giây; publisher app quét 5 giây.

Telegram chỉ gửi khi có token/chat cấu hình, qua API Telegram thật; không xem endpoint test giả lập là bằng chứng gửi thành công. Log và cảnh báo luôn lưu trong app.

Test tự động dùng Muse giả, bao gồm partial receipt, restart, cancellation race, query thiếu, mode fallback, migration rollback và ví dụ 3 đã đăng + 2 giao lại + 1 khóa. Những test này **không chứng minh Muse có thể đăng khi máy tắt**. Trước khi vận hành chế độ Muse, thử một ngày rồi ba ngày, kiểm tra giờ thực tế, hủy và đổi cấu hình. Nếu Muse không hỗ trợ hoặc không xác nhận, giữ bài khóa và dùng app cho các bài an toàn. Bản triển khai không tự kích hoạt giao lịch thật.
