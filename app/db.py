import json
import logging
import aiosqlite
from typing import Optional, List, Dict, Any, AsyncGenerator

logger = logging.getLogger(__name__)

DB_PATH = "data/app.db"

class Database:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self.conn: Optional[aiosqlite.Connection] = None

    async def __aenter__(self):
        self.conn = await aiosqlite.connect(self.db_path)
        self.conn.row_factory = aiosqlite.Row
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.conn:
            await self.conn.close()

async def init_db(db_path: str = DB_PATH):
    async with aiosqlite.connect(db_path) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                truyen_id TEXT NOT NULL,
                chu_ong_id TEXT NOT NULL,
                phan_doan_id TEXT NOT NULL,
                tom_tat_nguon TEXT NOT NULL,
                tom_tat_gemini TEXT,
                prompt_gemini TEXT,
                status TEXT DEFAULT 'cho_duyet',
                ly_do_tu_choi TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await db.execute('CREATE INDEX IF NOT EXISTS idx_ideas_status ON ideas (status)')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                idea_id INTEGER NOT NULL,
                status TEXT DEFAULT 'cho_tao',
                path_video_final TEXT,
                path_thumbnail TEXT,
                caption TEXT,
                ghi_chu TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(idea_id) REFERENCES ideas(id)
            )
        ''')
        await db.execute('CREATE INDEX IF NOT EXISTS idx_videos_status ON videos (status)')
        await db.execute('CREATE INDEX IF NOT EXISTS idx_videos_idea_id ON videos (idea_id)')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                status TEXT DEFAULT 'cho_dang',
                platform_post_id TEXT,
                platform_post_url TEXT,
                error_type TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(video_id) REFERENCES videos(id),
                FOREIGN KEY(channel_id) REFERENCES channels(id)
            )
        ''')
        await db.execute('CREATE INDEX IF NOT EXISTS idx_posts_status ON posts (status)')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                platform TEXT NOT NULL,
                login_info TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS used_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_hash TEXT UNIQUE NOT NULL,
                truyen_id TEXT,
                phan_doan_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await db.execute('CREATE INDEX IF NOT EXISTS idx_used_topics_hash ON used_topics (topic_hash)')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        await db.commit()

async def get_db() -> AsyncGenerator[Database, None]:
    async with Database() as db:
        yield db

# Ideas CRUD
async def create_idea(db: Database, idea_data: Dict[str, Any]) -> int:
    query = """
        INSERT INTO ideas (truyen_id, chu_ong_id, phan_doan_id, tom_tat_nguon, tom_tat_gemini, prompt_gemini)
        VALUES (?, ?, ?, ?, ?, ?)
    """
    tom_tat_gemini = json.dumps(idea_data.get("tom_tat_gemini")) if idea_data.get("tom_tat_gemini") else None
    prompt_gemini = json.dumps(idea_data.get("prompt_gemini")) if idea_data.get("prompt_gemini") else None
    
    cursor = await db.conn.execute(query, (
        idea_data["truyen_id"], idea_data["chu_ong_id"], idea_data["phan_doan_id"],
        idea_data["tom_tat_nguon"], tom_tat_gemini, prompt_gemini
    ))
    await db.conn.commit()
    return cursor.lastrowid

async def get_idea(db: Database, idea_id: int) -> Optional[aiosqlite.Row]:
    cursor = await db.conn.execute("SELECT * FROM ideas WHERE id = ?", (idea_id,))
    return await cursor.fetchone()

async def list_ideas(db: Database, status: Optional[str] = None) -> List[aiosqlite.Row]:
    if status:
        cursor = await db.conn.execute("SELECT * FROM ideas WHERE status = ? ORDER BY created_at DESC", (status,))
    else:
        cursor = await db.conn.execute("SELECT * FROM ideas ORDER BY created_at DESC")
    return await cursor.fetchall()

async def update_idea_status(db: Database, idea_id: int, status: str, ly_do_tu_choi: Optional[str] = None) -> bool:
    query = "UPDATE ideas SET status = ?, ly_do_tu_choi = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
    cursor = await db.conn.execute(query, (status, ly_do_tu_choi, idea_id))
    await db.conn.commit()
    return cursor.rowcount > 0

async def count_ideas_by_status(db: Database) -> Dict[str, int]:
    cursor = await db.conn.execute("SELECT status, COUNT(*) as count FROM ideas GROUP BY status")
    rows = await cursor.fetchall()
    return {row["status"]: row["count"] for row in rows}

# Videos CRUD
async def create_video(db: Database, video_data: Dict[str, Any]) -> int:
    query = """
        INSERT INTO videos (idea_id, status, caption)
        VALUES (?, ?, ?)
    """
    cursor = await db.conn.execute(query, (video_data["idea_id"], video_data.get("status", "cho_tao"), video_data.get("caption")))
    await db.conn.commit()
    return cursor.lastrowid

async def get_video(db: Database, video_id: int) -> Optional[aiosqlite.Row]:
    cursor = await db.conn.execute("SELECT * FROM videos WHERE id = ?", (video_id,))
    return await cursor.fetchone()

async def list_videos(db: Database, status: Optional[str] = None) -> List[aiosqlite.Row]:
    if status:
        cursor = await db.conn.execute("SELECT * FROM videos WHERE status = ? ORDER BY created_at DESC", (status,))
    else:
        cursor = await db.conn.execute("SELECT * FROM videos ORDER BY created_at DESC")
    return await cursor.fetchall()

