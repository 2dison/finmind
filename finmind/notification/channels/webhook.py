import os
import httpx
from loguru import logger
from finmind.notification.base import BaseChannel


class WebhookChannel(BaseChannel):
    def is_configured(self) -> bool:
        return bool(os.getenv("CUSTOM_WEBHOOK_URL"))

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        url = os.getenv("CUSTOM_WEBHOOK_URL")
        if not url:
            return False
        payload = {"title": title, "content": content, "content_type": content_type}
        try:
            resp = httpx.post(url, json=payload, timeout=10)
            return resp.status_code in (200, 201, 204)
        except Exception as e:
            logger.warning(f"Webhook send failed: {e}")
            return False
