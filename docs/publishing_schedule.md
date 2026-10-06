# Lịch đăng Reels

Duyệt chỉ lưu quyết định, caption/hashtags và đặt lịch trong SQLite. Không gọi Muse hoặc đọc/hash file trong request duyệt. Khi đến giờ, worker mở side chat gốc, kiểm tra video/file rồi gửi yêu cầu đăng. Một khóa yêu cầu ổn định và journal trước thao tác gửi ngăn tự gửi lại khi kết quả chưa rõ.

Hai khung cố định toàn hệ thống theo giờ Việt Nam (UTC+7): 06:45–07:30 và 20:00–21:15. Mỗi khung giữ tối đa một bài đang chờ hoặc đã gửi. Một giờ ngẫu nhiên được chọn và lưu khi duyệt, cách hiện tại ít nhất 15 phút. SQLite BEGIN IMMEDIATE và khóa chính slot_key bảo vệ việc đặt cùng khung từ nhiều request. Không dựa vào múi giờ của Windows.

App quét mỗi 5 giây, chỉ gửi khi đến giờ và còn trong khung. Nếu quá giờ đã chọn hơn 5 phút hoặc hết khung, bài chưa gửi chuyển sang một khung tương lai cách ít nhất 15 phút; lưu dấu khung lỡ, không đăng bù dồn. Kiểm tra lại giờ và chế độ ngay trước thao tác gửi vì việc mở Muse có thể chậm. Bài có journal gửi luôn cần đọc lại kết quả, không chuyển lại thành bài chưa gửi.

Trong chi tiết job, hủy/đổi giờ chỉ được phép khi còn ít nhất 15 phút, chưa claim và chưa có journal gửi. Giờ nhập có UTC+7, nằm trong hai khung và chưa có bài khác; giao dịch lỗi giữ nguyên lịch cũ. Hủy giữ quyết định duyệt và video, giải phóng khung, không xóa bài trên Facebook. Chế độ ở Cài đặt → Pipeline: app tự đăng (mặc định, máy/backend cần bật) hoặc chỉ xếp lịch (không gửi yêu cầu đăng). Chuyển chế độ không đổi giờ tương lai đã lưu; khung đã lỡ được xử lý theo chính sách trên.

## Đường lui cho thử nghiệm Muse tự lên lịch

Chưa bật chế độ Muse tự lên lịch và chưa cam kết đăng khi máy tắt. Trước khi thêm chế độ này, phải kiểm chứng riêng bằng một video thử: nhận mã lịch và timestamp UTC+7, đóng app/máy rồi xác nhận thời điểm đăng; thử hủy và đổi giờ trước hạn. Nếu không có receipt hoặc kết quả không rõ, không giao cùng bài cho app đăng lại. Phải xác nhận lịch bên Muse đã hủy trước khi chuyển quyền thực thi sang app; mode chỉ xếp lịch là điểm dừng an toàn. Mặc định hiện tại là app theo lựa chọn của người dùng, không thử giao lịch cho Muse trong quá trình triển khai.
