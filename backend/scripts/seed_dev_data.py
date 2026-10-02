"""
Database seed script for local development.
Seeds 2 profiles, 3 ideas, 1 video ready for review with sample MP4, and sample jobs with logs.
Run via: py backend/scripts/seed_dev_data.py
"""

import asyncio
import json
import sys
from pathlib import Path

# Thêm đường dẫn project vào sys.path để import đúng
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(project_root))
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


from backend.app.config import VIDEOS_DIR, ensure_data_dirs
from backend.app.db import init_db, get_db_repo
from backend.app.utils.time_utils import now_utc_iso

async def seed():
    print("🚀 Bắt đầu khởi tạo và nạp dữ liệu mẫu sạch cho môi trường phát triển...")
    ensure_data_dirs()
    await init_db()

    async with get_db_repo() as repo:
        now = now_utc_iso()

        # 1. Seed Profiles
        print("-> Nạp hồ sơ kênh (Profiles)...")
        profiles = await repo.list_profiles()
        if not profiles:
            p1 = await repo.create_profile({
                "name": "Tủ Sách Tri Thức (Kênh chính)",
                "chu_de_co_dinh": "Sách kinh điển, phát triển bản thân, tư duy tối giản, tài chính cá nhân",
                "boi_canh": "Không gian làm việc tối giản, ánh sáng tự nhiên ấm áp, sách giấy cổ điển, tách trà, màu sắc cinematic trầm tĩnh, phong cách Studio Ghibli kết hợp Scandinavian.",
                "giong_van": "Trầm ấm, chiêm nghiệm, thuyết phục và truyền cảm hứng",
                "prompt_mau": "Bạn là biên kịch video ngắn chuyên nghiệp cho Tủ Sách Tri Thức.\nHãy viết một kịch bản 9:16 hấp dẫn về cuốn sách thuộc chủ đề {topic}.\n- Cốt lõi thông điệp: {message}\n- Diễn biến 4 phân cảnh visual: {outline}\n- Câu chốt truyền cảm hứng: {closing_line}\n- Tránh lặp lại các chủ đề: {used_topics}\n- Từ khóa ưu tiên: {keywords}",
                "tu_khoa": ["TriếtLýSống", "TâmLýHọc", "KỷLuật", "TựDoTàiChính", "ĐọcSáchMỗiNgày"],
                "so_tu_min": 12,
                "so_tu_max": 15,
                "han_muc_ngay": 5,
                "active": True,
            })
            p2 = await repo.create_profile({
                "name": "Tâm Lý Học Ứng Dụng",
                "chu_de_co_dinh": "Giải mã hành vi con người qua các nghiên cứu tâm lý kinh điển và thí nghiệm xã hội.",
                "boi_canh": "Phòng làm việc tối giản, góc đọc sách học thuật hiện đại, tone màu lạnh, đồ họa tri thức sắc sảo.",
                "giong_van": "Khoa học, sắc bén, kích thích tò mò",
                "prompt_mau": "Kịch bản tâm lý 9:16 về chủ đề {topic}.\nThông điệp: {message}\nDiễn biến 4 cảnh: {outline}\nCâu chốt: {closing_line}\nChủ đề đã dùng: {used_topics}\nTừ khóa: {keywords}",
                "tu_khoa": ["TâmLýHọc", "HànhVi", "KhoaHọcNãoBộ", "PhátTriểnTưDuy"],
                "so_tu_min": 12,
                "so_tu_max": 15,
                "han_muc_ngay": 3,
                "active": True,
            })
            p1_id = p1["id"]
            p2_id = p2["id"]
        else:
            p1_id = profiles[0]["id"]
            p2_id = profiles[1]["id"] if len(profiles) > 1 else p1_id

        # 2. Seed Ideas
        print("-> Nạp kịch bản ý tưởng (Ideas)...")
        ideas, total_ideas = await repo.list_ideas(status="cho_duyet", page=1, page_size=10)
        if total_ideas == 0:
            await repo.create_idea({
                "profile_id": p1_id,
                "chu_de": "Tâm lý học về tiền: Tại sao người giàu lại giản dị?",
                "the_loai": "TÂM LÝ HỌC TÀI CHÍNH",
                "thong_diep": "Sự giàu có thực sự là những gì bạn không nhìn thấy - tự do tài chính quan trọng hơn vẻ hào nhoáng bề ngoài.",
                "dien_bien": [
                    "Người đàn ông lái xe bình dân bước vào quán cà phê cổ điển, ánh sáng ấm áp.",
                    "Sự đối lập với những người mua sắm phô trương vì áp lực ánh nhìn xã hội.",
                    "Đồ thị nhỏ minh họa lãi kép và sự an tâm trong tâm trí khi có quỹ dự phòng.",
                    "Cuốn sách mở ra cùng tách trà thơm, chữ 'Tự do' nổi bật trên trang giấy."
                ],
                "cau_chot": "Tiền bạc mang lại giá trị lớn nhất khi nó cho bạn quyền tự quyết định thời gian của đời mình.",
                "sach_tham_khao": "The Psychology of Money (Morgan Housel)",
                "status": "cho_duyet",
            })
            await repo.create_idea({
                "profile_id": p1_id,
                "chu_de": "Hiệu ứng Dunning-Kruger: Càng biết ít càng tưởng mình giỏi",
                "the_loai": "PHÁT TRIỂN BẢN THÂN",
                "thong_diep": "Sự tự tin mù quáng là rào cản lớn nhất của trí tuệ thực thụ. Khiêm tốn mở ra cánh cửa học hỏi.",
                "dien_bien": [
                    "Hình ảnh ngọn núi 'Đỉnh cao ngốc nghếch' khi mới học 1 ngày.",
                    "Cú trượt dài vào thung lũng tuyệt vọng khi nhận ra biển kiến thức.",
                    "Sự khiêm tốn của các học giả vĩ đại trong thư viện cổ kính.",
                    "Hành động: Tự hỏi 'Điều gì mình chưa biết?' mỗi sáng."
                ],
                "cau_chot": "Kẻ dại dột tự cho mình là khôn ngoan, nhưng người khôn ngoan biết mình dại dột.",
                "sach_tham_khao": "Think Again (Adam Grant)",
                "status": "cho_duyet",
            })
            await repo.create_idea({
                "profile_id": p2_id,
                "chu_de": "Nghệ thuật tập trung sâu (Deep Work): 90 phút thay đổi sự nghiệp",
                "the_loai": "HIỆU SUẤT CÔNG VIỆC",
                "thong_diep": "Khả năng làm việc không gián đoạn là siêu năng lực hiếm có trong thế giới số.",
                "dien_bien": [
                    "Điện thoại liên tục rung thông báo đẩy, ánh mắt mệt mỏi.",
                    "Hành động tắt Wi-Fi, đặt đồng hồ Pomodoro cơ học điểm 90 phút.",
                    "Bàn làm việc gọn gàng, dòng chảy suy nghĩ tập trung cao độ.",
                    "Thành quả công việc hoàn thành với chất lượng vượt trội."
                ],
                "cau_chot": "Ai kiểm soát được sự chú ý của mình, người đó kiểm soát được cả tương lai.",
                "sach_tham_khao": "Deep Work (Cal Newport)",
                "status": "cho_duyet",
            })

        # 3. Seed Video cho_duyet_video kèm file mẫu
        print("-> Nạp video chờ duyệt (Videos)...")
        videos, total_videos = await repo.list_videos(status="cho_duyet_video", page=1, page_size=10)
        if total_videos == 0:
            sample_mp4 = VIDEOS_DIR / "sample_reel.mp4"
            if not sample_mp4.exists():
                sample_mp4.write_bytes(b"\x00" * 4096)

            # Tạo idea đã duyệt cho video này
            approved_idea = await repo.create_idea({
                "profile_id": p1_id,
                "chu_de": "Nghệ thuật tối giản: Bớt đi để có nhiều hơn",
                "the_loai": "LỐI SỐNG TỐI GIẢN",
                "thong_diep": "Bớt đi những thứ không cần thiết để tạo không gian cho những gì thực sự có ý nghĩa.",
                "dien_bien": ["Cảnh 1", "Cảnh 2", "Cảnh 3", "Cảnh 4"],
                "cau_chot": "Sống sâu hơn, bớt vội vã hơn.",
                "sach_tham_khao": "Goodbye, Things (Fumio Sasaki)",
                "status": "da_duyet",
            })

            cursor = await repo.conn.execute(
                """
                INSERT INTO videos (
                    idea_id, profile_id, status, phan_doan, caption, hashtags,
                    path_video, duration_sec, resolution, fps, file_size_bytes,
                    started_at, finished_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    approved_idea["id"],
                    p1_id,
                    "cho_duyet_video",
                    json.dumps([
                        {"segment_index": 1, "time_range": "0:00 - 0:05", "animation": "Phòng làm việc tối giản, tách trà ấm.", "loi_thoai": "Bạn có bao giờ cảm thấy kiệt sức ngay cả khi không làm gì cả?", "word_count": 14},
                        {"segment_index": 2, "time_range": "0:05 - 0:10", "animation": "Bàn chất đầy đồ, dọn dẹp vào hộp carton.", "loi_thoai": "Đó là vì căn phòng và tâm trí của bạn chứa quá nhiều thứ dư thừa.", "word_count": 15},
                        {"segment_index": 3, "time_range": "0:10 - 0:15", "animation": "Cuốn sách mở trên bàn, chữ Tối giản hiện rõ.", "loi_thoai": "Mỗi món đồ bạn mua không chỉ tốn tiền, mà nó còn lấy đi năng lượng chăm sóc.", "word_count": 15},
                        {"segment_index": 4, "time_range": "0:15 - 0:20", "animation": "Nụ cười nhẹ nhõm, ánh sáng chiều ấm áp.", "loi_thoai": "Hãy buông bỏ để nhường chỗ cho sự an yên đích thực trong tâm hồn bạn nhé.", "word_count": 15}
                    ]),
                    "Đôi khi buông bỏ một vài thói quen vụn vặt lại là cách nhanh nhất để lấy lại tự do cho bản thân... 🌿 Đọc chậm lại, sống sâu hơn.",
                    json.dumps(["SachNoi", "ToiGian", "TriThuc", "PhatTrienBanThan", "ReelsVietnam"]),
                    str(sample_mp4),
                    20.0,
                    "1080x1920",
                    60,
                    25690112,
                    now,
                    now,
                    now,
                    now,
                ),
            )
            vid_id = cursor.lastrowid
            await repo.log_event(
                event_type="render_complete",
                level="info",
                message=f"Muse AI kết xuất hoàn tất video #{vid_id} -> Chuyển sang chờ duyệt",
                ref_type="video",
                ref_id=vid_id,
            )

        # 4. Seed Log Events
        print("-> Nạp sự kiện hệ thống (Events)...")
        await repo.log_event(
            event_type="startup",
            level="success",
            message="Khởi động hệ thống Audiobook Reels Studio thành công",
            ref_type="system",
        )
        await repo.log_event(
            event_type="cookie_status",
            level="info",
            message="Phiên đăng nhập Muse AI hoạt động bình thường",
            ref_type="system",
        )

        print("✅ Hoàn tất nạp dữ liệu mẫu! Hệ thống sẵn sàng hoạt động.")

if __name__ == "__main__":
    asyncio.run(seed())
