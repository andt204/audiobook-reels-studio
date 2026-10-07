"""
Database layer for Audiobook Reels Studio.
Provides connection management with PRAGMAs, user_version migrations, and the central Repository class.
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncGenerator, Dict, Any, List, Optional, Tuple
import hashlib
import json
import os
import re
import shutil
import aiosqlite

from backend.app.config import DB_PATH, ensure_data_dirs, APP_ENV, VIDEOS_DIR
from backend.app.exceptions import EntityNotFoundError, InvalidStateTransitionError
from backend.app.utils.time_utils import (
    now_utc_iso,
    get_vn_today_utc_range,
    get_cleanup_cutoff_utc,
    format_utc_to_vn_time,
)

TARGET_SCHEMA_VERSION = 3

SCHEMA_SQL = """
-- 1. profiles: Hồ sơ kênh & Prompt template
CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    chu_de_co_dinh TEXT NOT NULL DEFAULT '',
    boi_canh TEXT NOT NULL DEFAULT '',
    giong_van TEXT NOT NULL DEFAULT '',
    prompt_mau TEXT NOT NULL DEFAULT '',
    tu_khoa TEXT DEFAULT '[]',
    so_tu_min INTEGER DEFAULT 12,
    so_tu_max INTEGER DEFAULT 15,
    han_muc_ngay INTEGER DEFAULT 5,
    active INTEGER DEFAULT 1,
    reject_streak INTEGER DEFAULT 0,
    is_paused INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 2. ideas: Kịch bản ý tưởng Reels
CREATE TABLE IF NOT EXISTS ideas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER NOT NULL,
    chu_de TEXT NOT NULL,
    the_loai TEXT DEFAULT '',
    thong_diep TEXT NOT NULL,
    dien_bien TEXT NOT NULL DEFAULT '[]',
    cau_chot TEXT NOT NULL DEFAULT '',
    sach_tham_khao TEXT,
    status TEXT NOT NULL DEFAULT 'cho_duyet' CHECK(status IN ('cho_duyet', 'da_duyet', 'tu_choi', 'bo_qua')),
    ly_do_tu_choi TEXT,
    draft_edit TEXT,
    reminded_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_ideas_profile_status ON ideas(profile_id, status);

-- 3. videos: Tiến trình tạo video từ kịch bản approved
CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    idea_id INTEGER NOT NULL,
    profile_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'cho_tao' CHECK(status IN ('cho_tao', 'dang_tao', 'cho_duyet_video', 'da_duyet', 'tu_choi_video', 'loi')),
    phan_doan TEXT DEFAULT '[]',
    caption TEXT DEFAULT '',
    hashtags TEXT DEFAULT '[]',
    path_video TEXT,
    duration_sec REAL DEFAULT 20.0,
    resolution TEXT DEFAULT '1080x1920',
    fps INTEGER DEFAULT 60,
    file_size_bytes INTEGER DEFAULT 0,
    review_note TEXT,
    full_prompt_text TEXT,
    muse_reply_text TEXT,
    muse_chat_url TEXT,
    chat_url TEXT,
    warnings_json TEXT DEFAULT '[]',
    width INTEGER,
    height INTEGER,
    source_video_url TEXT,
    regen_count INTEGER DEFAULT 0,
    started_at TEXT,
    finished_at TEXT,
    error_type TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(idea_id) REFERENCES ideas(id) ON DELETE CASCADE,
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_videos_status ON videos(status);

-- 4. posts: Lịch sử & Hàng đợi đăng bài Reels (Quan hệ 1-1 với videos)
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id INTEGER NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'cho_dang' CHECK(status IN ('cho_dang', 'dang_dang', 'da_dang', 'dang_chua_ro', 'loi')),
    platform_post_url TEXT,
    screenshot_path TEXT,
    idempotency_key TEXT UNIQUE NOT NULL,
    error_type TEXT,
    error_message TEXT,
    posted_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(video_id) REFERENCES videos(id) ON DELETE CASCADE
);

-- 5. events: Nhật ký hoạt động & Drawer Log
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_type TEXT,
    ref_id INTEGER,
    event_type TEXT NOT NULL,
    level TEXT NOT NULL CHECK(level IN ('info', 'warning', 'error', 'success')),
    message TEXT NOT NULL,
    details TEXT,
    is_read INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_ref ON events(ref_type, ref_id);
CREATE INDEX IF NOT EXISTS idx_events_is_read ON events(is_read);

