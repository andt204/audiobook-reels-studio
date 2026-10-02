import argparse
import asyncio
import logging
import os
import sys
import yaml
from contextlib import asynccontextmanager

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI

# TODO: Adjust imports when integrating with actual DB and modules
# from app.services.gemini_client import GeminiClient
# from app.services.muse_worker import MuseWorker
# from app.services.publisher import Publisher
# from app.services.notifier import TelegramNotifier
# from app.services.scheduler import Scheduler

# Load environment variables
load_dotenv()

# Setup basic logging
logging.basicConfig(
    level=logging.INFO if not os.getenv("DEBUG", "").lower() == "true" else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("main")

def load_config(config_path="config.yaml"):
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception as e:
        logger.error(f"Failed to load config from {config_path}: {e}")
        return {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up application...")
    
    # Initialize config
    config = load_config()
    
    # Initialize DB (TODO: mock for now)
    db = None
    
    # Initialize services (TODO: instantiate real services)
    # gemini = GeminiClient(config, logging.getLogger("gemini"))
    # muse_worker = MuseWorker(config, db, logging.getLogger("muse_worker"))
    # publisher = Publisher(config, db, logging.getLogger("publisher"))
    # notifier = TelegramNotifier(os.getenv("TELEGRAM_BOT_TOKEN", ""), os.getenv("TELEGRAM_CHAT_ID", ""))
    
    # Initialize and start scheduler
    # scheduler = Scheduler(config, db, gemini, muse_worker, publisher, notifier, logging.getLogger("scheduler"))
    # app.state.scheduler = scheduler
    # await scheduler.start()
    
    logger.info("Application startup complete.")
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    # if hasattr(app.state, "scheduler"):
    #     await app.state.scheduler.stop()
    logger.info("Application shutdown complete.")

# Create FastAPI app
app = FastAPI(title="Stitch Audiobook Reels Studio", lifespan=lifespan)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

def run_server(host: str, port: int, reload: bool):
    """Run the FastAPI server."""
    logger.info(f"Starting server at http://{host}:{port}")
    uvicorn.run("main:app", host=host, port=port, reload=reload)

def run_cli():
    """Run the old CLI mode."""
    logger.info("Running in CLI mode...")
    try:
        # Assuming the old CLI is structured this way
        from src.ui.cli import main as cli_main
        cli_main()
    except ImportError as e:
        logger.error(f"Could not import old CLI: {e}")
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stitch Audiobook Reels Studio")
    parser.add_argument("--cli", action="store_true", help="Run in legacy CLI mode")
    parser.add_argument("--host", type=str, default=os.getenv("HOST", "127.0.0.1"), help="Host to bind to")
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", 8000)), help="Port to bind to")
    parser.add_argument("--debug", action="store_true", help="Enable debug/reload mode")
    
    args = parser.parse_args()
    
    if args.cli:
        run_cli()
    else:
        run_server(args.host, args.port, args.debug)