async def update_video_status(db: Database, video_id: int, status: str, path_video_final: Optional[str] = None, path_thumbnail: Optional[str] = None, ghi_chu: Optional[str] = None) -> bool:
    query = """
        UPDATE videos 
        SET status = ?, 
            path_video_final = COALESCE(?, path_video_final),
            path_thumbnail = COALESCE(?, path_thumbnail),
            ghi_chu = COALESCE(?, ghi_chu),
            updated_at = CURRENT_TIMESTAMP 
        WHERE id = ?
    """
    cursor = await db.conn.execute(query, (status, path_video_final, path_thumbnail, ghi_chu, video_id))
    await db.conn.commit()
    return cursor.rowcount > 0

async def count_videos_by_status(db: Database) -> Dict[str, int]:
    cursor = await db.conn.execute("SELECT status, COUNT(*) as count FROM videos GROUP BY status")
    rows = await cursor.fetchall()
    return {row["status"]: row["count"] for row in rows}

# Posts CRUD
async def create_post(db: Database, post_data: Dict[str, Any]) -> int:
    query = """
        INSERT INTO posts (video_id, channel_id, status)
        VALUES (?, ?, ?)
    """
    cursor = await db.conn.execute(query, (post_data["video_id"], post_data["channel_id"], post_data.get("status", "cho_dang")))
    await db.conn.commit()
    return cursor.lastrowid

async def get_post(db: Database, post_id: int) -> Optional[aiosqlite.Row]:
    cursor = await db.conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
    return await cursor.fetchone()

async def list_posts(db: Database) -> List[aiosqlite.Row]:
    cursor = await db.conn.execute("SELECT * FROM posts ORDER BY created_at DESC")
    return await cursor.fetchall()

async def update_post_status(db: Database, post_id: int, status: str, platform_post_url: Optional[str] = None, error_type: Optional[str] = None, error_message: Optional[str] = None) -> bool:
    query = """
        UPDATE posts 
        SET status = ?, 
            platform_post_url = COALESCE(?, platform_post_url),
            error_type = COALESCE(?, error_type),
            error_message = COALESCE(?, error_message),
            updated_at = CURRENT_TIMESTAMP 
        WHERE id = ?
    """
    cursor = await db.conn.execute(query, (status, platform_post_url, error_type, error_message, post_id))
    await db.conn.commit()
    return cursor.rowcount > 0

# Channels CRUD
async def create_channel(db: Database, channel_data: Dict[str, Any]) -> int:
    query = "INSERT INTO channels (name, platform, login_info) VALUES (?, ?, ?)"
    cursor = await db.conn.execute(query, (channel_data["name"], channel_data["platform"], channel_data.get("login_info")))
    await db.conn.commit()
    return cursor.lastrowid

async def get_channel(db: Database, channel_id: int) -> Optional[aiosqlite.Row]:
    cursor = await db.conn.execute("SELECT * FROM channels WHERE id = ?", (channel_id,))
    return await cursor.fetchone()

async def list_channels(db: Database) -> List[aiosqlite.Row]:
    cursor = await db.conn.execute("SELECT * FROM channels ORDER BY name")
    return await cursor.fetchall()

async def update_channel(db: Database, channel_id: int, channel_data: Dict[str, Any]) -> bool:
    query = "UPDATE channels SET name = COALESCE(?, name), platform = COALESCE(?, platform), login_info = COALESCE(?, login_info), updated_at = CURRENT_TIMESTAMP WHERE id = ?"
    cursor = await db.conn.execute(query, (channel_data.get("name"), channel_data.get("platform"), channel_data.get("login_info"), channel_id))
    await db.conn.commit()
    return cursor.rowcount > 0

async def delete_channel(db: Database, channel_id: int) -> bool:
    cursor = await db.conn.execute("DELETE FROM channels WHERE id = ?", (channel_id,))
    await db.conn.commit()
    return cursor.rowcount > 0

# Events CRUD
async def log_event(db: Database, level: str, message: str, details: Optional[str] = None) -> int:
    query = "INSERT INTO events (level, message, details) VALUES (?, ?, ?)"
    cursor = await db.conn.execute(query, (level, message, details))
    await db.conn.commit()
    return cursor.lastrowid

async def list_events(db: Database, limit: int = 20) -> List[aiosqlite.Row]:
    cursor = await db.conn.execute("SELECT * FROM events ORDER BY created_at DESC LIMIT ?", (limit,))
    return await cursor.fetchall()

# Used Topics CRUD
async def add_topic(db: Database, topic_hash: str, truyen_id: Optional[str] = None, phan_doan_id: Optional[str] = None) -> int:
    query = "INSERT OR IGNORE INTO used_topics (topic_hash, truyen_id, phan_doan_id) VALUES (?, ?, ?)"
    cursor = await db.conn.execute(query, (topic_hash, truyen_id, phan_doan_id))
    await db.conn.commit()
    return cursor.lastrowid

async def is_topic_used(db: Database, topic_hash: str) -> bool:
    cursor = await db.conn.execute("SELECT 1 FROM used_topics WHERE topic_hash = ?", (topic_hash,))
    return await cursor.fetchone() is not None

async def list_recent_topics(db: Database, limit: int = 100) -> List[aiosqlite.Row]:
    cursor = await db.conn.execute("SELECT * FROM used_topics ORDER BY created_at DESC LIMIT ?", (limit,))
    return await cursor.fetchall()
