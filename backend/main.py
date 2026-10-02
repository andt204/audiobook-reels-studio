import os
import sys
import uvicorn

# Add current path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.app.main_app import app

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "true").lower() == "true"
    print(f"🚀 Starting Audiobook Reels Studio API on http://{host}:{port}")
    uvicorn.run("backend.app.main_app:app", host=host, port=port, reload=debug)
