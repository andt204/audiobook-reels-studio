from datetime import datetime,timezone,timedelta
from backend.app.config import VIDEOS_DIR
from backend.app.db import get_db_repo,now_utc_iso

async def recover_muse_jobs():
    async with get_db_repo() as repo:
        pipeline=(await repo.get_all_settings())['pipeline']
        timeout=pipeline.get('video_timeout_s') or pipeline['video_timeout_min']*60
        cutoff=(datetime.now(timezone.utc)-timedelta(seconds=timeout)).isoformat(timespec='milliseconds').replace('+00:00','Z')
        await repo.conn.execute("UPDATE videos SET status='loi',error_type='muse_gui_chua_xac_nhan',error_message='Backend khởi động lại sau khi bắt đầu gửi Muse; cần kiểm tra chat, không tự gửi lại.',updated_at=? WHERE status='dang_tao' AND muse_prompt_attempted_at IS NOT NULL",(now_utc_iso(),))
        await repo.conn.execute("UPDATE videos SET status='cho_tao',started_at=NULL,updated_at=? WHERE status='dang_tao' AND started_at<? AND muse_prompt_attempted_at IS NULL",(now_utc_iso(),cutoff))
    root=VIDEOS_DIR.resolve()
    for path in VIDEOS_DIR.glob('*.part'):
        if path.resolve().parent==root:
            path.unlink(missing_ok=True)
