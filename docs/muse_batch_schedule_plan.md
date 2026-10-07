# Plan: giao lịch Muse theo đợt, cấu hình và áp dụng lại lịch

Nguồn: đặc tả bổ sung người dùng gửi ngày 06/10/2026 và điều chỉnh sau đó: chỉ chỉnh khung giờ, giao toàn bộ đợt bằng một lệnh. Các điều chỉnh này thay thế yêu cầu 6 lệnh riêng trong tệp đính kèm. Đây là kế hoạch triển khai; chưa thay đổi worker, dữ liệu hoặc lịch đang chạy. Tệp `dac_ta_tach_duyet_va_dang_lich.md` được tham chiếu nhưng chưa có trong workspace; khi triển khai cần đối chiếu bản đó nếu được cung cấp.

## 1. Kết quả cần đạt

- Chế độ `scheduled_muse`: mặc định mỗi 3 ngày giao tối đa 6 video đã duyệt, 2 bài/ngày, sáng 06:45–07:30 và tối 20:00–21:15, múi giờ `Asia/Ho_Chi_Minh`.
- Một đợt gửi một prompt chung chứa toàn bộ 6 video và 6 thời điểm cụ thể. Gửi trong chat điều phối lịch được lưu cố định; mỗi mục có ID/tên video, chat gốc, schedule_key, caption/hashtags và giờ đăng. Không coi việc đã gửi prompt là đã nhận lịch; kết quả vẫn xử lý riêng từng video.
- Duyệt chỉ lưu quyết định, caption/hashtags, thời điểm duyệt và đưa vào `cho_xep_lich`. Không gọi Muse, không bắt người dùng chờ browser.
- Giờ ngẫu nhiên được tạo một lần cho mỗi slot và lưu DB. FIFO theo thời điểm duyệt, dùng ID để phân xử khi bằng thời điểm. Không suy ra thứ tự duyệt từ ID video.
- Người dùng chỉ chỉnh khoảng giờ bắt đầu–kết thúc của mỗi khung. App tự chọn giờ đăng ngẫu nhiên bên trong khung; giao diện chỉ hiển thị giờ đã chọn, không có ô nhập/chỉnh giờ đăng cụ thể từng video. Khi áp dụng khung mới, chỉ chọn lại giờ cho bài đủ điều kiện xếp lại sau khi lịch cũ được giải quyết.
- Lịch đã giao được thực thi bởi Muse nếu tính năng này được kiểm chứng. App giữ trách nhiệm đối chiếu kết quả, đổi/hủy lịch, phát hiện tình trạng chưa rõ.
- App không gửi lệnh đăng ngay cho bài thuộc quyền thực thi của Muse. Không tự chuyển bài đó sang worker app khi có lỗi.

## 2. Những điểm phải sửa từ mã hiện tại

Hiện tại `publish_schedule.py` có khung cố định, gán giờ ngay khi duyệt và chuyển bài lỡ giờ; `publisher.py` chỉ gọi lệnh đăng ngay ở giờ đã chọn. Chưa có giao lịch Muse, chu kỳ theo đợt, hủy lịch ngoài app hay replan. Settings chỉ có `app/manual`, và `publish_slots` là khóa khung toàn hệ thống, chưa theo profile/thế hệ/đợt. `extract_result()` chỉ đọc kết quả `published`, không đọc receipt lên lịch/hủy/truy vấn.

Thêm nhánh lịch riêng; giữ chế độ app như đường lui có kiểm soát. Đối với `scheduled_muse`, ngừng cả đăng ngay lẫn tự giải phóng/xếp lại lịch từ việc chỉ thấy thời điểm đã qua. Một bài đã giao Muse phải được đối chiếu trước khi thay quyền thực thi.

Hai chi tiết cần bổ sung vào schema của đặc tả:

1. `UNIQUE(profile_id, version)` không đủ nếu version là phiên bản cấu hình: cấu hình không đổi nhưng cứ 3 ngày vẫn có đợt mới. Giữ version là phiên bản cấu hình và dùng `UNIQUE(profile_id, version, period_start)`, thêm khóa chống hai đợt đồng thời sở hữu cùng slot.
2. Phải có `approved_at` và journal từng lệnh, ngoài `generation`. Trạng thái alone không phân biệt được chưa gửi với đã gửi nhưng app tắt trước khi ghi phản hồi.

