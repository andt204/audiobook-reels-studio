import asyncio
import logging
from typing import Dict, Any

class Scheduler:
    """Background scheduler that orchestrates the automation pipeline."""

    def __init__(
        self, 
        config: Dict[str, Any], 
        db: Any, 
        gemini: Any, 
        muse_worker: Any, 
        publisher: Any, 
        notifier: Any, 
        logger: logging.Logger
    ):
        self.config = config
        self.db = db
        self.gemini = gemini
        self.muse_worker = muse_worker
        self.publisher = publisher
        self.notifier = notifier
        self.logger = logger
        
        self.running = False
        self.paused = False
        self._task = None

    async def start(self):
        """Start the scheduler loop."""
        if self.running:
            return
            
        self.running = True
        self.paused = False
        self.logger.info("Scheduler started.")
        
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self):
        """Stop the scheduler loop."""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self.logger.info("Scheduler stopped.")

    def pause(self):
        """Pause the scheduler execution."""
        self.paused = True
        self.logger.info("Scheduler paused.")

    def resume(self):
        """Resume the scheduler execution."""
        self.paused = False
        self.logger.info("Scheduler resumed.")

    async def _run_loop(self):
        """Main loop running periodically."""
        interval = self.config.get("scheduler_interval_sec", 30)
        
        while self.running:
            if not self.paused:
                try:
                    await self._recover_stuck_jobs()
                    await self._expire_ideas()
                    await self._remind_pending()
                    
                    if self.config.get("auto_mode", False):
                        await self._maybe_generate_idea()
                        
                    await self._process_approved_ideas()
                    await self._dispatch_workers()
                    await self._dispatch_publisher()
                    
                except Exception as e:
                    self.logger.error(f"Scheduler loop error: {e}", exc_info=True)
            
            await asyncio.sleep(interval)

    async def _recover_stuck_jobs(self):
        """Find videos with status dang_tao older than timeout, reset to cho_tao."""
        try:
            # TODO: query db for stuck jobs and reset status
            pass
        except Exception as e:
            self.logger.error(f"Error recovering stuck jobs: {e}")

    async def _expire_ideas(self):
        """Find ideas with status cho_duyet older than summary_expire_days, set to bo_qua."""
        try:
            # TODO: query db and update expired ideas
            pass
        except Exception as e:
            self.logger.error(f"Error expiring ideas: {e}")

    async def _remind_pending(self):
        """Find pending ideas older than summary_remind_hours, send Telegram."""
        try:
            # TODO: query db and notify
            pass
        except Exception as e:
            self.logger.error(f"Error reminding pending ideas: {e}")

    async def _maybe_generate_idea(self):
        """If cho_duyet count < 2 and under daily limit, generate new idea."""
        try:
            # TODO: check limits and generate Phase 1
            pass
        except Exception as e:
            self.logger.error(f"Error generating idea: {e}")

    async def _process_approved_ideas(self):
        """For newly approved ideas, run Gemini phase 2 to create full prompt."""
        try:
            # TODO: process da_duyet ideas
            pass
        except Exception as e:
            self.logger.error(f"Error processing approved ideas: {e}")

    async def _dispatch_workers(self):
        """Give cho_tao jobs to Muse worker (respect max_concurrent)."""
        try:
            # TODO: dispatch jobs to Muse worker
            pass
        except Exception as e:
            self.logger.error(f"Error dispatching workers: {e}")

    async def _dispatch_publisher(self):
        """Give da_duyet videos to publisher."""
        try:
            # TODO: find ready videos and publish
            pass
        except Exception as e:
            self.logger.error(f"Error dispatching publisher: {e}")
