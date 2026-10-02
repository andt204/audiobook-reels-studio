"""
Script để xóa sạch toàn bộ dữ liệu mẫu (fake/seed data) khỏi database và thư mục tệp tin.
"""
import sqlite3
import sys
from pathlib import Path
from datetime import datetime, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def clean_data():
    db_path = Path("data/app.db")
    if db_path.exists():
        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()
        
        # Xóa các bảng chứa dữ liệu mẫu
        cur.execute("DELETE FROM posts")
        cur.execute("DELETE FROM videos")
        cur.execute("DELETE FROM ideas")
        cur.execute("DELETE FROM events")
        cur.execute("DELETE FROM used_topics")
        
        # Reset autoincrement sequence
        cur.execute("DELETE FROM sqlite_sequence WHERE name IN ('posts', 'videos', 'ideas', 'events', 'used_topics')")
        
        # Reset trạng thái profile về ban đầu
        cur.execute("UPDATE profiles SET reject_streak = 0, is_paused = 0")
        
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        cur.execute(
            "INSERT INTO events (level, event_type, message, created_at) VALUES (?, ?, ?, ?)",
            ("info", "system", "Hệ thống đã dọn sạch toàn bộ dữ liệu mẫu (fake data). Sẵn sàng sinh kịch bản thật từ Gemini AI.", now)
        )
        
        conn.commit()
        cur.execute("VACUUM")
        conn.close()
        print("Đã làm sạch cơ sở dữ liệu app.db!")

    # Xóa file mẫu trong data/videos và cookies
    targets = [
        Path("data/videos/sample_reel.mp4"),
        Path("data/videos/video_1.mp4"),
        Path("data/cookies/facebook_cookie.json"),
    ]
    for p in targets:
        if p.exists():
            p.unlink()
            print(f"Đã xóa tệp mẫu: {p}")

    print("Hoàn tất dọn dẹp dữ liệu fake!")

if __name__ == "__main__":
    clean_data()