## 3. Migration v3 và trạng thái

Triển khai migration có version thật, tăng `PRAGMA user_version` từ 2 lên 3. Migration chạy transaction và được kiểm tra toàn vẹn trước commit. Dựng lại các bảng cần enum/CHECK, bảo toàn PK, FK, dữ liệu, sequence; chạy `foreign_key_check` và kiểm tra số dòng. Không đánh dấu lịch cũ là đã được Muse tiếp nhận.

- `schedule_batches`: profile, version, khoảng ngày VN, ảnh chụp cấu hình, trạng thái và liên kết đợt thay thế.
- `schedule_slots`: profile, batch, ngày VN, khung, vị trí trong khung, giờ UTC đã chọn, trạng thái `open/assigned/done/locked/retired`. Ràng buộc khung có xét nhiều vị trí nếu cấu hình cho phép nhiều bài/khung.
- `posts`: batch, generation, approved_at, scheduled_at, Muse schedule ID, số lần hủy, chủ thể thực thi và trạng thái.
- `post_schedule_history`: snapshot của từng thế hệ, kết quả accepted/cancelled/posted/never_accepted/unknown; giữ lịch sử khi áp dụng lại.
- `replan_runs`: step bền vững, các bài đã xử lý, cấu hình đích, kết quả; một run đang chạy/profile, enforce bằng partial unique index.
- Journal/outbox cho lệnh schedule/cancel/query: request ID, batch, payload bất biến, đã claim/chuẩn bị gửi/đã gửi/đã nhận, phản hồi và lỗi. Lệnh giao đợt có danh sách liên kết post/generation/schedule_key; claim toàn bộ mục trong transaction và ghi journal trước thao tác gửi. Khởi động lại chuyển các mục chưa rõ sang đối chiếu, không gửi lại toàn đợt.
- Profile có cấu hình hiện hành, draft, revision và schedule_enabled. Không để form cập nhật trực tiếp lịch có hiệu lực.

Trạng thái post gồm `cho_xep_lich`, `da_xep_gio`, `dang_len_lich`, `da_len_lich`, `dang_chua_ro`, `dang_huy`, `huy_chua_ro`, `da_huy`, `da_dang`, `loi`. Tách enum post khỏi enum video hiện đang dùng chung; cập nhật API, types, filter, badge và dashboard.

Thời gian lưu UTC ISO mili-giây có `Z`, giao diện và lệnh Muse dùng giờ VN. Không phụ thuộc timezone Windows. Khóa đối chiếu `v{video_id}:g{generation}` đi cùng ID/tên lưu Muse và chat_url; không đưa các mã này vào hình ảnh/lời đọc.

## 4. Scheduler theo đợt

1. Tính đợt từ anchor và chu kỳ N ngày, mặc định 3. Mặc định giao lúc 22:00 ngày trước ngày đầu đợt. Ngày bắt đầu đợt phải được người dùng chọn/xác nhận trong cấu hình.
2. Tạo đầy đủ slot cho đợt, chọn giờ một lần và lưu. Với mặc định sẽ có 6 slot. Nếu đổi số ngày/khung/sức chứa, số slot tính từ cấu hình.
3. Đến giờ giao, claim đợt và gán video đã duyệt theo FIFO. Chỉ dùng slot cách hiện tại ít nhất min_lead_minutes, mặc định 30. Slot đã lỡ được retired; không giao dồn các đợt quá khứ khi app bật lại.
4. Gửi một lệnh lên lịch chứa tất cả bài đã gán cho đợt. Chờ một JSON có request_id, batch_id và mảng items xác nhận riêng từng schedule_key. Cập nhật từng bài độc lập: accepted, rejected/unsupported hoặc chưa rõ. JSON thiếu một mục thì chỉ mục đó bị khóa; không coi cả đợt thành công, không gửi lại cả đợt để bù mục thiếu. Nếu không có JSON hợp lệ, toàn bộ bài có khả năng đã được nhận phải đối chiếu trước.
5. `partial` mặc định: một prompt giao số video hiện có, giữ slot thiếu ở open; video duyệt sau được top-up bằng một prompt bổ sung chỉ chứa các mục mới, có request_id mới, cùng batch_id và không lặp bài đã gửi. `wait`: chưa đủ số bài thì chưa giao, thông báo và kiểm tra lại mỗi giờ; khi đủ vẫn loại slot đã quá hạn.
6. Lưu báo cáo đợt: số slot, số video, accepted, rejected, unknown và thiếu video.
7. Sau giờ đăng + verify_after_min (15), đối chiếu kết quả theo schedule_key. Quá late_tolerance_min (60) mà chưa rõ thì cảnh báo/khóa, không đăng bù và không gán lại.

