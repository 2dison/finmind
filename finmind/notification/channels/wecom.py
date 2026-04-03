import os
import httpx
from finmind.notification.base import BaseChannel


class WecomChannel(BaseChannel):
    def is_configured(self) -> bool:
        return bool(os.getenv("WECOM_WEBHOOK_URL"))

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        url = os.getenv("WECOM_WEBHOOK_URL")
        if not url:
            return False
        payload = {
            "msgtype": "markdown",
            "markdown": {"content": f"## {title}\n\n{content}"},
        }
        try:
            resp = httpx.post(url, json=payload, timeout=10)
            return resp.status_code == 200
        except Exception:
            return False
