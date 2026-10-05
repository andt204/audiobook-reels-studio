# Đặc tả triển khai: Muse worker (gửi prompt, nhận biết video xong, tải về, kiểm chứng)

Tài liệu tự đủ để triển khai. Người triển khai không cần đọc lịch sử trao đổi.

## 0. Bối cảnh

- Ứng dụng cá nhân chạy trên máy người dùng: Python, FastAPI, SQLite (aiosqlite), Playwright (async). Worker này là một module trong backend (`muse_worker.py`, selector đặt riêng trong `selectors.py`).
- Muse AI (https://muse.ai) là một agent dạng chat, dùng qua web. Người dùng đã đăng nhập sẵn bằng cookie xuất từ extension Cookie Editor (file JSON), worker nạp cookie vào Playwright.
- Cách dùng thủ công đã được xác nhận: gõ prompt 4 phân đoạn, thêm câu "tạo video này cho tôi", Muse trả lời trong chat bằng một video (có nút ▶), kèm danh sách P1-P4 và đôi khi lời ghi chú. Hover vào video hiện các nút: biểu tượng cảm xúc, trả lời, tải xuống.
- Giao diện có "Main chat" và "Side chats" (nút "+" tạo side chat mới). Người dùng đã xác nhận chạy nhiều chat song song được.
- Bên phải màn hình có panel "Today" liệt kê các tác vụ của Muse. Panel này dùng chung cho cả tài khoản, nội dung không đồng nhất, không gắn với chat nào.

**Điều cấm trong module này**
1. Không dùng panel "Today" bên phải để nhận biết trạng thái.
2. Không dựa vào chữ như "Xong!" trong tin nhắn (Muse viết khác nhau mỗi lần).
3. Không đoán kết quả: không có video thì báo lỗi, không tự tải ảnh/thumbnail thay thế.
4. Không tự sửa prompt để lách bộ lọc nội dung của Muse.

## 1. Giao diện của module

```python
@dataclass
class MuseJob:
    video_id: int
    prompt_text: str          # full_prompt_text đã ghép sẵn, chưa gồm câu đuôi
    dest_path: Path           # VIDEOS_DIR / f"{video_id}.mp4"

@dataclass
class MuseResult:
    path: Path
    method: str               # "src" | "button" | "network"
    meta: dict                # width, height, fps, duration, size, has_audio
    muse_reply_text: str      # toàn bộ chữ Muse trả lời trong chat của job
    chat_url: str
    video_count: int          # số video tìm thấy trong tin nhắn mới
    warnings: list[str]       # ví dụ "nhieu_video"

class MuseError(Exception):
    error_type: str           # xem mục 7
    detail: str

async def run_job(page: Page, job: MuseJob, cfg: MuseConfig) -> MuseResult: ...
```

Mỗi job có BrowserContext riêng trong cùng Chromium, được nạp bản sao cookie/storage_state đăng nhập. Các job không chia sẻ localStorage, BroadcastChannel hoặc service worker. Đóng context ở `finally`; mỗi lần thử lại tạo context mới.

## 2. Quy trình tổng: hai pha

**Pha 1: Khởi tạo (ngắn, tuần tự giữa các job)**
Bọc trong `asyncio.Lock` dùng chung toàn worker. Lý do: nhiều tab cùng bấm "+" gần như đồng thời có thể nhầm chat của nhau.
1. Bấm nút tạo side chat mới (`SEL.new_side_chat`), chờ chat trống hiện ra.
2. `baseline = số tin nhắn của Muse hiện có trong chat` (thường 0, vẫn phải đo).
3. Gõ `job.prompt_text + "\n\ntạo video này cho tôi"`, gửi (Enter hoặc nút gửi).
4. Chờ 3 giây (giao diện ghi nhận tin nhắn), ghi `chat_url = page.url`, nhả khóa.

**Pha 2: Chờ và thu kết quả (lâu, chạy song song)**
Chạy mục 3, 4, 5, 6. Trong lúc chờ, mỗi vòng kiểm tra phải đối chiếu `page.url == chat_url`; khác thì ném `chat_bi_doi`.

Toàn bộ job (cả hai pha) nằm dưới `asyncio.Semaphore(max_concurrent)`.

## 3. Nhận biết "Muse đã trả kết quả"

**Định nghĩa:**
- "Tin nhắn của Muse" là phần tử `SEL.assistant_msg` (không tính tin nhắn người dùng).
- "Tin nhắn mới" là các tin nhắn có chỉ số từ `baseline` trở đi.
- "Có video" nghĩa là trong các tin nhắn mới có ít nhất một phần tử `SEL.video` (thẻ `<video>`).

**Vòng thăm dò** (mỗi 2 giây, tối đa `video_timeout_s`):
1. Đếm `n` tin nhắn của Muse. Nếu `n <= baseline`, chờ tiếp.
2. Gom tin nhắn từ `baseline` đến `n-1`: `has_video` (có ít nhất một video), `video_count`, `reply_text` (chữ các tin nhắn, ngăn cách bằng xuống dòng).
3. Chữ ký trạng thái: `sig = (n, has_video, video_count, tổng độ dài chữ)`.
4. Nếu có phần tử báo Muse đang bận (`SEL.busy_indicator`, ví dụ dấu "đang gõ", tùy chọn) và đang hiển thị thì coi như chưa ổn định, đặt lại đồng hồ.
5. `sig` đổi so với lần trước thì ghi lại `last_sig` và đặt `stable_since = now`.
6. `sig` giữ nguyên thì kiểm tra thời gian ổn định:
   - Có video và ổn định ≥ `settle_s` (mặc định 10 giây): **hoàn tất**, sang mục 4.
   - Không có video và ổn định ≥ `text_only_grace_s` (mặc định 180 giây): ném `muse_khong_tra_video` kèm `reply_text` (cắt 500 ký tự). Thời gian chờ dài hơn là cố ý: Muse có thể gửi tin nhắn trung gian ("đang tạo, chờ nhé") rồi mới gửi video, nên 10 giây là quá sớm để kết luận chỉ có chữ.
7. Vượt `video_timeout_s` (mặc định 900 giây): ném `het_gio`.

**Phát hiện cookie hết hạn trong lúc chờ:** nếu `page.url` chuyển sang trang đăng nhập, hoặc phần tử đăng nhập (`SEL.login_marker`) xuất hiện, ném `cookie_het_han`.

**Nhiều video:** nếu `video_count > 1`, dùng video **cuối cùng** trong các tin nhắn mới, thêm cảnh báo `"nhieu_video"` vào `warnings`.

**Lưu ý:** việc Muse gửi lời ghi chú sau video (ví dụ cảnh có chữ tiếng Anh, hoặc tái sử dụng cảnh cũ) có thể đến sau 10 giây. Chấp nhận giới hạn này; `muse_reply_text` lưu những gì có tại thời điểm hoàn tất.

## 4. Lấy file video

Thử lần lượt, dừng khi một cách thành công. Mỗi cách tải được thử lại tối đa 2 lần (cách nhau 3 giây) nếu lỗi mạng.

1. **URL trực tiếp:** lấy `src` của thẻ `<video>` cuối cùng (hoặc của `<source>` bên trong). Nếu bắt đầu bằng `http`, tải bằng `page.context.request.get(url)` (dùng cùng cookie), ghi vào `dest.with_suffix(".part")`.
2. **Nút tải:** nếu `src` là `blob:` hoặc không có: hover vào video, bấm `SEL.download_btn` (nút cuối cùng) trong `page.expect_download(timeout=60s)`, `download.save_as(part_path)`.
3. **Yêu cầu mạng** (chỉ khi mục khảo sát cho thấy cần): bắt phản hồi có `content-type` bắt đầu bằng `video/` hoặc URL kết thúc `.mp4`. Nếu là HLS (`.m3u8`) thì dùng `ffmpeg -i <url> -c copy` kèm header cookie.

Giới hạn an toàn: dung lượng tối đa `max_file_mb` (mặc định 300 MB). Không ghi URL có chữ ký/token đầy đủ vào log: chỉ log phần đường dẫn, bỏ query string.

## 5. Kiểm chứng file (`ffprobe`)

Chạy `ffprobe -v error -print_format json -show_streams -show_format`. Mọi điều kiện sau phải đạt:

| Điều kiện | Quy tắc |
|---|---|
| Đọc được | `ffprobe` thành công, có luồng video |
| Tỉ lệ khung | `1.70 ≤ height / width ≤ 1.80` (khung dọc 9:16) |
| Thời lượng | `duration_min_s ≤ duration ≤ duration_max_s`, mặc định 18-26 giây (log Muse cho thấy cả 20 và 24 giây, không đòi đúng 20) |
| Âm thanh | Có ít nhất một luồng audio (video phải có lồng tiếng) |
| Dung lượng | ≥ 200 KB |

Không đạt thì xóa file `.part` và ném `video_khong_hop_le` kèm danh sách lý do. Đạt thì `os.replace(part_path, dest_path)` (đổi tên nguyên tử). Không để lại file `.part`.

## 6. Ghi kết quả vào DB

Thực hiện trong một transaction. Điều kiện cập nhật: `WHERE id = ? AND status = 'dang_tao'`, kiểm tra `rowcount`; nếu 0 thì job đã bị xử lý bởi tiến trình khác, không ghi gì.

| Cột `videos` | Giá trị |
|---|---|
| `video_path` | đường dẫn `dest_path` |
| `video_url` | URL gốc nếu có (đã bỏ token), không thì NULL |
| `width`, `height`, `fps`, `duration_sec`, `size_bytes` | từ `ffprobe` (`fps` từ `avg_frame_rate`) |
| `muse_reply_text` | **cột mới**: lời Muse trả lời |
| `chat_url` | **cột mới** |
| `warnings_json` | **cột mới**: danh sách cảnh báo |
| `finished_at` | thời điểm UTC ISO mili-giây có `Z` |
| `status` | `cho_duyet_video` |

Thêm 3 cột mới vào schema. Nếu DB đã tạo, tăng `PRAGMA user_version` và thêm bước migration. Ghi một dòng vào `events` (`ref_type=video`) cho mỗi mốc: `muse.sent`, `muse.reply_detected`, `muse.downloaded`, `muse.validated`. Sau cùng gửi thông báo Telegram "có video chờ duyệt".

Màn hình Duyệt video phải hiển thị `muse_reply_text` và `warnings`, vì Muse có thể tự ghi chú vấn đề (ví dụ cảnh có chữ tiếng Anh do AI vẽ, hoặc tái sử dụng cảnh của video trước).

## 7. Lỗi và cách xử lý

Khi gặp lỗi: chụp màn hình vào `SCREENSHOTS_DIR/{video_id}_{timestamp}.png`, ghi `videos.status='loi'`, `error_type`, `error_detail`, ghi `events`, báo Telegram.

| `error_type` | Khi nào | Xử lý tự động |
|---|---|---|
| `cookie_het_han` | bị đưa về trang đăng nhập | Dừng **toàn bộ** worker, báo người dùng tải cookie mới, không thử lại |
| `het_gio` | quá `video_timeout_s` | Tự thử lại đúng 1 lần (tạo lại từ pha 1), vẫn lỗi thì `loi` |
| `muse_khong_tra_video` | chỉ có chữ, không video | Không tự thử lại; hiển thị nội dung Muse cho người dùng quyết định |
| `video_khong_hop_le` | không qua kiểm chứng mục 5 | Không tự thử lại |
| `chat_bi_doi` | tab rời khỏi chat của job | Không tải gì, không tự thử lại |
| `giao_dien_doi` | không tìm thấy selector bắt buộc | Dừng worker, báo người dùng sửa `selectors.py` |
| `khac` | lỗi không rõ | `loi`, lưu ảnh chụp và log |

Mọi nhánh lỗi phải dọn file `.part` và đóng tab.

## 8. Song song và khôi phục

- `max_concurrent` mặc định 2, tối đa 4. Mỗi job một `page`, cùng một `BrowserContext`.
- Pha khởi tạo tuần tự (khóa), pha chờ song song. Giữa các thao tác trên giao diện nghỉ ngẫu nhiên `action_delay_s` (2-6 giây).
- Không bắt đầu job mới khi `pipeline_paused`, khi profile chạm hạn mức ngày, hoặc khi đã ném `cookie_het_han`.
- Khi khởi động lại: job `dang_tao` có `started_at` quá `video_timeout_s` thì đặt lại `cho_tao`; xóa mọi file `*.part` còn sót trong `VIDEOS_DIR`.

## 9. Cấu hình (`settings`)

| Khóa | Mặc định |
|---|---|
| `max_concurrent` | 2 |
| `video_timeout_s` | 900 |
| `settle_s` | 10 |
| `text_only_grace_s` | 180 |
| `poll_interval_s` | 2 |
| `duration_min_s` / `duration_max_s` | 18 / 26 |
| `max_file_mb` | 300 |
| `download_retries` | 2 |
| `action_delay_s` | 2-6 |

## 10. Cần khảo sát trước khi code (chưa biết)

Ghi kết quả vào `docs/muse_discovery.md` rồi điền `selectors.py`. Dùng `playwright codegen` và DevTools (Network, Elements).

1. Selector: nút tạo side chat, ô nhập, nút gửi, tin nhắn của Muse (phân biệt với tin của người dùng), thẻ video, nút tải, phần tử đăng nhập, phần tử "đang bận" (nếu có).
2. Khi bấm "+" tạo side chat, URL có đổi và duy nhất cho mỗi chat không? Nếu URL không đổi thì cần cách khác để định danh chat (ví dụ id trong DOM).
3. Muse có gửi tin nhắn trung gian trước khi trả video không? (Quyết định `text_only_grace_s`.)
4. `src` của video là URL trực tiếp, `blob:` hay `.m3u8`? URL có hết hạn hoặc cần token không?
5. Nút tải có hoạt động qua `expect_download` không, hay mở tab mới?
6. Có trường hợp một lần trả nhiều video không?

Không gửi cookie hay token cho bất kỳ ai khi chia sẻ kết quả khảo sát.

## 11. Kiểm thử và tiêu chí nghiệm thu

**Kiểm thử đơn vị** (dùng đối tượng `page` giả hoặc hàm thuần):
- Logic nhận biết hoàn tất: có video và ổn định 10 giây thì hoàn tất; chỉ chữ ổn định 10 giây thì **chưa** kết luận lỗi; chỉ chữ đến 180 giây thì `muse_khong_tra_video`; video xuất hiện sau tin trung gian thì vẫn nhận.
- `validate()`: từng điều kiện ở mục 5 (tỉ lệ, thời lượng ngoài khoảng, thiếu audio, file nhỏ).
- Ghi DB: cập nhật chỉ khi `status='dang_tao'`; gọi hai lần chỉ có một lần ghi.

**Kiểm thử tích hợp (thủ công, có Muse thật):**
1. Một job: chờ, tải, kiểm chứng, DB đúng, trạng thái `cho_duyet_video`.
2. Hai và bốn job song song: mỗi job nhận đúng video của chat mình (so khớp `chat_url`, băm file khác nhau, mở xem nội dung đúng prompt).
3. Muse trả lời chỉ bằng chữ: lỗi `muse_khong_tra_video`, không tải gì.
4. Cookie hết hạn giữa chừng: dừng toàn bộ worker và báo.
5. Cắt mạng lúc đang tải: thử lại tối đa 2 lần, không để lại `.part`.
6. Tắt ứng dụng giữa lúc `dang_tao`: khởi động lại thì job được đặt lại `cho_tao`, không có file `.part`.

**Tiêu chí nghiệm thu:**
- 10 job đơn liên tiếp: 10/10 đúng file, không nhầm.
- 4 job song song lặp lại 3 lần: 12/12 đúng chat và đúng video.
- Không có file `.part` tồn đọng sau bất kỳ kịch bản lỗi nào.
- Không có cookie hoặc token đầy đủ trong log.
