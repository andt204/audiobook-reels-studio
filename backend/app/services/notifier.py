import logging
from typing import Dict, Any, Optional

class TelegramNotifier:
    """Sends notifications via Telegram."""

    def __init__(self, bot_token: str, chat_id: str):
        """Initialize the Telegram Notifier.
        
        Args:
            bot_token: Telegram Bot API token.
            chat_id: Target chat ID.
        """
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.logger = logging.getLogger(__name__)

    async def send(self, message: str, level: str = 'info'):
        """Send a message to the Telegram chat.
        
        Args:
            message: The text message to send.
            level: Notification level (info, warning, error).
        """
        if not self.bot_token or not self.chat_id:
            return False
        import httpx
        # Do not let HTTP client's INFO request logs expose bot credentials.
        class RedactToken(logging.Filter):
            def filter(filter_self, record):
                record.msg = record.getMessage().replace(self.bot_token, '[REDACTED]')
                record.args = ()
                return True
        redactor = RedactToken()
        http_logger = logging.getLogger('httpx')
        http_logger.addFilter(redactor)
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(f'https://api.telegram.org/bot{self.bot_token}/sendMessage',
                    json={'chat_id':self.chat_id,'text':message[:4000]})
                if response.status_code != 200:
                    self.logger.warning('Không gửi được thông báo Telegram (HTTP %s)', response.status_code)
                    return False
                return True
        except Exception:
            self.logger.warning('Không gửi được thông báo Telegram; kết quả video đã được lưu.')
            return False
        finally:
            http_logger.removeFilter(redactor)

    async def notify_idea_pending(self, idea: Dict[str, Any]):
        """Notify that an idea is pending approval.
        
        Args:
            idea: The idea data.
        """
        msg = f"🔔 Idea pending approval:\nTopic: {idea.get('chu_de')}\nReview in UI."
        await self.send(msg, level='info')

    async def notify_video_ready(self, video: Dict[str, Any]):
        """Notify that a video is generated and ready for review/publishing.
        
        Args:
            video: The video data.
        """
        msg = f"🎬 Video ready!\nID: {video.get('id')}\nTopic: {video.get('topic')}"
        await self.send(msg, level='info')

    async def notify_published(self, post: Dict[str, Any]):
        """Notify that a post has been published.
        
        Args:
            post: The post publish result data.
        """
        msg = f"✅ Published successfully!\nURL: {post.get('post_url')}"
        await self.send(msg, level='info')

    async def notify_error(self, error_type: str, detail: str):
        """Notify about an error in the automation process.
        
        Args:
            error_type: The type/category of error.
            detail: Detailed error message.
        """
        msg = f"🚨 ERROR: {error_type}\n{detail}"
        await self.send(msg, level='error')
