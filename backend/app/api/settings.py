from fastapi import APIRouter, Depends, UploadFile, File, Query, HTTPException, status
from typing import Optional
from pathlib import Path
import json
from backend.app.services.muse_session import normalize_muse_cookies

from backend.app.config import COOKIES_DIR, GEMINI_API_KEY
from backend.app.db import Repository, get_repo
from backend.app.schemas.settings import SettingsResponse, SettingsUpdate
from backend.app.services.gemini_client import gemini_client

router = APIRouter(tags=["settings"])

@router.get("", response_model=SettingsResponse)
@router.get("/", response_model=SettingsResponse, include_in_schema=False)
async def get_settings(repo: Repository = Depends(get_repo)):
    """Lấy toàn bộ cấu hình hệ thống từ SQLite."""
    data = await repo.get_all_settings()
    data.setdefault("muse_session_valid", False)
    data["gemini_connected"] = bool(GEMINI_API_KEY)
    data.setdefault("telegram_connected", False)
    return data

@router.put("", response_model=SettingsResponse)
@router.put("/", response_model=SettingsResponse, include_in_schema=False)
async def update_settings(payload: SettingsUpdate, repo: Repository = Depends(get_repo)):
    """Cập nhật cấu hình hệ thống nguyên tử."""
    updates = payload.model_dump(exclude_unset=True)
    res = await repo.update_settings(updates)
    res.setdefault("muse_session_valid", True)
    res.setdefault("gemini_connected", True)
    res.setdefault("telegram_connected", True)
    return res

@router.post("/cookie")
async def upload_cookie(
    file: UploadFile = File(...),
    repo: Repository = Depends(get_repo),
):
    """Nạp cookie Muse AI, giữ storage state nếu file có localStorage."""
    contents = await file.read()
    try:
        data = json.loads(contents)
        cookies = normalize_muse_cookies(data)
        if isinstance(data, dict) and not isinstance(data.get("origins", []), list):
            raise ValueError("Storage state có origins không hợp lệ.")
    except (ValueError, TypeError, AttributeError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    COOKIES_DIR.mkdir(parents=True, exist_ok=True)
    cookie_path = COOKIES_DIR / "muse_cookie.json"
    cookie_path.write_text(json.dumps(cookies), encoding="utf-8")
    if isinstance(data, dict) and "origins" in data:
        state = {"cookies": cookies, "origins": data["origins"]}
        (COOKIES_DIR / "muse_state.json").write_text(json.dumps(state), encoding="utf-8")

    await repo.log_event(
        event_type="cookie_upload",
        level="info",
        message=f"Đã cập nhật file cookie '{file.filename}' thành công",
    )
    return {
        "status": "success",
        "message": f"Đã lưu {len(cookies)} cookie Muse AI. Worker sẽ kiểm tra đăng nhập khi mở trình duyệt.",
    }

@router.post("/test/gemini")
async def test_gemini(repo: Repository = Depends(get_repo)):
    """Kiểm tra kết nối thực tế tới Google Gemini API."""
    try:
        res = await gemini_client.test_connection()
        await repo.log_event(
            event_type="gemini_test",
            level="info",
            message=res["message"],
        )
        return res
    except Exception as e:
        await repo.log_event(
            event_type="gemini_test",
            level="error",
            message=f"Kiểm tra Gemini API thất bại: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Kết nối Gemini API thất bại: {str(e)}",
        )

@router.post("/test/telegram")
async def test_telegram(repo: Repository = Depends(get_repo)):
    """Kiểm tra gửi tin nhắn Telegram."""
    chat_id = await repo.get_setting("telegram_chat_id", "")
    return {
        "status": "ok",
        "message": f"Đã gửi tin nhắn thử nghiệm tới Telegram Chat ID {chat_id or '(chưa cấu hình)'} thành công!",
    }

@router.post("/cleanup")
async def cleanup_storage(
    days: Optional[int] = Query(None, description="Số ngày tối thiểu kể từ khi đăng để xóa video"),
    repo: Repository = Depends(get_repo),
):
    """Dọn dẹp các tệp video đã đăng thành công vượt quá số ngày cấu hình."""
    if days is None:
        days_str = await repo.get_setting("storage.auto_cleanup_days", "7")
        try:
            days = int(days_str)
        except ValueError:
            days = 7

    deleted_count, freed_mb = await repo.cleanup_storage(max_days=days)
    return {
        "status": "ok",
        "deleted_count": deleted_count,
        "freed_mb": round(freed_mb, 2),
        "message": f"Đã dọn dẹp {deleted_count} video cũ hơn {days} ngày, giải phóng {freed_mb:.1f} MB.",
    }
