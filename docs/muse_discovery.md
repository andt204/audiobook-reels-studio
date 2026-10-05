# Tích hợp Muse: kết quả khảo sát và giới hạn kiểm chứng

## Cập nhật khảo sát trực tiếp

Phiên Chromium headed dùng cookie hiện tại đã tải lịch sử thành công. Thẻ tin nhắn assistant là con trực tiếp của Chat messages, có `data-message-role="assistant"` và `data-message-id`. Selector mặc định đã cập nhật thành `[role="log"][aria-label="Chat messages"] > [data-message-role="assistant"]`. Video avatar Muse nằm ngoài vùng này nên bị loại khỏi kết quả.

Đã bấm New side chat trên phiên thật, URL chuyển từ `https://muse.ai/` sang `https://muse.ai/thread/new`. Đây là URL soạn chat tạm; sau khi gửi worker đợi URL `/thread/...` cụ thể, không chấp nhận `/thread/new` làm định danh cuối. Chưa gửi prompt trong khảo sát này nên chưa nghiệm thu URL sau gửi hoặc tải file thực. Các ghi chú chưa xác minh selector assistant bên dưới là lịch sử trước lần khảo sát này.

Đặc tả gốc: `muse_worker_spec.md`. Bản triển khai không đọc bảng Today và không xét các câu thông báo hoàn tất.

## Selector đã quan sát trên DOM thực

| Thành phần | Selector |
| --- | --- |
| Tạo side chat | `button[aria-label="New side chat"]` |
| Khung chat | `[role="log"][aria-label="Chat messages"]` |
| Nhập prompt | `textarea[placeholder="Message"]` |
| Tải video | `button[aria-label="Download video"]` |

Selector tin nhắn assistant chưa xác minh. Các phiên khảo sát chỉ đọc đã bị kẹt ở Connecting, không gửi prompt và không tạo video. Không suy ra selector từ ảnh chụp. `MUSE_ASSISTANT_MSG_SELECTOR` mặc định rỗng; worker báo `giao_dien_doi` trước khi gửi nếu chưa cấu hình.

Phải cấu hình trong `.env` selector thực tế sau khi kiểm tra DOM:

```dotenv
MUSE_ASSISTANT_MSG_SELECTOR=<selector chỉ chọn tin nhắn Muse trong khung chat>
MUSE_CHAT_ID_SELECTOR=<phần tử chứa định danh side chat đang mở>
MUSE_CHAT_ID_ATTRIBUTE=<thuộc tính chứa ID, mặc định data-thread-id>
```

Không chép các giá trị mẫu trên vào cấu hình. Nếu URL side chat thực sự thay đổi thì định danh URL được dùng. Nếu URL không đổi, phải xác minh ID DOM thay đổi; thiếu cả hai thì dừng trước khi gửi. Tuyệt đối không chuyển về Main chat.

`MUSE_LOGIN_SELECTOR` và `MUSE_BUSY_SELECTOR` có thể tùy chỉnh; các mặc định hiện tại là tín hiệu ứng viên, chưa được kiểm chứng trên phiên tạo video thực. Selector chỉ được xem là đã hoàn thiện sau khi chạy nghiệm thu có đăng nhập.

## Tải và kiểm tra file

Ưu tiên URL HTTP(S) của video bằng request của BrowserContext; nếu không dùng được thì hover và bấm Download video trong đúng tin nhắn. `blob:` và HLS chuyển sang nút tải. Chưa khảo sát được endpoint mạng nên chưa triển khai ghép HLS; nếu nút tải không xuất file hợp lệ thì báo lỗi, không lưu playlist như MP4. Không lưu query token vào log hoặc source_video_url.

`tools/ffmpeg/ffprobe.exe` đã chạy được trên Windows, phiên bản 4.0.2. Nguồn: gói npm ffprobe-static 3.1.0, tarball https://registry.npmjs.org/ffprobe-static/-/ffprobe-static-3.1.0.tgz; đã kiểm tra SHA512 theo dist.integrity trước khi giải nén. Có thể thay bằng ffprobe hiện hành qua PATH hoặc biến FFPROBE_PATH. Chưa cài ffmpeg.

File tải vào `.part`, kiểm tra 18–26 giây, tỷ lệ dọc 1.70–1.80, audio, tối thiểu 200000 byte, tối đa 300 MB rồi đổi tên. Màn duyệt hiển thị thời lượng thật và toàn bộ muse_reply_text. Cảnh báo `nhieu_video` nghĩa là lấy video cuối trong các tin mới.

## Cấu hình và lưu trữ

API settings pipeline hỗ trợ max_concurrent (1–4), video_timeout_s, settle_s, text_only_grace_s, poll_interval_s, duration_min_s, duration_max_s, max_file_mb, download_retries. Mặc định: 2 luồng, 900 giây, ổn định 10 giây, chữ không có video 180 giây, poll 2 giây, 18–26 giây, 300 MB, 2 lần thử lại tải.

Schema version 2 được nâng cấp thêm cột, bảo toàn dữ liệu. Tên cột theo app: path_video, file_size_bytes, duration_sec; chat_url là chuẩn và muse_chat_url là alias tương thích. video_url của API là đường dẫn phục vụ file trong app; source_video_url là URL nguồn đã bỏ query. Cập nhật hoàn tất chỉ hợp lệ khi trạng thái dang_tao; callback lặp không phát sự kiện duyệt lần hai.

Khi khởi động, job dang_tao quá hạn trở về cho_tao và file .part cũ được dọn. Cookie hết hạn hoặc giao diện đổi làm tạm dừng pipeline. Chỉ timeout được thử lại một lần bằng side chat mới. Telegram cần cấu hình bot và chat ID; không cấu hình thì không gửi.

## Kiểm chứng

38 test tự động đã vượt qua; frontend TypeScript/Vite build thành công. Bao gồm ổn định nội dung, text-only, nhiều video, metadata, lỗi phiên/chat, giới hạn tải, cập nhật DB có điều kiện, pause/quota và 4 page dùng chung context trên Chromium Windows với tác vụ Muse mô phỏng.

Chưa đạt nghiệm thu 10 video thực hoặc 12 job song song thực. Chưa xác minh định danh side chat, selector assistant, endpoint mạng hay phong cách trong chat riêng. Backend đang chạy trước lúc thay đổi cần khởi động lại để nạp mã mới; không tự gửi lại các prompt cũ trong quá trình kiểm tra.

## Xác nhận gửi khi chạy nhiều tab

Worker đưa tab đang gửi lên trước, chờ các trạng thái Connecting/Still sending biến mất ổn định, rồi tìm đúng nội dung prompt trong tin nhắn user của vùng Chat messages. Chỉ sau bước này mới phát muse.sent và mở khóa cho job kế tiếp. Đây là xác nhận từ giao diện, không phải phản hồi từ endpoint Muse. Quá 90 giây thì báo muse_ket_noi_loi/muse_gui_chua_xac_nhan; không tự gửi lại prompt chưa xác nhận. Không được chuyển về Main chat nếu không tạo được side chat mới.
