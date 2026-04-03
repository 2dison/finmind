import os
import httpx
from loguru import logger
from finmind.notification.base import BaseChannel


class DiscordChannel(BaseChannel):
    def is_configured(self) -> bool:
        return bool(os.getenv("DISCORD_WEBHOOK_URL"))

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        url = os.getenv("DISCORD_WEBHOOK_URL")
        if not url:
            return False
        embeds = [{"title": title, "description": content[:4096], "color": 3447003}]
        try:
            resp = httpx.post(url, json={"embeds": embeds}, timeout=10)
            return resp.status_code in (200, 204)
        except Exception as e:
            logger.warning(f"Discord send failed: {e}")
            return False