Các worker trên cùng profile bị chặn khi replan. Claim bằng UPDATE có điều kiện và transaction; mutex trong process không phải cơ chế chống trùng duy nhất.

## 5. Giao tiếp Muse và khảo sát

Tách `MuseScheduleClient` với ba thao tác schedule/cancel/query và client giả cùng interface. Tái sử dụng đăng nhập, mở đúng chat, chờ lịch sử và chờ JSON của Playwright; không tái sử dụng logic kết luận đăng ngay cho receipt lên lịch.

Schedule nhận danh sách bài và gửi một prompt tại chat điều phối. Prompt yêu cầu Muse lên lịch từng mục vào đúng giờ đã chọn, UTC+7, không đăng ngay, không tạo lại video, không thay ID hoặc chọn video khác. Yêu cầu một khối JSON dạng `{"request_id":"...","batch_id":1,"items":[{"schedule_key":"v18:g1","status":"accepted","scheduled_at":"...+07:00","schedule_id":"..."}]}`. Các mục chỉ là ví dụ cấu trúc; payload thực tế chứa đủ ID/tên, trang, link chat, caption/hashtags và cấu hình AI.

Receipt lên lịch chỉ được chấp nhận khi schedule_key, video, trang, giờ VN khớp đến phút, có schedule_id và status accepted. Rejected/unsupported là thất bại rõ ràng; timeout, JSON sai hoặc mismatch là chưa rõ. Accepted chỉ chuyển `da_len_lich`, không chuyển `da_dang`.

Đối chiếu cả request_id/batch_id và từng mục; mục trùng schedule_key, mục ngoài payload hoặc sai thế hệ không được cập nhật. Không dùng một status chung của đợt để xác nhận cả 6 bài. Receipt chỉ xác nhận phần được Muse trả đúng; một lệnh chung không có nghĩa Muse thực thi cả đợt nguyên tử.

Hủy chỉ nhắm một schedule_key/schedule_id và không xóa bài đã đăng. Xử lý riêng cancelled, already_posted, not_found, failed. Truy vấn chỉ đọc gửi trong chat chuyên dụng, không trộn vào chat video. Tất cả phản hồi gắn request ID và thế hệ để không lấy nhầm phản hồi cũ.

Việc không thấy một lịch trong danh sách không đủ để suy ra chưa từng nhận. Chỉ được giải phóng khi phản hồi khớp trang/phạm vi và danh sách được xác nhận đầy đủ hoặc có kết quả not_found/cancelled cụ thể. Truy vấn một phần, không hỗ trợ, thiếu mã đối chiếu hoặc ngoài khoảng 72 giờ thì khóa để đối chiếu riêng/thủ công.

Theo lựa chọn trước đó của người dùng, xác nhận đăng có thể dựa trên JSON Muse khớp mã và link; không bắt đăng nhập Facebook độc lập. Ảnh chụp chỉ là dữ liệu chẩn đoán, không thay receipt.

Trước khi bật tự động, khảo sát bằng tài khoản thử: lên lịch có receipt, giờ VN đúng, vẫn thực thi khi app tắt; hủy lịch đang chờ; hủy sau khi đã đăng không xóa bài; truy vấn phân biệt đúng thế hệ và liệt kê đủ; kiểm tra đổi giờ. Nếu hủy/query không đạt, UI phải nêu giới hạn, khóa bài đã giao và chỉ đổi lịch bài chưa gửi. Không cam kết hủy thành công khi Muse không xác nhận.

