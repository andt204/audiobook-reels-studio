# Kế hoạch đăng đúng video đã duyệt qua Muse Playwright

## Kết quả kiểm tra

- POST /api/videos/{id}/approve chỉ gọi Repository.atomic_approve_video: videos → da_duyet; tạo posts → cho_dang. Không gọi publisher hoặc mở Playwright.
- services/publisher.py chưa triển khai: publish_reel trả URL example.com, verify_post trả verified=True giả lập.
- Scheduler._dispatch_publisher vẫn TODO. lifespan chỉ chạy vòng thử lại Gemini, không có dispatcher xuất bản.
- Trạng thái publisher_status hiện được ghi cứng Trực tuyến, không phản ánh worker thật.
- DB hiện có post 2/video 14 và post 1/video 7 chờ đăng, có chat_url và file MP4. Việc lập kế hoạch không gửi yêu cầu đăng và không thay trạng thái các bài này.

## 1. Khảo sát Muse bằng thao tác chỉ đọc

Mở chat_url của video trong context có cookie Muse, xác minh đăng nhập và đọc cấu trúc tin nhắn/video. Kiểm tra Muse có cho đính kèm MP4, chọn một asset cụ thể để đăng, và trả cấu trúc kết quả đăng nào (tool result, asset ID, Facebook post ID/URL). Chưa gửi lệnh đăng trong bước này. Không đoán selector hay endpoint.

Trang đích được cấu hình riêng trong hồ sơ bằng tên trang, URL hoặc Page ID. Theo lựa chọn của người dùng, hồ sơ Sách Nói - Bạn Nghe dùng đúng tên trang này; nếu Muse gặp nhiều trang cùng tên thì phải dừng hỏi lại. Không lấy trang gần nhất đang được Muse nhớ làm mặc định.

## 2. Gắn bài đăng với video đã duyệt

Lúc duyệt, chốt video_id, đường dẫn MP4, SHA-256, kích thước/thời lượng, caption, hashtags, chat_url và trang đích vào bản ghi xuất bản. Caption/hashtags là bản người dùng đã duyệt, không dùng Gemini sửa thêm. Khóa gửi ổn định cho một phiên bản video và trang đích; không tạo khóa mới mỗi lần thử lại.

Ưu tiên đính kèm đúng MP4 đã duyệt nếu Muse hỗ trợ tải file. Nếu dùng asset có sẵn trong side chat, cần định danh tin nhắn/asset và bằng chứng liên kết với MP4 đã duyệt. Chỉ video cuối cùng hoặc tiêu đề có thể thay đổi là chưa đủ. Bổ sung lưu định danh asset/tin nhắn lúc nhận video mới; với video cũ, thử đối chiếu asset bằng file/hash khi có thể. Nếu không thể xác minh đúng asset, dừng job với lý do rõ ràng. Không yêu cầu Muse tạo lại video để đăng.

## 3. Dispatcher thật và claim nguyên tử

Sau khi giao dịch duyệt thành công, đánh thức publish dispatcher. Dispatcher chạy trong lifespan và có quét hàng đợi để chịu được khởi động lại. Dùng UPDATE có điều kiện cho_dang → dang_dang để một bài chỉ có một worker tiếp nhận. Ban đầu đăng tuần tự một bài để tránh tranh chấp tài khoản Facebook; gen video vẫn dùng cấu hình song song hiện tại.

Tôn trọng pipeline/hồ sơ tạm dừng. Cho phép trạng thái cho_dang cùng thông báo đang tạm dừng thay vì giả vờ đã bắt đầu đăng. Không gọi hàm mock hiện tại. Các bài chờ tồn tại trước lúc triển khai cần hiển thị danh sách và chỉ được kích hoạt khi người dùng yêu cầu tiếp tục, tránh tự đăng toàn bộ bài cũ khi bật dispatcher lần đầu.

## 4. Playwright đăng qua Muse

