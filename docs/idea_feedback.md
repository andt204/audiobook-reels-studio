# Góp ý từ chối và sinh ý tưởng

Khi từ chối, app giữ nguyên comment trong ideas.ly_do_tu_choi. Lần bấm Tạo ý tưởng tiếp theo tự lấy tối đa 5 ý tưởng bị từ chối có góp ý của đúng hồ sơ, mới nhất trước. Kèm chủ đề, thông điệp, diễn biến, câu chốt và nguồn sách cũ để Gemini hiểu góp ý đang nói về phần nào.

Prompt yêu cầu áp dụng góp ý có liên quan, ưu tiên góp ý mới khi mâu thuẫn, phân biệt lỗi riêng của ý tưởng với sở thích chung, và viết ý tưởng mới thay vì chỉ đổi tiêu đề. Schema JSON, bốn cảnh và quy tắc nguồn sách vẫn giữ nguyên. Đầu ra không chứa comment hay phần tự đánh giá. Danh sách chủ đề tránh lặp hoạt động như trước.

Không gọi thêm Gemini để tổng hợp góp ý; lịch sử được đưa trực tiếp vào cùng lần gọi sinh ý tưởng, kể cả retry/fallback. Mỗi comment tối đa 1.000 ký tự trong prompt; ngữ cảnh cũ cũng được giới hạn độ dài. Comment đầy đủ vẫn lưu DB. Không trộn lịch sử giữa các hồ sơ; góp ý được giữ sau restart.

Từ chối không tự sinh lại. Bấm Tạo ý tưởng để tạo bản mới; nếu hồ sơ bị tạm dừng vì chuỗi từ chối, mở lại hồ sơ trước. Event idea_generated ghi số góp ý đã đưa vào prompt.

Đây là hướng dẫn bằng ngữ cảnh mỗi lần gọi, không phải fine-tune hoặc bộ nhớ tự học của Gemini. Không bảo đảm mô hình luôn làm đúng mọi góp ý; vẫn cần duyệt nội dung.