## 6. Cấu hình và replan

Thêm tab **Lịch đăng** theo profile: danh sách khung (thêm/xóa), sức chứa, chu kỳ 1–7 ngày, anchor, giờ giao, partial/wait, lead, cutoff, page_name, nhãn AI, thời gian đối chiếu và bật/tắt lịch. Hiển thị sức chứa tính được, ví dụ 3 ngày × 2 khung × 1 bài = 6 video.

Phần giờ đăng chỉ có giờ bắt đầu và kết thúc từng khung. Giờ cụ thể từng bài do app chọn ngẫu nhiên và chỉ đọc trên lịch/preview. Bỏ điều khiển đổi giờ cụ thể đang có ở chi tiết job khi dùng scheduled_muse. `handoff_time` là giờ app gửi đợt lệnh cho Muse, không phải giờ đăng video; hiển thị riêng để tránh nhầm.

Validate giờ, start < end, khung không chồng nhau, sức chứa nguyên dương và các khoảng an toàn. Tên trang mặc định Sách Nói - Bạn Nghe; bật nhãn AI.

Thay đổi khung/chu kỳ/anchor/giờ giao/lead/trang/AI/bật tắt tạo draft. Partial policy, cutoff và tham số đối chiếu lưu ngay; không tác động ngược lên lệnh đã gửi. Form ghi rõ lưu draft chưa đổi lịch thực tế.

Quy trình Apply gồm 7 bước có thể tiếp tục sau restart:

1. Đóng băng profile, tạo run, đợt cũ superseding. Video mới vẫn duyệt vào hàng chờ.
2. Đối chiếu các bài đã đến giờ và danh sách Muse, cập nhật bài đã đăng, phát hiện lịch mồ côi. Bài không đủ bằng chứng khóa.
3. Phân loại từng bài: đã đăng giữ; chưa gửi giải phóng DB; đã nhận còn xa thì hủy; sát cutoff mặc định 5 phút thì khóa và theo dõi; lịch gửi/hủy chưa rõ phải truy vấn trước.
4. Hủy tuần tự. Cancelled/not_found có bằng chứng mới giải phóng; already_posted chuyển đã đăng; failed/timeout khóa. Tối đa một lần thử hủy lại, chỉ sau query xác nhận lịch vẫn còn. Query sau hủy khi Muse hỗ trợ.
5. Tạo slot theo draft, giữ slot done/locked. Số bài đã đăng và bị khóa tính vào hạn mức ngày, kể cả khi giờ cũ không nằm trong khung mới. Giảm số khung không cho phép vượt hạn mức bằng việc bỏ qua bài cũ.
6. Chỉ gán lại bài đã được giải quyết, tăng generation trong transaction; gom các bài đủ điều kiện thành một prompt lịch mới với schedule_key mới. Loại bài đã đăng/bị khóa khỏi payload. Chuyển cấu hình hiện hành ở điểm commit có kiểm soát, giữ cờ đóng băng đến khi xử lý xong.
7. Báo cáo giữ/hủy/khóa/giao lại/thiếu; run done hoặc needs_attention. Bài khóa không ngăn các bài an toàn nhận lịch mới.

Lưu draft mới không tự hủy lịch. Người dùng xem preview và bấm **Áp dụng và giao lại lịch** mới bắt đầu. Preview dựa trên DB, ghi rõ kết quả có thể đổi sau đối chiếu Muse. Run đang chạy thì Apply thứ hai trả 409.

Tắt lịch chạy đối chiếu và hủy, không chỉ đổi boolean. Chế độ app là đường lui: chỉ nhận bài chưa giao hoặc đã xác nhận hủy/never_accepted. Bài khóa không được chuyển mode để vượt kiểm tra. Nếu còn bài khóa sau tắt lịch, UI báo rõ những lịch Muse có thể vẫn thực thi.

## 7. API và giao diện

Triển khai các endpoint của đặc tả: config GET/PUT, preview, apply (202/run_id), run GET, cancel-all, resolve từng bài khóa và danh sách lịch theo khoảng ngày. Run và journal được lưu DB; API apply trả ngay, worker chạy nền. Hành động thay đổi trạng thái dùng transaction và kiểm tra thế hệ hiện hành.

