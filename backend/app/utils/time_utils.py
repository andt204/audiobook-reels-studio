"""
Time utilities for ISO 8601 UTC with milliseconds and Vietnam timezone boundary calculations.
"""

from datetime import datetime, timezone, timedelta
import zoneinfo

try:
    VN_TZ = zoneinfo.ZoneInfo("Asia/Ho_Chi_Minh")
except Exception:
    # Vietnam is fixed UTC+7 with no Daylight Saving Time
    VN_TZ = timezone(timedelta(hours=7))

def now_utc_iso() -> str:
    """
    Trả về timestamp UTC theo chuẩn ISO 8601 có mili-giây và hậu tố 'Z'.
    Ví dụ: '2026-10-02T04:15:00.123Z'
    """
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

def get_vn_today_utc_range() -> tuple[str, str]:
    """
    Trả về khoảng thời gian nửa mở [start_utc, next_day_start_utc) của ngày hôm nay theo giờ Việt Nam (UTC+7).
    Phục vụ cho các truy vấn SQL 'đã đăng hôm nay' hoặc 'thống kê hôm nay'.
    """
    now_vn = datetime.now(VN_TZ)
    start_vn = now_vn.replace(hour=0, minute=0, second=0, microsecond=0)
    next_day_vn = start_vn + timedelta(days=1)

    start_utc = start_vn.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    next_day_utc = next_day_vn.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    return start_utc, next_day_utc

def get_cleanup_cutoff_utc(days: int) -> str:
    """
    Trả về timestamp mốc (cutoff) trước N ngày theo giờ UTC.
    Bất kỳ bài đăng nào có posted_at < cutoff sẽ đủ điều kiện xem xét dọn dẹp file MP4.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    return cutoff.isoformat(timespec="milliseconds").replace("+00:00", "Z")

def format_utc_to_vn_time(iso_str: str, with_seconds: bool = True) -> str:
    """
    Chuyển chuỗi ISO 8601 UTC sang giờ Việt Nam (UTC+7).
    Ví dụ: '2026-10-02T07:02:37.408Z' -> '14:02:37' (hoặc '14:02')
    """
    if not iso_str:
        return ""
    try:
        clean_str = iso_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean_str)
        dt_vn = dt.astimezone(VN_TZ)
        return dt_vn.strftime("%H:%M:%S" if with_seconds else "%H:%M")
    except Exception:
        return iso_str[11:19] if with_seconds else iso_str[11:16]

def format_utc_to_vn_datetime(iso_str: str) -> str:
    """
    Chuyển chuỗi ISO 8601 UTC sang ngày giờ Việt Nam DD/MM/YYYY HH:MM:SS.
    Ví dụ: '2026-10-02T07:02:37.408Z' -> '02/10/2026 14:02:37'
    """
    if not iso_str:
        return ""
    try:
        clean_str = iso_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean_str)
        dt_vn = dt.astimezone(VN_TZ)
        return dt_vn.strftime("%d/%m/%Y %H:%M:%S")
    except Exception:
        return iso_str
