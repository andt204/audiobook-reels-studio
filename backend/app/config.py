"""
Central configuration and directory paths for Audiobook Reels Studio.
"""

from pathlib import Path
import os
from dotenv import load_dotenv

# Resolve the project root dynamically so the checkout can be renamed or moved.
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Tải cấu hình từ tệp .env ở thư mục gốc
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "data"
VIDEOS_DIR = DATA_DIR / "videos"
SCREENSHOTS_DIR = DATA_DIR / "screenshots"
COOKIES_DIR = DATA_DIR / "cookies"
DB_PATH = DATA_DIR / "app.db"

APP_ENV = os.getenv("APP_ENV", "dev")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Playwright Browser Automation
PLAYWRIGHT_HEADLESS = os.getenv("PLAYWRIGHT_HEADLESS", "false").lower() == "true"
PLAYWRIGHT_SLOW_MO = int(os.getenv("PLAYWRIGHT_SLOW_MO", "800"))
MUSE_AI_URL = os.getenv("MUSE_AI_URL", "https://muse.ai/")

def ensure_data_dirs() -> None:
    """Tự động tạo các thư mục lưu trữ khi khởi động ứng dụng."""
    for d in [DATA_DIR, VIDEOS_DIR, SCREENSHOTS_DIR, COOKIES_DIR]:
        d.mkdir(parents=True, exist_ok=True)