Context đăng riêng, nạp cùng cookie đăng nhập nhưng tách phiên đang tạo video. Vào đúng chat_url đã lưu, xác minh video/asset và trang đích trước khi gửi. Ghi mốc tin nhắn và journal trong DB trước thao tác gửi.

Yêu cầu Muse đăng chính xác asset được chọn hoặc MP4 đính kèm, caption và hashtags đã duyệt, trang đích được cấu hình; giữ nguyên video, không tạo lại hoặc lấy video khác. Nhãn AI được yêu cầu theo cấu hình/nền tảng khi áp dụng.

Theo dõi xác nhận gửi, chờ kết quả liên quan tới lần yêu cầu này. Log có post_id và video_id, ảnh chụp khi lỗi. Chỉ dùng tín hiệu đã khảo sát, không kết luận đăng thành công từ lời nói chung chung của Muse.

## 5. Xác minh thành công và chống đăng trùng

Luồng: cho_dang → dang_dang → da_dang / dang_chua_ro / loi.

- da_dang: có post ID/URL thực và bằng chứng thuộc đúng trang, đúng video, đúng lượt gửi. Nếu thiếu quyền đọc Facebook để kiểm chứng đầy đủ, ghi rõ giới hạn và không coi lời hứa của Muse là bằng chứng hoàn tất.
- dang_chua_ro: yêu cầu đã hoặc có thể đã được gửi, nhưng mất kết nối/hết giờ/chưa đủ bằng chứng. Không tự gửi lại.
- loi: xác định chưa gửi, hoặc có lỗi rõ ràng không tạo bài; lưu giai đoạn thất bại.
- Retry tự động chỉ cho lỗi chắc chắn xảy ra trước khi gửi. Khởi động lại khi đang đăng phải đối soát post/journal; không đưa thẳng về cho_dang.
- Thử xuất bản lại giữ nguyên video; sau khi đã gửi phải xác minh chưa có bài trước khi cho gửi lại. Không dùng nhánh Thử lại render video cho lỗi xuất bản.

## 6. Giao diện và API

Duyệt thành công trả post_id và trạng thái dispatcher thật. Queue hiển thị đang đăng, các bước xử lý, lỗi/đang chờ và URL bài thực khi hoàn tất. Đồng bộ log xuất bản (ref_type=post) vào drawer hiện chỉ đọc log video. Poll trạng thái ngay sau duyệt và định kỳ như hiện có.

Sửa chỉ báo publisher Trực tuyến ghi cứng thành trạng thái hoạt động thực. Giữ thao tác Xác nhận đã đăng cho dang_chua_ro; nút thử lại xuất bản tách khỏi render.

## 7. Kiểm thử và triển khai

Unit/integration: duyệt đánh thức dispatcher sau commit; click kép và hai worker không đăng trùng; đóng băng caption/hashtags/trang đích; giữ nguyên MP4; sai asset hoặc thiếu trang đích thì không gửi; lỗi trước/sau gửi phân loại khác nhau; restart không gửi lại; đồng bộ log post vào queue.

Playwright với trang giả lập: vào đúng chat, chọn đúng attachment/asset, bắt xác nhận gửi và post ID/URL; không có tín hiệu thì dang_chua_ro; thay layout thì báo lỗi rõ.

Chạy dry-run thực tế tới bước xác minh video + trang đích, không gửi. Khi người dùng yêu cầu đăng thử, kiểm chứng một video đã duyệt trên trang đích được chỉ định, đọc kết quả thực, rồi mới bật dispatcher cho hàng đợi. Không tự đăng các bài cũ trong quá trình khảo sát hoặc viết code.

## Tiêu chí hoàn tất

Duyệt một video đủ điều kiện làm worker Playwright chạy; worker gửi đúng video/caption/hashtags tới đúng trang; app ghi đúng kết quả hoặc trạng thái chưa rõ; không có success giả, không đăng trùng khi retry/restart; queue phản ánh trạng thái thực và chứa link bài đã xác minh.