-- 6. settings: Cấu hình hệ thống Key-Value
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- 7. used_topics: Chống trùng lặp chủ đề theo từng kênh
CREATE TABLE IF NOT EXISTS used_topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER NOT NULL,
    topic_hash TEXT NOT NULL,
    topic_normalized TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(profile_id, topic_hash),
    FOREIGN KEY(profile_id) REFERENCES profiles(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_used_topics_profile ON used_topics(profile_id, topic_hash);
"""

DEFAULT_SETTINGS = {
    "pipeline.auto_mode": "false",
    "pipeline.max_concurrent": "2",
    "pipeline.video_timeout_min": "15",
    "pipeline.action_delay_min": "2",
    "pipeline.action_delay_max": "6",
    "review.summary_remind_hours": "12",
    "review.summary_expire_days": "3",
    "review.max_reject_streak": "3",
    "review.max_video_regen": "2",
    "storage.auto_cleanup_days": "7",
    "telegram_chat_id": "",
    "pipeline_paused": "false",
}


def normalize_topic_str(topic: str) -> str:
    """Chuẩn hóa chuỗi chủ đề: viết thường, bỏ ký tự đặc biệt, rút gọn khoảng trắng."""
    t = topic.lower().strip()
    t = re.sub(r"[^\w\s]", "", t, flags=re.UNICODE)
    t = re.sub(r"\s+", " ", t)
    return t


def hash_topic(topic: str) -> str:
    """Băm SHA256 chuỗi chủ đề đã chuẩn hóa."""
    norm = normalize_topic_str(topic)
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


async def get_connection(db_path: Path | str = DB_PATH) -> aiosqlite.Connection:
    """Mở kết nối SQLite với autocommit mode và chạy 4 lệnh PRAGMA bắt buộc."""
    conn = await aiosqlite.connect(str(db_path), isolation_level=None)
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA foreign_keys = ON")
    await conn.execute("PRAGMA journal_mode = WAL")
    await conn.execute("PRAGMA busy_timeout = 5000")
    await conn.execute("PRAGMA synchronous = NORMAL")
    return conn


async def init_db(db_path: Path | str = DB_PATH) -> None:
    """
    Khởi tạo cơ sở dữ liệu và kiểm tra user_version migration.
    Nếu phát hiện DB cũ (có cột truyen_id) ở môi trường dev: tự động backup và tạo mới.
    """
    ensure_data_dirs()
    conn = await get_connection(db_path)
    try:
        cursor = await conn.execute("PRAGMA user_version")
        row = await cursor.fetchone()
        current_version = row[0] if row else 0
        if current_version > TARGET_SCHEMA_VERSION:
            raise RuntimeError('Database có phiên bản mới hơn ứng dụng; không hạ phiên bản schema.')

        if current_version == 0:
            table_check = await conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='ideas'"
            )
            has_ideas = await table_check.fetchone()
            if has_ideas:
                col_check = await conn.execute("PRAGMA table_info(ideas)")
                cols = [c[1] for c in await col_check.fetchall()]
                if "truyen_id" in cols:
                    if APP_ENV == "dev":
                        await conn.close()
                        bak_path = str(db_path) + f".bak_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        shutil.move(str(db_path), bak_path)
                        conn = await get_connection(db_path)
                    else:
                        raise RuntimeError(
                            f"Phát hiện database schema cũ tại {db_path}. Vui lòng sao lưu và nâng cấp."
                        )

            await conn.executescript(SCHEMA_SQL)
            await conn.execute("PRAGMA user_version = 2")

            # Nạp cài đặt mặc định
            for k, v in DEFAULT_SETTINGS.items():
                await conn.execute(
                    "INSERT OR IGNORE INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
                    (k, v, now_utc_iso()),
                )
        # Additive migration preserves existing content and supports v1 databases.
        columns = await conn.execute('PRAGMA table_info(videos)')
        names = {column[1] for column in await columns.fetchall()}
        new_columns = {'muse_reply_text':'TEXT', 'muse_chat_url':'TEXT',
                       'chat_url':'TEXT', 'warnings_json':"TEXT DEFAULT '[]'",
                       'width':'INTEGER', 'height':'INTEGER', 'source_video_url':'TEXT',
                       'gemini_retry_at':'TEXT', 'gemini_retry_count':'INTEGER DEFAULT 0',
                       'gemini_draft_json':'TEXT', 'muse_video_id':'TEXT', 'muse_video_name':'TEXT',
                       'muse_revision':'INTEGER DEFAULT 0', 'muse_identity_ack':'INTEGER DEFAULT 0',
                       'muse_message_id':'TEXT', 'muse_video_index':'INTEGER DEFAULT 0', 'video_sha256':'TEXT',
                       'muse_prompt_attempted_at':'TEXT'}
        for name, declaration in new_columns.items():
            if name not in names:
                await conn.execute(f'ALTER TABLE videos ADD COLUMN {name} {declaration}')
        for table, additions in {
            'profiles':{'facebook_page_target':"TEXT DEFAULT ''"},
            'posts':{'publish_requested':'INTEGER DEFAULT 0','publish_payload':'TEXT',
                     'publish_sent_at':'TEXT','publish_reply':'TEXT',
                     'scheduled_at':'TEXT','slot_key':'TEXT','window_end':'TEXT',
                     'schedule_state':"TEXT DEFAULT 'waiting'",
                     'muse_schedule_url':'TEXT','schedule_receipt_json':'TEXT'}
        }.items():
            columns=await conn.execute(f'PRAGMA table_info({table})')
            existing={column[1] for column in await columns.fetchall()}
            for name,declaration in additions.items():
                if name not in existing: await conn.execute(f'ALTER TABLE {table} ADD COLUMN {name} {declaration}')
        await conn.execute("CREATE TABLE IF NOT EXISTS publish_slots(slot_key TEXT PRIMARY KEY,post_id INTEGER NOT NULL,scheduled_at TEXT NOT NULL,window_end TEXT NOT NULL,state TEXT NOT NULL)")
        await conn.execute("UPDATE videos SET chat_url=muse_chat_url WHERE chat_url IS NULL AND muse_chat_url IS NOT NULL")
        if current_version<3:
            from backend.app.services.schedule_migration import migrate_v3
            await migrate_v3(conn)
    finally:
        await conn.close()


async def get_repo() -> AsyncGenerator["Repository", None]:
    """FastAPI Dependency Injection: mỗi HTTP request có 1 connection và 1 Repository riêng."""
    conn = await get_connection()
    try:
        yield Repository(conn)
    finally:
        await conn.close()


@asynccontextmanager
async def get_db_repo(db_path: Path | str = DB_PATH) -> AsyncGenerator["Repository", None]:
    """Context manager cho Scheduler, Background Worker hoặc Script độc lập."""
    conn = await get_connection(db_path)
    try:
        yield Repository(conn)
    finally:
        await conn.close()


class Repository:
    """
    Data Access Object tập trung cho toàn bộ hệ thống.
    Nhận kết nối aiosqlite đã được cấu hình PRAGMA.
    """

    def __init__(self, conn: aiosqlite.Connection):
        self.conn = conn

    @asynccontextmanager
    async def transaction(self):
        """Giao dịch tường minh (BEGIN IMMEDIATE / COMMIT / ROLLBACK)."""
        await self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            await self.conn.execute("COMMIT")
        except BaseException:
            await self.conn.execute("ROLLBACK")
            raise

    # -------------------------------------------------------------
    # 1. PROFILES
    # -------------------------------------------------------------
    async def list_profiles(self) -> List[Dict[str, Any]]:
        cursor = await self.conn.execute("SELECT * FROM profiles ORDER BY id ASC")
        rows = await cursor.fetchall()
        return [self._format_profile(r) for r in rows]

    async def get_profile(self, profile_id: int) -> Optional[Dict[str, Any]]:
        cursor = await self.conn.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,))
        row = await cursor.fetchone()
        return self._format_profile(row) if row else None

    async def create_profile(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = now_utc_iso()
        tu_khoa_json = json.dumps(data.get("tu_khoa", []))
        cursor = await self.conn.execute(
            """
            INSERT INTO profiles (
                name, chu_de_co_dinh, boi_canh, giong_van, prompt_mau,
                tu_khoa, so_tu_min, so_tu_max, han_muc_ngay, active,
                reject_streak, is_paused, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
            """,
            (
                data["name"],
                data.get("chu_de_co_dinh", ""),
                data.get("boi_canh", ""),
                data.get("giong_van", ""),
                data["prompt_mau"],
                tu_khoa_json,
                data.get("so_tu_min", 12),
                data.get("so_tu_max", 15),
                data.get("han_muc_ngay", 5),
                1 if data.get("active", True) else 0,
                now,
                now,
            ),
        )
        new_id = cursor.lastrowid
        await self.conn.execute("UPDATE profiles SET facebook_page_target=? WHERE id=?",(data.get("facebook_page_target", ""),new_id))
        created = await self.get_profile(new_id)
        if not created:
            raise EntityNotFoundError(f"Không thể tạo hồ sơ kênh #{new_id}")
        return created

    async def update_profile(self, profile_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        existing = await self.get_profile(profile_id)
        if not existing:
            raise EntityNotFoundError(f"Không tìm thấy hồ sơ kênh #{profile_id}")

        now = now_utc_iso()
        fields = []
        params = []

        for key in ["name", "chu_de_co_dinh", "boi_canh", "giong_van", "prompt_mau", "so_tu_min", "so_tu_max", "han_muc_ngay", "facebook_page_target"]:
            if key in data and data[key] is not None:
                fields.append(f"{key} = ?")
                params.append(data[key])

        if "tu_khoa" in data and data["tu_khoa"] is not None:
            fields.append("tu_khoa = ?")
            params.append(json.dumps(data["tu_khoa"]))

        if "active" in data and data["active"] is not None:
            fields.append("active = ?")
            params.append(1 if data["active"] else 0)

        if not fields:
            return existing

        fields.append("updated_at = ?")
        params.append(now)
        params.append(profile_id)

        query = f"UPDATE profiles SET {', '.join(fields)} WHERE id = ?"
        await self.conn.execute(query, params)
        updated = await self.get_profile(profile_id)
        assert updated is not None
        return updated

    async def duplicate_profile(self, profile_id: int) -> Dict[str, Any]:
        target = await self.get_profile(profile_id)
        if not target:
            raise EntityNotFoundError(f"Không tìm thấy hồ sơ kênh #{profile_id}")

        dup_data = dict(target)
        dup_data["name"] = f"{target['name']} (Bản sao)"
        del dup_data["id"]
        return await self.create_profile(dup_data)

    async def resume_profile(self, profile_id: int) -> Dict[str, Any]:
        target = await self.get_profile(profile_id)
        if not target:
            raise EntityNotFoundError(f"Không tìm thấy hồ sơ kênh #{profile_id}")

        now = now_utc_iso()
        await self.conn.execute(
            "UPDATE profiles SET reject_streak = 0, is_paused = 0, updated_at = ? WHERE id = ?",
            (now, profile_id),
        )
        updated = await self.get_profile(profile_id)
        assert updated is not None
        return updated

    async def delete_profile(self, profile_id: int) -> bool:
        target = await self.get_profile(profile_id)
        if not target:
            raise EntityNotFoundError(f"Không tìm thấy hồ sơ kênh #{profile_id}")

        c1 = await self.conn.execute("SELECT COUNT(*) FROM ideas WHERE profile_id = ?", (profile_id,))
        ideas_cnt = (await c1.fetchone())[0]
        c2 = await self.conn.execute("SELECT COUNT(*) FROM videos WHERE profile_id = ?", (profile_id,))
        videos_cnt = (await c2.fetchone())[0]

        if ideas_cnt > 0 or videos_cnt > 0:
            raise InvalidStateTransitionError(
                f"Không thể xóa hồ sơ kênh đang có {ideas_cnt} kịch bản và {videos_cnt} video liên kết. Vui lòng tắt kích hoạt thay vì xóa."
            )

        await self.conn.execute("DELETE FROM used_topics WHERE profile_id = ?", (profile_id,))
        await self.conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
        return True

    def _format_profile(self, row: aiosqlite.Row) -> Dict[str, Any]:
        d = dict(row)
        try:
            d["tu_khoa"] = json.loads(d["tu_khoa"]) if d.get("tu_khoa") else []
        except Exception:
            d["tu_khoa"] = []
        d["active"] = bool(d.get("active", 1))
        d["is_paused"] = bool(d.get("is_paused", 0))
        return d

    # -------------------------------------------------------------
    # 2. IDEAS & ATOMIC TRANSITIONS
    # -------------------------------------------------------------
    async def list_ideas(
        self,
        profile_id: Optional[int] = None,
        status: str = "cho_duyet",
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]:
        offset = (page - 1) * page_size
        where_clauses = ["status = :status"]
        params: Dict[str, Any] = {"status": status}

        if profile_id is not None:
            where_clauses.append("profile_id = :profile_id")
            params["profile_id"] = profile_id

        where_sql = " AND ".join(where_clauses)

        # Count total
        count_sql = f"SELECT COUNT(*) FROM ideas WHERE {where_sql}"
        cursor = await self.conn.execute(count_sql, params)
        total_row = await cursor.fetchone()
        total = total_row[0] if total_row else 0

        # Query items with JOIN profile name
        params["limit"] = page_size
        params["offset"] = offset
        items_sql = f"""
            SELECT i.*, p.name AS profile_name
            FROM ideas i
            LEFT JOIN profiles p ON i.profile_id = p.id
            WHERE {where_sql}
            ORDER BY i.created_at DESC
            LIMIT :limit OFFSET :offset
        """
        cursor = await self.conn.execute(items_sql, params)
        rows = await cursor.fetchall()
        return [self._format_idea(r) for r in rows], total

    async def get_idea(self, idea_id: int) -> Optional[Dict[str, Any]]:
        cursor = await self.conn.execute(
            """
            SELECT i.*, p.name AS profile_name
            FROM ideas i
            LEFT JOIN profiles p ON i.profile_id = p.id
            WHERE i.id = ?
            """,
            (idea_id,),
        )
        row = await cursor.fetchone()
        return self._format_idea(row) if row else None

    async def list_recent_rejection_feedback(self, profile_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        cursor=await self.conn.execute("""
            SELECT id,chu_de,thong_diep,dien_bien,cau_chot,sach_tham_khao,ly_do_tu_choi,updated_at
            FROM ideas WHERE profile_id=? AND status='tu_choi'
              AND LENGTH(TRIM(COALESCE(ly_do_tu_choi,'')))>0
            ORDER BY updated_at DESC,id DESC LIMIT ?
        """,(profile_id,min(max(limit,0),5)))
        result=[]
        for row in await cursor.fetchall():
            item=dict(row)
            try: scenes=json.loads(item['dien_bien'] or '[]')
            except (ValueError,TypeError): scenes=[]
            item['dien_bien']=[str(s)[:150] for s in scenes[:4]] if isinstance(scenes,list) else []
            for field,size in {'chu_de':200,'thong_diep':300,'cau_chot':150,'sach_tham_khao':150,'ly_do_tu_choi':1000}.items():
                item[field]=str(item[field] or '').strip()[:size]
            if item['ly_do_tu_choi']: result.append(item)
        return result

    async def create_idea(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = now_utc_iso()
        dien_bien = data.get("dien_bien", [])
        dien_bien_json = json.dumps(dien_bien) if isinstance(dien_bien, list) else str(dien_bien)

        cursor = await self.conn.execute(
            """
            INSERT INTO ideas (
                profile_id, chu_de, the_loai, thong_diep, dien_bien,
                cau_chot, sach_tham_khao, status, ly_do_tu_choi,
                draft_edit, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["profile_id"],
                data["chu_de"],
                data.get("the_loai", ""),
                data["thong_diep"],
                dien_bien_json,
                data.get("cau_chot", ""),
                data.get("sach_tham_khao"),
                data.get("status", "cho_duyet"),
                data.get("ly_do_tu_choi"),
                data.get("draft_edit"),
                now,
                now,
            ),
        )
        new_id = cursor.lastrowid
        created = await self.get_idea(new_id)
        assert created is not None
        return created

    async def update_idea(self, idea_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        existing = await self.get_idea(idea_id)
        if not existing:
            raise EntityNotFoundError(f"Không tìm thấy ý tưởng #{idea_id}")

        now = now_utc_iso()
        fields = []
        params = []

        for key in ["chu_de", "the_loai", "thong_diep", "cau_chot", "sach_tham_khao"]:
            if key in data and data[key] is not None:
                fields.append(f"{key} = ?")
                params.append(data[key])

        if "draft_edit" in data and data["draft_edit"] is not None:
            fields.append("draft_edit = ?")
            params.append(
                json.dumps(data["draft_edit"]) if isinstance(data["draft_edit"], (dict, list)) else str(data["draft_edit"])
            )

        if "dien_bien" in data and data["dien_bien"] is not None:
            fields.append("dien_bien = ?")
            params.append(
                json.dumps(data["dien_bien"]) if isinstance(data["dien_bien"], list) else str(data["dien_bien"])
            )

        if not fields:
            return existing

        fields.append("updated_at = ?")
        params.append(now)
        params.append(idea_id)

        query = f"UPDATE ideas SET {', '.join(fields)} WHERE id = ?"
        await self.conn.execute(query, params)
        updated = await self.get_idea(idea_id)
        assert updated is not None
        return updated

    async def atomic_approve_idea(
        self, idea_id: int, edits: Optional[Dict[str, Any]] = None
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Duyệt ý tưởng nguyên tử:
        1. Kiểm tra trạng thái = 'cho_duyet'.
        2. Áp dụng edits (nếu có) vào chu_de, thong_diep, dien_bien, cau_chot.
        3. Cập nhật status -> 'da_duyet'.
        4. Ghi nhận used_topics cho profile theo chu_de cuối cùng.
        5. Tạo bản ghi video trạng thái 'cho_tao'.
        6. Reset reject_streak của profile về 0.
        7. Ghi log event.
        """
        idea = await self.get_idea(idea_id)
        if not idea:
            raise EntityNotFoundError(f"Không tìm thấy ý tưởng #{idea_id}")
        if idea["status"] != "cho_duyet":
            raise InvalidStateTransitionError(
                f"Ý tưởng #{idea_id} đang ở trạng thái '{idea['status']}', không thể duyệt"
            )

        edits = edits or {}
        final_topic = edits.get("topic") or edits.get("chu_de") or idea["chu_de"]
        final_message = edits.get("message") or edits.get("thong_diep") or idea["thong_diep"]

        raw_outline = edits.get("outline") or edits.get("dien_bien") or idea["dien_bien"]
        final_outline = json.dumps(raw_outline) if isinstance(raw_outline, list) else str(raw_outline)

        final_closing = edits.get("closing_line") or edits.get("cau_chot") or idea["cau_chot"]
        now = now_utc_iso()

        async with self.transaction():
            cursor = await self.conn.execute(
                """
                UPDATE ideas 
                SET status = 'da_duyet',
                    chu_de = :topic,
                    thong_diep = :message,
                    dien_bien = :outline,
                    cau_chot = :closing,
                    updated_at = :now
                WHERE id = :id AND status = 'cho_duyet'
                """,
                {
                    "id": idea_id,
                    "topic": final_topic,
                    "message": final_message,
                    "outline": final_outline,
                    "closing": final_closing,
                    "now": now,
                },
            )
            if cursor.rowcount == 0:
                raise InvalidStateTransitionError("Ý tưởng đã được xử lý bởi tác vụ khác")

            profile_id = idea["profile_id"]

            # 4. Ghi nhận used_topics
            await self.add_used_topic(profile_id, final_topic)

            # 5. Tạo video record
            video_cursor = await self.conn.execute(
                """
                INSERT INTO videos (
                    idea_id, profile_id, status, created_at, updated_at
                ) VALUES (:idea_id, :profile_id, 'cho_tao', :now, :now)
                """,
                {"idea_id": idea_id, "profile_id": profile_id, "now": now},
            )
            video_id = video_cursor.lastrowid

            # 6. Reset reject_streak = 0
            await self.conn.execute(
                "UPDATE profiles SET reject_streak = 0, updated_at = :now WHERE id = :id",
                {"id": profile_id, "now": now},
            )

            # 7. Log event
            await self.log_event(
                event_type="approve",
                level="info",
                message=f"Duyệt ý tưởng #{idea_id}: '{final_topic}'",
                ref_type="idea",
                ref_id=idea_id,
            )

        updated_idea = await self.get_idea(idea_id)
        created_video = await self.get_video_with_details(video_id)
        assert updated_idea is not None and created_video is not None
        return updated_idea, created_video

    async def atomic_reject_idea(
        self, idea_id: int, reason: Optional[str] = None, max_streak: int = 3
    ) -> Tuple[Dict[str, Any], int, bool]:
        """
        Từ chối ý tưởng nguyên tử:
        1. Kiểm tra trạng thái = 'cho_duyet'.
        2. Cập nhật status -> 'tu_choi', ghi nhận ly_do_tu_choi.
        3. Ghi nhận used_topics (để không sinh lại chủ đề vừa từ chối).
        4. Tăng reject_streak của profile. Nếu >= max_streak -> is_paused = 1.
        5. Log event.
        """
        idea = await self.get_idea(idea_id)
        if not idea:
            raise EntityNotFoundError(f"Không tìm thấy ý tưởng #{idea_id}")
        if idea["status"] != "cho_duyet":
            raise InvalidStateTransitionError(
                f"Ý tưởng #{idea_id} đang ở trạng thái '{idea['status']}', không thể từ chối"
            )

        now = now_utc_iso()
        profile_id = idea["profile_id"]

        async with self.transaction():
            cursor = await self.conn.execute(
                """
                UPDATE ideas
                SET status = 'tu_choi',
                    ly_do_tu_choi = :reason,
                    updated_at = :now
                WHERE id = :id AND status = 'cho_duyet'
                """,
                {"id": idea_id, "reason": reason or "", "now": now},
            )
            if cursor.rowcount == 0:
                raise InvalidStateTransitionError("Ý tưởng đã được xử lý bởi tác vụ khác")

            # Ghi nhận topic để không lặp lại
            await self.add_used_topic(profile_id, idea["chu_de"])

            # Tăng reject_streak của profile
            prof_cursor = await self.conn.execute(
                "SELECT reject_streak FROM profiles WHERE id = ?", (profile_id,)
            )
            prof_row = await prof_cursor.fetchone()
            new_streak = (prof_row[0] if prof_row else 0) + 1
            is_paused = 1 if new_streak >= max_streak else 0

            await self.conn.execute(
                """
                UPDATE profiles
                SET reject_streak = :streak,
                    is_paused = :is_paused,
                    updated_at = :now
                WHERE id = :id
                """,
                {"streak": new_streak, "is_paused": is_paused, "now": now, "id": profile_id},
            )

            await self.log_event(
                event_type="reject",
                level="warning",
                message=f"Từ chối ý tưởng #{idea_id}: '{idea['chu_de']}' (Streak: {new_streak})",
                ref_type="idea",
                ref_id=idea_id,
                details=reason,
            )

        updated_idea = await self.get_idea(idea_id)
        assert updated_idea is not None
        return updated_idea, new_streak, bool(is_paused)

    def _format_idea(self, row: aiosqlite.Row) -> Dict[str, Any]:
        d = dict(row)
        try:
            d["dien_bien"] = json.loads(d["dien_bien"]) if d.get("dien_bien") else []
        except Exception:
            d["dien_bien"] = []
        try:
            d["draft_edit"] = json.loads(d["draft_edit"]) if d.get("draft_edit") else None
        except Exception:
            d["draft_edit"] = None
        return d

    # -------------------------------------------------------------
    # 3. VIDEOS & REVIEWS & STREAMING
    # -------------------------------------------------------------
    async def list_videos(
        self,
        profile_id: Optional[int] = None,
        status: Optional[str] = "cho_duyet_video",
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]:
        offset = (page - 1) * page_size
        where_clauses = []
        params: Dict[str, Any] = {}

        if status:
            where_clauses.append("v.status = :status")
            params["status"] = status

        if profile_id is not None:
            where_clauses.append("v.profile_id = :profile_id")
            params["profile_id"] = profile_id

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        count_sql = f"SELECT COUNT(*) FROM videos v {where_sql}"
        cursor = await self.conn.execute(count_sql, params)
        total_row = await cursor.fetchone()
        total = total_row[0] if total_row else 0

        params["limit"] = page_size
        params["offset"] = offset
        items_sql = f"""
            SELECT v.*, i.chu_de AS topic, p.name AS profile_name
            FROM videos v
            INNER JOIN ideas i ON v.idea_id = i.id
            INNER JOIN profiles p ON v.profile_id = p.id
            {where_sql}
            ORDER BY v.created_at DESC
            LIMIT :limit OFFSET :offset
        """
        cursor = await self.conn.execute(items_sql, params)
        rows = await cursor.fetchall()
        return [self._format_video(r) for r in rows], total

    async def get_video_with_details(self, video_id: int) -> Optional[Dict[str, Any]]:
        cursor = await self.conn.execute(
            """
            SELECT v.*, i.chu_de AS topic, p.name AS profile_name
            FROM videos v
            INNER JOIN ideas i ON v.idea_id = i.id
            INNER JOIN profiles p ON v.profile_id = p.id
            WHERE v.id = ?
            """,
            (video_id,),
        )
        row = await cursor.fetchone()
        return self._format_video(row) if row else None

    async def update_video(self, video_id: int, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Cập nhật các trường dữ liệu của video."""
        video = await self.get_video_with_details(video_id)
        if not video:
            raise EntityNotFoundError(f"Không tìm thấy video #{video_id}")

        allowed = {
            "status", "phan_doan", "caption", "hashtags", "path_video",
            "duration_sec", "resolution", "fps", "file_size_bytes",
            "review_note", "full_prompt_text", "gemini_draft_json", "started_at", "finished_at",
            "error_type", "error_message", "muse_reply_text", "muse_chat_url"
        }
        filtered = {k: v for k, v in updates.items() if k in allowed}
        if not filtered:
            return video

        filtered["updated_at"] = now_utc_iso()
        set_clauses = [f"{k} = :{k}" for k in filtered.keys()]
        filtered["id"] = video_id

        await self.conn.execute(
            f"UPDATE videos SET {', '.join(set_clauses)} WHERE id = :id",
            filtered
        )
        updated = await self.get_video_with_details(video_id)
        assert updated is not None
        return updated

    async def delete_queue(self, profile_id=None, video_id=None):
        async with self.transaction():
            filters=["v.status IN ('cho_tao','loi')", "NOT EXISTS (SELECT 1 FROM posts p WHERE p.video_id=v.id)"]
            params=[]
            if profile_id is not None:
                filters.append('v.profile_id=?'); params.append(profile_id)
            if video_id is not None:
                cursor=await self.conn.execute('SELECT id FROM videos WHERE id=?',(video_id,))
                if not await cursor.fetchone():
                    raise EntityNotFoundError('Không tìm thấy tác vụ')
                filters.append('v.id=?'); params.append(video_id)
            cursor=await self.conn.execute('SELECT v.id FROM videos v WHERE '+ ' AND '.join(filters),params)
            ids=[row[0] for row in await cursor.fetchall()]
            if video_id is not None and not ids:
                raise InvalidStateTransitionError('Chỉ xóa được job chờ tạo hoặc lỗi tạo video; job đang chạy, video chờ duyệt và bài đăng được giữ lại.')
            for vid in ids:
                await self.conn.execute("DELETE FROM events WHERE ref_type='video' AND ref_id=?",(vid,))
                await self.conn.execute('DELETE FROM videos WHERE id=?',(vid,))
            await self.log_event('queue_deleted','info',f'Đã xóa {len(ids)} job chờ/lỗi khỏi hàng đợi.')
            return len(ids)

    async def claim_muse_job(self, video_id: int) -> bool:
        async with self.transaction():
            if await self.get_setting('pipeline_paused', 'false') == 'true':
                return False
            cursor = await self.conn.execute('''
                UPDATE videos SET status='dang_tao', started_at=?, updated_at=?,
                    error_type=NULL, error_message=NULL
                WHERE id=? AND status='cho_tao' AND muse_prompt_attempted_at IS NULL AND (gemini_retry_at IS NULL OR gemini_retry_at<=?) AND EXISTS (
                    SELECT 1 FROM profiles p WHERE p.id=videos.profile_id
                    AND p.active=1 AND p.is_paused=0)
            ''', (now_utc_iso(), now_utc_iso(), video_id, now_utc_iso()))
            if cursor.rowcount == 1:
                return True
            cursor = await self.conn.execute("""
                SELECT p.name,p.active,p.is_paused
                FROM videos v JOIN profiles p ON p.id=v.profile_id
                WHERE v.id=? AND v.status='cho_tao'
            """, (video_id,))
            row = await cursor.fetchone()
            if row:
                retry_cursor=await self.conn.execute('SELECT gemini_retry_at FROM videos WHERE id=?',(video_id,))
                retry_row=await retry_cursor.fetchone()
                if retry_row and retry_row[0] and retry_row[0]>now_utc_iso(): return False
                if not row['active'] or row['is_paused']:
                    reason=f"Hồ sơ {row['name']} đang tạm dừng hoặc chưa bật."
                else:
                    return False
                await self.log_event('muse.queue_blocked','warning',
                    f"Video #{video_id} tiếp tục chờ: {reason}",ref_type='video',ref_id=video_id)
            return False

    async def defer_gemini_job(self, video_id, detail):
        from datetime import timedelta
        async with self.transaction():
            cursor=await self.conn.execute("SELECT gemini_retry_count FROM videos WHERE id=? AND status='dang_tao'",(video_id,))
            row=await cursor.fetchone()
            if not row: return False
            count=(row[0] or 0)+1
            if count<=5:
                seconds=min(900,60*2**(count-1))
                retry_at=(datetime.now(timezone.utc)+timedelta(seconds=seconds)).isoformat(timespec='milliseconds').replace('+00:00','Z')
                message=f'Gemini tạm thời quá tải; tự thử lại sau {seconds} giây. {detail}'
                await self.conn.execute("UPDATE videos SET status='cho_tao',started_at=NULL,error_type='gemini_tam_thoi',error_message=?,gemini_retry_at=?,gemini_retry_count=?,updated_at=? WHERE id=? AND status='dang_tao'",(message,retry_at,count,now_utc_iso(),video_id))
                await self.log_event('gemini.waiting','warning',f'Video #{video_id}: {message}',ref_type='video',ref_id=video_id)
                return True
        from backend.app.services.muse_types import MuseError
        await self.fail_muse_job(video_id,MuseError('gemini_tam_thoi','Gemini vẫn quá tải sau 5 vòng chờ tự động. Nhấn Thử lại khi dịch vụ ổn định.'))
        return False

    async def reserve_muse_identity(self, video_id):
        async with self.transaction():
            cursor=await self.conn.execute("SELECT v.profile_id,v.muse_revision,i.chu_de FROM videos v JOIN ideas i ON i.id=v.idea_id WHERE v.id=? AND v.status='dang_tao'",(video_id,))
            row=await cursor.fetchone()
            if not row: raise InvalidStateTransitionError('Job không còn đang tạo.')
            revision=(row['muse_revision'] or 0)+1
            label=f"ARS-P{row['profile_id']}-J{video_id}-R{revision}"
            name=row['chu_de']
            await self.conn.execute('UPDATE videos SET muse_video_id=?,muse_video_name=?,muse_revision=?,muse_identity_ack=0,muse_message_id=NULL,video_sha256=NULL WHERE id=?',(label,name,revision,video_id))
            return label,name

    async def complete_muse_job(self, video_id: int, result) -> bool:
        meta = result.meta
        async with self.transaction():
            cursor = await self.conn.execute('''
                UPDATE videos SET status='cho_duyet_video', path_video=?,
                    source_video_url=?,width=?,height=?,fps=?,duration_sec=?,
                    file_size_bytes=?,resolution=?,muse_reply_text=?,chat_url=?,
                    muse_chat_url=?,warnings_json=?,finished_at=?,updated_at=?,
                    error_type=NULL,error_message=NULL
                WHERE id=? AND status='dang_tao'
            ''', (str(result.path), result.source_url, meta['width'], meta['height'],
                  meta['fps'], meta['duration'], meta['size'],
                  f"{meta['width']}x{meta['height']}", result.muse_reply_text,
                  result.chat_url, result.chat_url, json.dumps(result.warnings),
                  now_utc_iso(), now_utc_iso(), video_id))
            if cursor.rowcount != 1:
                return False
            identity_cursor=await self.conn.execute('SELECT muse_video_id FROM videos WHERE id=?',(video_id,))
            identity_row=await identity_cursor.fetchone()
            label=identity_row[0] if identity_row else None
            acknowledged=bool(label and label in result.muse_reply_text)
            await self.conn.execute('UPDATE videos SET muse_identity_ack=?,muse_message_id=?,muse_video_index=?,video_sha256=? WHERE id=?',(int(acknowledged),meta.get('message_id'),meta.get('video_index',0),meta.get('sha256'),video_id))
            await self.log_event(event_type='video_ready',level='success',
                message=f'Video #{video_id} đã tải và kiểm chứng. Sẵn sàng duyệt.',
                ref_type='video',ref_id=video_id)
            return True

    async def fail_muse_job(self, video_id: int, error) -> bool:
        async with self.transaction():
            cursor = await self.conn.execute('''
                UPDATE videos SET status='loi',error_type=?,error_message=?,
                    muse_reply_text=?,chat_url=?,muse_chat_url=?,updated_at=?
                WHERE id=? AND status='dang_tao'
            ''', (error.error_type,error.detail,error.reply,error.chat_url,
                  error.chat_url,now_utc_iso(),video_id))
            if cursor.rowcount != 1:
                return False
            await self.log_event(event_type='muse.error',level='error',
                message=f'Video #{video_id}: {error.error_type}: {error.detail}',
                ref_type='video',ref_id=video_id)
            if error.error_type in ('cookie_het_han','giao_dien_doi'):
                await self.set_setting('pipeline_paused','true')
            return True

    async def atomic_approve_video(
        self, video_id: int, caption: Optional[str] = None, hashtags: Optional[List[str]] = None
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Duyệt video:
        1. Kiểm tra video status = 'cho_duyet_video'.
        2. Cập nhật videos status -> 'da_duyet', lưu caption/hashtags nếu có chỉnh sửa.
        3. Tạo bản ghi posts trạng thái 'cho_dang' kèm idempotency_key UNIQUE.
        4. Log event.
        """
        video = await self.get_video_with_details(video_id)
        if not video:
            raise EntityNotFoundError(f"Không tìm thấy video #{video_id}")
        if video["status"] != "cho_duyet_video":
            raise InvalidStateTransitionError(
                f"Video #{video_id} đang ở trạng thái '{video['status']}', không thể duyệt"
            )

        now = now_utc_iso()
        final_caption = caption if caption is not None else video.get("caption", "")
        final_hashtags = hashtags if hashtags is not None else video.get("hashtags", [])
        idempotency_key = 'publish-'+(video.get('muse_video_id') or f'legacy-{video_id}')
        from backend.app.services.publish_identity import freeze_payload
        profile=await self.get_profile(video['profile_id'])
        publish_payload, publish_error=freeze_payload(video,profile,final_caption,final_hashtags,idempotency_key,verify_file=False)
        existing_post=await self.get_post_by_video_id(video_id)
        if existing_post and existing_post['status'] in ('da_dang','dang_dang','dang_chua_ro'):
            raise InvalidStateTransitionError('Bài này đã đăng hoặc chưa xác minh; không tự đăng lại.')

        async with self.transaction():
            cursor = await self.conn.execute(
                """
                UPDATE videos
                SET status = 'da_duyet',
                    caption = :caption,
                    hashtags = :hashtags,
                    updated_at = :now
                WHERE id = :id AND status = 'cho_duyet_video'
                """,
                {
                    "id": video_id,
                    "caption": final_caption,
                    "hashtags": json.dumps(final_hashtags),
                    "now": now,
                },
            )
            if cursor.rowcount == 0:
                raise InvalidStateTransitionError("Video đã được xử lý bởi tác vụ khác")

            # Tạo bản ghi post cho_dang (hoặc thay thế post cũ nếu có)
            post_cursor = await self.conn.execute(
                """
                INSERT INTO posts (
                    video_id, status, idempotency_key, created_at, updated_at
                ) VALUES (:video_id, 'cho_dang', :key, :now, :now)
                ON CONFLICT(video_id) DO UPDATE SET
                    status = 'cho_dang',
                    idempotency_key = :key,
                    error_type = NULL,
                    error_message = NULL,
                    updated_at = :now
                """,
                {"video_id": video_id, "key": idempotency_key, "now": now},
            )
            post_id = post_cursor.lastrowid
            await self.conn.execute("UPDATE posts SET publish_requested=?,publish_payload=?,publish_sent_at=NULL,publish_reply=NULL,error_type=?,error_message=? WHERE video_id=?",(int(publish_payload is not None),json.dumps(publish_payload,ensure_ascii=False) if publish_payload else None,'thieu_du_lieu_dang' if publish_error else None,publish_error,video_id))
            post_row=await self.get_post_by_video_id(video_id)
            from backend.app.services.publish_schedule import assign_slot
            await self.conn.execute("DELETE FROM publish_slots WHERE post_id=? AND state='reserved'",(post_row['id'],))
            from backend.app.services.batch_schedule import config, row
            _, schedule_config = await config(self, video['profile_id'])
            applying = await row(self, "SELECT id FROM replan_runs WHERE profile_id=? AND status='running'", (video['profile_id'],))
            owner = schedule_config.publish_mode
            if not profile.get('schedule_config_json') and owner=='manual': owner='app'
            if owner == 'scheduled_muse' or applying:
                await self.conn.execute("UPDATE posts SET status='cho_xep_lich',schedule_owner='scheduled_muse',approved_at=?,scheduled_at=NULL,schedule_state='waiting' WHERE id=?", (now,post_row['id']))
            else:
                await self.conn.execute("UPDATE posts SET schedule_owner=?,approved_at=? WHERE id=?", (owner,now,post_row['id']))
                await assign_slot(self,post_row['id'])

            await self.log_event(
                event_type="approve",
                level="info",
                message=f"Duyệt video #{video_id}; chờ khung giờ đăng, chưa gọi Muse",
                ref_type="video",
                ref_id=video_id,
            )

        post = await self.get_post_by_video_id(video_id)
        updated_video = await self.get_video_with_details(video_id)
        assert updated_video is not None and post is not None
        return updated_video, post

    async def atomic_reject_video(
        self,
        video_id: int,
        review_note: str = "",
        note: Optional[str] = None,
        max_video_regen: Optional[int] = None,
    ) -> Tuple[Dict[str, Any], str]:
        """
        Từ chối video:
        1. Kiểm tra status = 'cho_duyet_video'.
        2. Nếu còn lượt: tăng regen_count, lưu review_note và xóa prompt/file cũ khỏi job.
        3. Đưa về 'cho_tao' để Gemini viết mới theo góp ý rồi Muse render lại.
        4. Khi đã dùng đủ lượt: 'tu_choi_video', không tăng bộ đếm thêm.
        """
        final_note = note if note is not None else review_note
        if max_video_regen is None:
            max_video_regen = int(await self.get_setting('review.max_video_regen', '2'))
        video = await self.get_video_with_details(video_id)
        if not video:
            raise EntityNotFoundError(f"Không tìm thấy video #{video_id}")
        if video["status"] != "cho_duyet_video":
            raise InvalidStateTransitionError(
                f"Video #{video_id} đang ở trạng thái '{video['status']}', không thể từ chối"
            )

        now = now_utc_iso()
        can_regenerate = video['regen_count'] < max_video_regen
        new_regen_count = video['regen_count'] + int(can_regenerate)
        new_status = 'cho_tao' if can_regenerate else 'tu_choi_video'

        async with self.transaction():
            cursor = await self.conn.execute(
                """
                UPDATE videos
                SET status = :status,
                    review_note = :note,
                    regen_count = :regen_count,
                    updated_at = :now
                WHERE id = :id AND status = 'cho_duyet_video'
                """,
                {
                    "id": video_id,
                    "status": new_status,
                    "note": final_note,
                    "regen_count": new_regen_count,
                    "now": now,
                },
            )
            if cursor.rowcount == 0:
                raise InvalidStateTransitionError("Video đã được xử lý bởi tác vụ khác")

            if can_regenerate:
                await self.conn.execute("""
                    UPDATE videos SET full_prompt_text=NULL,gemini_draft_json=NULL,
                        phan_doan='[]',path_video=NULL,video_sha256=NULL,
                        chat_url=NULL,muse_chat_url=NULL,muse_message_id=NULL,
                        muse_identity_ack=0,muse_reply_text=NULL,source_video_url=NULL,
                        warnings_json='[]',started_at=NULL,finished_at=NULL,
                        error_type=NULL,error_message=NULL,
                        gemini_retry_at=NULL,gemini_retry_count=0,muse_prompt_attempted_at=NULL
                    WHERE id=?
                """, (video_id,))

            await self.log_event(
                event_type="reject",
                level="warning",
                message=f"Từ chối video #{video_id} (Lần {new_regen_count}/{max_video_regen}). Trạng thái mới: {new_status}",
                ref_type="video",
                ref_id=video_id,
                details=final_note,
            )

        updated_video = await self.get_video_with_details(video_id)
        assert updated_video is not None
        action = "regenerating" if can_regenerate else "rejected"
        return updated_video, action

    async def suggest_caption(self, video_id: int) -> Dict[str, Any]:
        """Gợi ý caption và hashtags tự động dựa trên ý tưởng và hồ sơ kênh của video."""
        video = await self.get_video_with_details(video_id)
        if not video:
            raise EntityNotFoundError(f"Không tìm thấy video #{video_id}")

        profile = await self.get_profile(video["profile_id"])
        topic = video.get("topic") or "Sách hay mỗi ngày"
        keywords = profile.get("tu_khoa", []) if profile else []

        hashtags = [f"#{k}" if not k.startswith("#") else k for k in keywords]
        if "#Audiobook" not in hashtags:
            hashtags.append("#Audiobook")
        if "#Reels" not in hashtags:
            hashtags.append("#Reels")

        caption = f"✨ {topic} - Bạn đã bao giờ tự hỏi điều gì tạo nên sự khác biệt? Hãy cùng lắng nghe thông điệp sâu sắc từ cuốn sách này nhé!"
        return {
            "caption": caption,
            "hashtags": hashtags,
        }

    def _format_video(self, row: aiosqlite.Row) -> Dict[str, Any]:
        d = dict(row)
        try:
            d["phan_doan"] = json.loads(d["phan_doan"]) if d.get("phan_doan") else []
        except Exception:
            d["phan_doan"] = []
        try:
            d["hashtags"] = json.loads(d["hashtags"]) if d.get("hashtags") else []
        except Exception:
            d["hashtags"] = []
        d["attempt"] = d.get("regen_count", 0) + 1
        d["file_size_mb"] = round(d.get("file_size_bytes", 0) / (1024 * 1024), 2)
        d["video_url"] = f"/api/media/videos/{d['id']}" if d.get("path_video") else None
        d['muse_chat_url'] = d.get('chat_url') or d.get('muse_chat_url')
        try:
            d['warnings'] = json.loads(d.get('warnings_json') or '[]')
        except (ValueError, TypeError):
            d['warnings'] = []
        return d

    # -------------------------------------------------------------
    # 4. POSTS & CONFIRM & RETRY
    # -------------------------------------------------------------
    async def get_post_by_video_id(self, video_id: int) -> Optional[Dict[str, Any]]:
        cursor = await self.conn.execute("SELECT * FROM posts WHERE video_id = ?", (video_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None

    async def get_post_by_id(self, post_id: int) -> Optional[Dict[str, Any]]:
        cursor = await self.conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None

    async def retry_video_render(self, video_id: int) -> Dict[str, Any]:
        """
        Thử lại tác vụ bị lỗi render hệ thống (videos.status = 'loi'):
        1. Kiểm tra video.status = 'loi'.
        2. Nếu là 'tu_choi_video': từ chối (không cho phép retry khi đã hết lượt tạo lại).
        3. Chuyển video.status -> 'cho_tao', xóa error_type và error_message.
        4. KHÔNG tăng regen_count (lỗi hệ thống không tính vào lượt của người dùng).
        """
        video = await self.get_video_with_details(video_id)
        if not video:
            raise EntityNotFoundError(f"Không tìm thấy video #{video_id}")

        if video["status"] == "tu_choi_video":
            raise InvalidStateTransitionError(
                f"Video #{video_id} đã hết số lượt tạo lại cho phép. Không thể thử lại."
            )
        gemini_waiting=video["status"]=="cho_tao" and video.get("error_type")=="gemini_tam_thoi"
        gemini_retry=video.get("error_type")=="gemini_tam_thoi"
        if video["status"] != "loi" and not gemini_waiting:
            raise InvalidStateTransitionError(
                f"Video #{video_id} đang ở trạng thái '{video['status']}', chỉ có thể thử lại khi có lỗi ('loi')."
            )

        now = now_utc_iso()
        async with self.transaction():
            cursor=await self.conn.execute(
                """
                UPDATE videos
                SET status = 'cho_tao',
                    error_type = :retry_type,
                    error_message = :retry_message,
                    gemini_retry_at = :retry_at,
                    gemini_retry_count = 0,
                    muse_prompt_attempted_at = NULL,
                    updated_at = :now
                WHERE id = :id AND (status='loi' OR (status='cho_tao' AND error_type='gemini_tam_thoi'))
                """,
                {"id": video_id, "now": now,"retry_type":"gemini_tam_thoi" if gemini_retry else None,
                 "retry_message":"Đã yêu cầu thử lại Gemini ngay; đang chờ worker." if gemini_retry else None,
                 "retry_at":now if gemini_retry else None},
            )
            if cursor.rowcount!=1:
                raise InvalidStateTransitionError("Job đã được worker tiếp nhận; không thể gửi lại khi đang chạy.")
            await self.log_event(
                event_type="retry",
                level="info",
                message=f"Thử lại kết xuất video #{video_id} sau sự cố hệ thống",
                ref_type="video",
                ref_id=video_id,
            )

        updated = await self.get_video_with_details(video_id)
        assert updated is not None
        return updated

    async def confirm_post_status(
        self, post_or_video_id: int, result: str, platform_post_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Xác nhận trạng thái xuất bản bài đăng:
        - Tiền đề: post phải ở trạng thái 'dang_chua_ro' hoặc 'loi'.
        - result == 'posted': Cập nhật status='da_dang', posted_at=now, platform_post_url.
        - result == 'retry_publish': Cập nhật status='cho_dang', xóa lỗi, giữ nguyên video.
        """
        cursor = await self.conn.execute(
            "SELECT * FROM posts WHERE id = ? OR video_id = ?", (post_or_video_id, post_or_video_id)
        )
        row = await cursor.fetchone()
        post = dict(row) if row else None
        if not post:
            raise EntityNotFoundError(f"Không tìm thấy bản ghi bài đăng cho #{post_or_video_id}")
        video_id = post["video_id"]
        if post.get("schedule_owner")=="scheduled_muse":
            raise InvalidStateTransitionError("Dùng màn Lịch đăng để đối chiếu bài do Muse lên lịch.")

        if post["status"] not in ("dang_chua_ro", "loi"):
            raise InvalidStateTransitionError(
                f"Bài đăng đang ở trạng thái '{post['status']}'. Chỉ có thể xác nhận khi ở trạng thái 'dang_chua_ro' hoặc 'loi'."
            )

        if result == "retry_publish" and post.get("publish_sent_at"):
            raise InvalidStateTransitionError("Yêu cầu đăng đã hoặc có thể đã gửi. Kiểm tra trang và xác nhận kết quả; không gửi lại để tránh đăng trùng.")
        now = now_utc_iso()
        async with self.transaction():
            if result == "posted":
                if platform_post_url and not (
                    platform_post_url.startswith("http://") or platform_post_url.startswith("https://")
                ):
                    raise ValueError("URL bài đăng không hợp lệ (phải bắt đầu bằng http:// hoặc https://)")

                await self.conn.execute(
                    """
                    UPDATE posts
                    SET status = 'da_dang',
                        posted_at = :now,
                        platform_post_url = COALESCE(:url, platform_post_url),
                        error_type = NULL,
                        error_message = NULL,
                        updated_at = :now
                    WHERE video_id = :vid
                    """,
                    {"now": now, "url": platform_post_url, "vid": video_id},
                )
                await self.log_event(
                    event_type="publish_confirm",
                    level="success",
                    message=f"Xác nhận thủ công: Video #{video_id} đã đăng thành công lên Reels",
                    ref_type="post",
                    ref_id=post["id"],
                    details=platform_post_url,
                )
            elif result == "retry_publish":
                await self.conn.execute("UPDATE publish_slots SET state='missed' WHERE post_id=? AND state='reserved'",(post['id'],))
                await self.conn.execute("UPDATE posts SET scheduled_at=NULL,slot_key=NULL,window_end=NULL,schedule_state='waiting' WHERE id=?",(post['id'],))
                await self.conn.execute(
                    """
                    UPDATE posts
                    SET status = 'cho_dang',
                        error_type = NULL,
                        error_message = NULL,
                        updated_at = :now
                    WHERE video_id = :vid
                    """,
                    {"now": now, "vid": video_id},
                )
                await self.log_event(
                    event_type="publish_retry",
                    level="info",
                    message=f"Đưa bài đăng cho video #{video_id} trở lại hàng đợi xuất bản",
                    ref_type="post",
                    ref_id=post["id"],
                )
            else:
                raise ValueError(f"Hành động xác nhận không hợp lệ: '{result}'. Chọn 'posted' hoặc 'retry_publish'.")

        updated_post = await self.get_post_by_video_id(video_id)
        assert updated_post is not None
        return updated_post

    # -------------------------------------------------------------
    # 5. JOBS & QUEUE VIEW (JOIN 1-1 CHỐNG TRÙNG DÒNG)
    # -------------------------------------------------------------
    async def list_jobs(
        self,
        profile_id: Optional[int] = None,
        status: Optional[str] = None,
        q: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]:
        offset = (page - 1) * page_size
        where_clauses = []
        params: Dict[str, Any] = {}

        if profile_id is not None:
            where_clauses.append("prof.id = :profile_id")
            params["profile_id"] = profile_id

        if status:
            where_clauses.append("COALESCE(p.status, v.status) = :status")
            params["status"] = status

        if q:
            where_clauses.append("(i.chu_de LIKE :q OR i.sach_tham_khao LIKE :q)")
            params["q"] = f"%{q}%"

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        count_sql = f"""
            SELECT COUNT(*)
            FROM videos v
            INNER JOIN ideas i ON v.idea_id = i.id
            INNER JOIN profiles prof ON v.profile_id = prof.id
            LEFT JOIN posts p ON p.video_id = v.id
            {where_sql}
        """
        cursor = await self.conn.execute(count_sql, params)
        total_row = await cursor.fetchone()
        total = total_row[0] if total_row else 0

        params["limit"] = page_size
        params["offset"] = offset

        items_sql = f"""
            SELECT 
                v.id AS id,
                v.id AS video_id,
                p.id AS post_id,
                p.scheduled_at,p.schedule_state,p.publish_sent_at,p.schedule_owner,p.generation,p.batch_id,
                '#REEL-' || printf('%03d', v.id) AS task_code,
                i.chu_de AS topic,
                i.sach_tham_khao AS book_title,
                prof.name AS profile_name,
                prof.id AS profile_id,
                COALESCE(p.status, v.status) AS status,
                COALESCE(p.error_type, v.error_type) AS error_code,
                COALESCE(p.error_message, v.error_message) AS error_description,
                p.screenshot_path AS screenshot_url,
                p.platform_post_url AS platform_post_url,
                v.review_note AS review_note,
                v.gemini_retry_at AS retry_at,
                v.created_at AS created_at,
                COALESCE(p.updated_at, v.updated_at) AS updated_at
            FROM videos v
            INNER JOIN ideas i ON v.idea_id = i.id
            INNER JOIN profiles prof ON v.profile_id = prof.id
            LEFT JOIN posts p ON p.video_id = v.id
            {where_sql}
            ORDER BY v.created_at DESC
            LIMIT :limit OFFSET :offset
        """
        cursor = await self.conn.execute(items_sql, params)
        rows = await cursor.fetchall()
        return [dict(r) for r in rows], total

    async def get_job_detail(self, video_id: int) -> Optional[Dict[str, Any]]:
        query = """
            SELECT 
                v.id AS id,
                v.id AS video_id,
                p.id AS post_id,
                p.scheduled_at,p.schedule_state,p.publish_sent_at,p.schedule_owner,p.generation,p.batch_id,
                '#REEL-' || printf('%03d', v.id) AS task_code,
                i.chu_de AS topic,
                i.sach_tham_khao AS book_title,
                prof.name AS profile_name,
                prof.id AS profile_id,
                COALESCE(p.status, v.status) AS status,
                COALESCE(p.error_type, v.error_type) AS error_code,
                COALESCE(p.error_message, v.error_message) AS error_description,
                p.screenshot_path AS screenshot_url,
                v.review_note AS review_note,
                p.platform_post_url AS platform_post_url,
                v.gemini_retry_at AS retry_at,
                v.created_at AS created_at,
                COALESCE(p.updated_at, v.updated_at) AS updated_at
            FROM videos v
            INNER JOIN ideas i ON v.idea_id = i.id
            INNER JOIN profiles prof ON v.profile_id = prof.id
            LEFT JOIN posts p ON p.video_id = v.id
            WHERE v.id = ?
        """
        cursor = await self.conn.execute(query, (video_id,))
        row = await cursor.fetchone()
        if not row:
            return None

        d = dict(row)
        # Nạp logs từ bảng events
        logs_cursor = await self.conn.execute(
            """
            SELECT created_at, level, message
            FROM events
            WHERE (ref_type = 'video' AND ref_id = ?) OR (ref_type='post' AND ref_id=?)
            ORDER BY created_at ASC
            """,
            (video_id,d.get("post_id")),
        )
        logs = await logs_cursor.fetchall()
        d["logs"] = [f"[{format_utc_to_vn_time(r['created_at'])}] [{r['level'].upper()}] {r['message']}" for r in logs]
        return d

    # -------------------------------------------------------------
    # 6. EVENTS & NOTIFICATIONS
    # -------------------------------------------------------------
    async def log_event(
        self,
        event_type: str,
        level: str,
        message: str,
        ref_type: Optional[str] = None,
        ref_id: Optional[int] = None,
        details: Optional[str] = None,
    ) -> int:
        now = now_utc_iso()
        cursor = await self.conn.execute(
            """
            INSERT INTO events (
                ref_type, ref_id, event_type, level, message, details, is_read, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (ref_type, ref_id, event_type, level, message, details, now),
        )
        return cursor.lastrowid

    async def list_recent_events(
        self, limit: int = 20, unread_only: bool = False
    ) -> List[Dict[str, Any]]:
        where_sql = "WHERE is_read = 0" if unread_only else ""
        cursor = await self.conn.execute(
            f"SELECT * FROM events {where_sql} ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def mark_events_read(self) -> int:
        cursor = await self.conn.execute("UPDATE events SET is_read = 1 WHERE is_read = 0")
        return cursor.rowcount

    async def count_unread_events(self) -> int:
        cursor = await self.conn.execute("SELECT COUNT(*) FROM events WHERE is_read = 0")
        row = await cursor.fetchone()
        return row[0] if row else 0

    # -------------------------------------------------------------
    # 7. USED TOPICS DEDUPLICATION
    # -------------------------------------------------------------
    async def add_used_topic(self, profile_id: int, topic: str) -> None:
        thash = hash_topic(topic)
        norm = normalize_topic_str(topic)
        now = now_utc_iso()
        await self.conn.execute(
            """
            INSERT OR IGNORE INTO used_topics (profile_id, topic_hash, topic_normalized, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (profile_id, thash, norm, now),
        )

    async def is_topic_used(self, profile_id: int, topic: str) -> bool:
        thash = hash_topic(topic)
        cursor = await self.conn.execute(
            "SELECT 1 FROM used_topics WHERE profile_id = ? AND topic_hash = ?",
            (profile_id, thash),
        )
        return (await cursor.fetchone()) is not None

    async def list_recent_topics(self, profile_id: int, limit: int = 50) -> List[str]:
        cursor = await self.conn.execute(
            """
            SELECT topic_normalized FROM used_topics
            WHERE profile_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (profile_id, limit),
        )
        rows = await cursor.fetchall()
        return [r[0] for r in rows]

    # -------------------------------------------------------------
    # 8. SETTINGS
    # -------------------------------------------------------------
    async def get_all_settings(self) -> Dict[str, Any]:
        cursor = await self.conn.execute("SELECT key, value FROM settings")
        rows = await cursor.fetchall()
        raw = {r["key"]: r["value"] for r in rows}

        # Merge with defaults
        merged = dict(DEFAULT_SETTINGS)
        merged.update(raw)

        return {
            "pipeline": {
                "publish_mode": merged.get('pipeline.publish_mode','app'),
                "auto_mode": merged.get("pipeline.auto_mode") == "true",
                "max_concurrent": int(merged.get("pipeline.max_concurrent", 2)),
                "video_timeout_min": int(merged.get("pipeline.video_timeout_min", 15)),
                "action_delay_min": int(merged.get("pipeline.action_delay_min", 2)),
                "action_delay_max": int(merged.get("pipeline.action_delay_max", 6)),
                "video_timeout_s": int(merged['pipeline.video_timeout_s']) if merged.get('pipeline.video_timeout_s') not in (None, '', 'None', 'null') else None,
                **{key: float(merged.get('pipeline.' + key, default)) for key, default in
                   [('settle_s', 10), ('text_only_grace_s', 180), ('poll_interval_s', 2),
                    ('duration_min_s', 16), ('duration_max_s', 45), ('max_file_mb', 300)]},
                "download_retries": int(merged.get('pipeline.download_retries', 2)),
            },
            "review": {
                "summary_remind_hours": int(merged.get("review.summary_remind_hours", 12)),
                "summary_expire_days": int(merged.get("review.summary_expire_days", 3)),
                "max_reject_streak": int(merged.get("review.max_reject_streak", 3)),
                "max_video_regen": int(merged.get("review.max_video_regen", 2)),
            },
            "storage": {
                "auto_cleanup_days": int(merged.get("storage.auto_cleanup_days", 7)),
                "video_folder_size_mb": self._get_folder_size_mb(VIDEOS_DIR),
                "max_storage_mb": 100000.0,
            },
            "telegram_chat_id": merged.get("telegram_chat_id", ""),
            "pipeline_paused": merged.get("pipeline_paused") == "true",
        }

    async def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        cursor = await self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = await cursor.fetchone()
        return row[0] if row else default

    async def set_setting(self, key: str, value: str) -> None:
        now = now_utc_iso()
        await self.conn.execute(
            """
            INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (key, value, now),
        )

    async def update_settings(self, updates: Dict[str, Any]) -> Dict[str, Any]:
        async with self.transaction():
            if "pipeline" in updates:
                for k, v in updates["pipeline"].items():
                    await self.set_setting(f"pipeline.{k}", str(v).lower() if isinstance(v, bool) else str(v))

            if "review" in updates:
                for k, v in updates["review"].items():
                    await self.set_setting(f"review.{k}", str(v))

            if "storage" in updates:
                for k, v in updates["storage"].items():
                    await self.set_setting(f"storage.{k}", str(v))

            if "telegram_chat_id" in updates:
                await self.set_setting("telegram_chat_id", str(updates["telegram_chat_id"]))

            if "pipeline_paused" in updates:
                await self.set_setting(
                    "pipeline_paused", "true" if updates["pipeline_paused"] else "false"
                )

        return await self.get_all_settings()

    # -------------------------------------------------------------
    # 9. DASHBOARD, STATUS & CLEANUP
    # -------------------------------------------------------------
    async def get_status_overview(self, profile_id: Optional[int] = None) -> Dict[str, Any]:
        """Trả về payload siêu nhẹ phục vụ polling 10s cho TopBar và Sidebar."""
        p_filter = "AND profile_id = :pid" if profile_id else ""
        params = {"pid": profile_id} if profile_id else {}

        # 1. ideas_pending
        c = await self.conn.execute(
            f"SELECT COUNT(*) FROM ideas WHERE status = 'cho_duyet' {p_filter}", params
        )
        ideas_pending = (await c.fetchone())[0]

        # 2. videos_pending
        c = await self.conn.execute(
            f"SELECT COUNT(*) FROM videos WHERE status = 'cho_duyet_video' {p_filter}", params
        )
        videos_pending = (await c.fetchone())[0]

        # 3. errors_count
        c = await self.conn.execute(
            """
            SELECT 
                (SELECT COUNT(*) FROM videos WHERE status = 'loi') +
                (SELECT COUNT(*) FROM posts WHERE status = 'loi')
            """
        )
        errors_count = (await c.fetchone())[0]

        # 4. pipeline_paused
        paused_val = await self.get_setting("pipeline_paused", "false")
        pipeline_paused = paused_val == "true"

        # 5. unread_alerts
        unread_alerts = await self.count_unread_events()

        return {
            "ideas_pending": ideas_pending,
            "videos_pending": videos_pending,
            "errors_count": errors_count,
            "cookie_status": "valid",
            "cookie_remaining_hours": 24.0,
            "pipeline_paused": pipeline_paused,
            "unread_alerts": unread_alerts,
        }

    async def get_dashboard_data(self) -> Dict[str, Any]:
        """Tổng hợp số liệu dashboard theo ngày Việt Nam và dung lượng đĩa thực tế."""
        start_utc, next_day_utc = get_vn_today_utc_range()

        # Stats
        c = await self.conn.execute("SELECT COUNT(*) FROM ideas WHERE status = 'cho_duyet'")
        ideas_pending = (await c.fetchone())[0]

        c = await self.conn.execute("SELECT COUNT(*) FROM videos WHERE status = 'cho_duyet_video'")
        videos_pending = (await c.fetchone())[0]

        # posted_today theo khoảng nửa mở [start_utc, next_day_utc)
        c = await self.conn.execute(
            """
            SELECT COUNT(*) FROM posts
            WHERE status = 'da_dang' AND posted_at >= ? AND posted_at < ?
            """,
            (start_utc, next_day_utc),
        )
        posted_today = (await c.fetchone())[0]

        # Publishing capacity comes from applied schedules, not rendering quotas.
        from backend.app.services.schedule_models import ScheduleConfig
        c = await self.conn.execute("SELECT schedule_config_json FROM profiles WHERE active = 1")
        daily_limit = 0
        for profile in await c.fetchall():
            cfg = ScheduleConfig.model_validate(json.loads(profile['schedule_config_json'])) if profile['schedule_config_json'] else ScheduleConfig()
            if cfg.schedule_enabled:
                daily_limit += sum(window.capacity for window in cfg.windows)

        c = await self.conn.execute(
            """
            SELECT 
                (SELECT COUNT(*) FROM videos WHERE status = 'loi') +
                (SELECT COUNT(*) FROM posts WHERE status = 'loi')
            """
        )
        errors_count = (await c.fetchone())[0]

        # Pipeline phase counts
        c = await self.conn.execute("SELECT COUNT(*) FROM ideas WHERE status = 'cho_duyet'")
        phase1_ideas = (await c.fetchone())[0]

        c = await self.conn.execute("SELECT COUNT(*) FROM videos WHERE status = 'dang_tao'")
        phase2_rendering = (await c.fetchone())[0]

        c = await self.conn.execute("SELECT COUNT(*) FROM videos WHERE status = 'cho_duyet_video'")
        phase3_video_review = (await c.fetchone())[0]

        c = await self.conn.execute("SELECT COUNT(*) FROM posts WHERE status = 'da_dang'")
        phase4_posted = (await c.fetchone())[0]

        # Recent activities
        recent_events = await self.list_recent_events(limit=5)
        activity = []
        for e in recent_events:
            activity.append({
                "id": e["id"],
                "title": e["message"],
                "channel": f"Mã #{e['ref_type'].upper()}-{e['ref_id']}" if e.get("ref_type") else "Hệ thống",
                "time_ago": format_utc_to_vn_time(e["created_at"], with_seconds=False),
                "level": e["level"],
            })

        # Storage
        used_mb = self._get_folder_size_mb(VIDEOS_DIR)
        c = await self.conn.execute("SELECT COUNT(*) FROM videos WHERE path_video IS NOT NULL")
        video_count = (await c.fetchone())[0]

        return {
            "stats": {
                "ideas_pending": ideas_pending,
                "videos_pending": videos_pending,
                "posted_today": posted_today,
                "daily_limit": daily_limit,
                "errors_count": errors_count,
            },
            "pipeline": {
                "phase1_ideas": phase1_ideas,
                "phase2_rendering": phase2_rendering,
                "phase3_video_review": phase3_video_review,
                "phase4_posted": phase4_posted,
            },
            "activity": activity,
            "services": {
                "storage_used_gb": round(used_mb / 1024, 2),
                "storage_total_gb": 100.0,
                "video_count": video_count,
                "gemini_status": "Hoạt động",
                "muse_worker_status": "Sẵn sàng",
                "publisher_status": "Trực tuyến",
                "cookie_status": "Còn hạn",
                "cookie_remaining_hours": 24.0,
            },
        }

    async def cleanup_storage(self, max_days: int) -> Tuple[int, float]:
        """
        Dọn dẹp an toàn các file video MP4:
        - Điều kiện: posts.status = 'da_dang' AND posts.posted_at < cutoff AND videos.path_video IS NOT NULL.
        - Sau khi xóa file vật lý: UPDATE videos SET path_video = NULL.
        - Trả về: (số file đã xóa, dung lượng MB đã giải phóng).
        """
        cutoff_utc = get_cleanup_cutoff_utc(max_days)
        cursor = await self.conn.execute(
            """
            SELECT v.id, v.path_video
            FROM videos v
            INNER JOIN posts p ON p.video_id = v.id
            WHERE p.status = 'da_dang'
              AND p.posted_at < :cutoff
              AND v.path_video IS NOT NULL
            """,
            {"cutoff": cutoff_utc},
        )
        candidates = await cursor.fetchall()

        deleted_count = 0
        freed_bytes = 0
        now = now_utc_iso()

        async with self.transaction():
            for row in candidates:
                vid_id = row["id"]
                file_path_str = row["path_video"]
                if file_path_str:
                    fpath = Path(file_path_str)
                    if fpath.exists():
                        try:
                            freed_bytes += fpath.stat().st_size
                            os.remove(fpath)
                            deleted_count += 1
                        except OSError:
                            pass

                await self.conn.execute(
                    "UPDATE videos SET path_video = NULL, updated_at = :now WHERE id = :id",
                    {"id": vid_id, "now": now},
                )

        freed_mb = round(freed_bytes / (1024 * 1024), 2)
        if deleted_count > 0:
            await self.log_event(
                event_type="cleanup",
                level="info",
                message=f"Dọn dẹp tự động: Đã xóa {deleted_count} video cũ, giải phóng {freed_mb} MB",
            )
        return deleted_count, freed_mb

    def _get_folder_size_mb(self, folder: Path) -> float:
        if not folder.exists():
            return 0.0
        total = 0
        try:
            for entry in os.scandir(folder):
                if entry.is_file():
                    total += entry.stat().st_size
        except OSError:
            pass
        return round(total / (1024 * 1024), 2)