UI có tab cấu hình, banner draft, preview từng bài, tiến độ 7 bước và trang lịch theo đợt. Hiển thị giờ VN, trạng thái nhận/hủy, generation, lỗi và khóa. Bài khóa cho chọn đã hủy trên Muse/đã đăng kèm URL/lịch vẫn còn; mỗi lựa chọn có audit log và không được sửa ngầm bằng đổi config.

Thông báo gồm tiến độ đợt/replan, thiếu video, receipt chưa rõ và lịch mồ côi. Telegram chỉ hoạt động khi có cấu hình và gửi thành công thật; không dùng endpoint test Telegram đang giả lập làm bằng chứng đã thông báo.

## 8. Thứ tự triển khai và nghiệm thu

1. Migration v3, enum, constraints, dữ liệu cũ và journal; test rollback/restart.
2. Client Muse giả và state machine; kiểm tra bất biến trước khi nối browser thật.
3. Planner theo đợt, FIFO, capacity, partial/wait, top-up, lead và lịch ngẫu nhiên bền vững.
4. API/form cấu hình draft, preview, tiến độ; không bật giao thật ngay khi lưu form.
5. Khảo sát receipt schedule/cancel/query trên tài khoản thử, rồi adapter Playwright.
6. Replan 7 bước, resolve, pause và chuyển mode; resume từ bước và trạng thái đã lưu.
7. Test toàn luồng, build frontend, migration mẫu, kiểm tra API và UI.
8. Pilot một ngày rồi ba ngày, đổi lịch giữa đợt ít nhất 3 lần; chỉ bật scheduled_muse sau nghiệm thu.

Bộ test phải bao phủ 11 trường hợp biên trong đặc tả và ví dụ đã đăng 3/6: giữ 3 bài đã đăng, hủy thành công 2 bài để giao lại, khóa 1 bài hủy lỗi. Bổ sung JSON đợt accepted một phần, thiếu/trùng/sai mục, sai request_id; crash ngay trước/sau gửi và trước ghi receipt; query thiếu dữ liệu; top-up không lặp bài cũ; giảm hạn mức khi có bài đã đăng/khóa ngoài khung mới; slot trùng giữa nhiều đợt/config; hai worker và hai Apply đồng thời.

Test thuộc tính chạy chuỗi random gồm approve, handoff, cancel, replan, lỗi và restart: không video đã đăng nào được gán lại; tối đa một lịch hiệu lực/video; hủy xác nhận trước giao mới; không vượt sức chứa ngày; bài chưa rõ giữ slot; giờ không đổi sau restart.

Kết quả nghiệm thu thực tế phải nêu số bài nhận lịch, đăng, hủy, khóa, còn mồ côi; không dùng test giả để khẳng định Muse thực thi khi máy tắt. Nếu khảo sát không đạt, giữ app/hold và khóa các bài đã giao chưa rõ; không chuyển sang đăng trực tiếp tự động.

## Kết quả triển khai (2026-10-07)

Đã triển khai migration v3, client một prompt/đợt, receipt từng mục, planner/FIFO/top-up, journal/recovery, replan 7 bước, API và giao diện cấu hình/lịch/resolve. Giữ chế độ app cho hồ sơ cũ. Cửa sổ có sức chứa đúng một video theo yêu cầu chốt. Hướng dẫn hiện hành ở publishing_schedule.md.

105 test qua, frontend build qua; browser kiểm tra giao diện không có lỗi JavaScript; API và migration DB thật đã kiểm tra (không mất bài cũ, foreign_key_check sạch). Test có kịch bản 3 bài đã đăng / 2 giao lại / 1 khóa, lỗi ngẫu nhiên và restart. Đã tạo backup trước migration.

Chưa khảo sát/pilot lệnh schedule/cancel/query thật trên Muse, chưa xác nhận đăng khi máy tắt. Bản mới không tự giao/hủy lịch thật khi cài đặt. Chỉ kích hoạt bằng lựa chọn chế độ, xem trước và áp dụng của người dùng.
