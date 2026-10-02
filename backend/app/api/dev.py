"""
Development & simulation router.
Mounted ONLY when APP_ENV == 'dev'.
Provides simulation endpoints so the UI can be tested without waiting for live Muse AI rendering.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pathlib import Path
import json

from backend.app.config import APP_ENV, VIDEOS_DIR
from backend.app.db import Repository, get_repo
from backend.app.exceptions import EntityNotFoundError
from backend.app.utils.time_utils import now_utc_iso

router = APIRouter(tags=["dev"])

SAMPLE_PHAN_DOAN = [
    {
        "segment_index": 1,
        "time_range": "0:00 - 0:05",
        "animation": "Góc phòng làm việc tối giản, ánh sáng tự nhiên qua rèm cửa, tách trà khói nhẹ, màu sắc cinematic trầm tĩnh.",
        "loi_thoai": "Bạn có bao giờ cảm thấy kiệt sức ngay cả khi không làm gì cả?",
        "word_count": 14,
    },
    {
        "segment_index": 2,
        "time_range": "0:05 - 0:10",
        "animation": "Mặt bàn chất đầy đồ dùng không cần thiết, đôi tay nhẹ nhàng dọn dẹp từng món vào hộp carton.",
        "loi_thoai": "Đó là vì căn phòng và tâm trí của bạn chứa quá nhiều thứ dư thừa.",
        "word_count": 15,
    },
    {
        "segment_index": 3,
        "time_range": "0:10 - 0:15",
        "animation": "Chuyển cảnh mượt sang cuốn sách mở trên bàn gỗ mộc, dòng chữ 'Tối giản' hiện rõ.",
        "loi_thoai": "Mỗi món đồ bạn mua không chỉ tốn tiền, mà nó còn lấy đi năng lượng chăm sóc.",
        "word_count": 15,
    },
    {
        "segment_index": 4,
        "time_range": "0:15 - 0:20",
        "animation": "Nhân vật mỉm cười nhẹ nhõm, ánh sáng chiều ấm áp lan tỏa khắp gian phòng thoáng đãng.",
        "loi_thoai": "Hãy buông bỏ để nhường chỗ cho sự an yên đích thực trong tâm hồn bạn nhé.",
        "word_count": 15,
    },
]

@router.post("/simulate-render/{video_id}")
async def simulate_render(
    video_id: int,
    success: bool = Query(True, description="Giả lập render thành công hay thất bại"),
    repo: Repository = Depends(get_repo),
):
    """
    Giả lập tiến trình Muse AI kết xuất video:
    - Nếu success=True: Chuyển status -> 'cho_duyet_video', nạp 4 phân đoạn mẫu và đường dẫn MP4.
    - Nếu success=False: Chuyển status -> 'loi', error_type='RENDER_FAILED', error_message='...'.
    """
    if APP_ENV != "dev":
        raise HTTPException(status_code=403, detail="Endpoint chỉ hỗ trợ ở môi trường dev")

    video = await repo.get_video_with_details(video_id)
    if not video:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy video #{video_id}")

    now = now_utc_iso()
    mock_video_path = VIDEOS_DIR / f"video_{video_id}.mp4"
    if not mock_video_path.exists():
        mock_video_path.write_bytes(b"\x00" * 1024)

    async with repo.transaction():
        if success:
            await repo.conn.execute(
                """
                UPDATE videos
                SET status = 'cho_duyet_video',
                    phan_doan = :phan_doan,
                    caption = :caption,
                    hashtags = :hashtags,
                    path_video = :path,
                    duration_sec = 20.0,
                    resolution = '1080x1920',
                    fps = 60,
                    file_size_bytes = 25690112,
                    started_at = :now,
                    finished_at = :now,
                    error_type = NULL,
                    error_message = NULL,
                    updated_at = :now
                WHERE id = :id
                """,
                {
                    "id": video_id,
                    "phan_doan": json.dumps(SAMPLE_PHAN_DOAN),
                    "caption": "Đôi khi buông bỏ những thứ vụn vặt lại là cách nhanh nhất để tìm lại sự tự do trong tâm trí... 🌿",
                    "hashtags": json.dumps(["SachHay", "PhatTrienBanThan", "ReelsTriThuc"]),
                    "path": str(mock_video_path),
                    "now": now,
                },
            )
            await repo.log_event(
                event_type="dev_simulate",
                level="info",
                message=f"[DEV] Giả lập render hoàn tất cho video #{video_id} -> Chuyển sang 'cho_duyet_video'",
                ref_type="video",
                ref_id=video_id,
            )
        else:
            await repo.conn.execute(
                """
                UPDATE videos
                SET status = 'loi',
                    error_type = 'RENDER_FAILED',
                    error_message = 'Lỗi kết nối máy chủ kết xuất Muse AI: Session timeout.',
                    updated_at = :now
                WHERE id = :id
                """,
                {
                    "id": video_id,
                    "now": now,
                },
            )
            await repo.log_event(
                event_type="dev_simulate",
                level="error",
                message=f"[DEV] Giả lập render thất bại cho video #{video_id} -> Chuyển sang 'loi'",
                ref_type="video",
                ref_id=video_id,
            )

    updated = await repo.get_video_with_details(video_id)
    return {"status": "success", "message": "Giả lập kết xuất video hoàn tất", "video": updated}
