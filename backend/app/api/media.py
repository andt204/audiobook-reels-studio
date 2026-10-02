from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from backend.app.db import Repository, get_repo

router = APIRouter(tags=["media"])

@router.get("/videos/{video_id}")
async def get_video_stream(video_id: int, repo: Repository = Depends(get_repo)):
    """
    Stream file MP4 của video với hỗ trợ Range header (HTTP 206) để tua video mượt mà.
    Nếu video đã bị dọn dẹp (path_video IS NULL hoặc tệp không tồn tại), trả về HTTP 410 Gone.
    """
    video = await repo.get_video_with_details(video_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy video #{video_id}",
        )

    file_path_str = video.get("path_video")
    if not file_path_str:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Tệp video đã được tự động dọn dẹp để tiết kiệm dung lượng lưu trữ.",
        )

    file_path = Path(file_path_str)
    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Tệp video không còn tồn tại trên ổ đĩa lưu trữ.",
        )

    return FileResponse(
        path=str(file_path),
        media_type="video/mp4",
        filename=f"reel_{video_id}.mp4",
    )

@router.get("/screenshots/{post_id}")
async def get_post_screenshot(post_id: int, repo: Repository = Depends(get_repo)):
    """Trả về hình ảnh chụp màn hình bài đăng mạng xã hội."""
    post = await repo.get_post_by_id(post_id)
    if not post or not post.get("screenshot_path"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy ảnh chụp màn hình",
        )

    path = Path(post["screenshot_path"])
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tệp ảnh chụp màn hình không tồn tại trên ổ đĩa",
        )

    return FileResponse(path=str(path), media_type="image/png")
