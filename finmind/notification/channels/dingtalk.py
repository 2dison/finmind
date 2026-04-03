import os
import time
import hmac
import hashlib
import base64
import urllib.parse
import httpx
from loguru import logger
from finmind.notification.base import BaseChannel


class DingtalkChannel(BaseChannel):
    def is_configured(self) -> bool:
        return bool(os.getenv("DINGTALK_WEBHOOK_URL"))

    def _sign(self, secret: str) -> tuple[str, str]:
        timestamp = str(round(time.time() * 1000))
        sign_str = f"{timestamp}\n{secret}"
        hmac_code = hmac.new(
            secret.encode("utf-8"),
            sign_str.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        return timestamp, sign

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        webhook_url = os.getenv("DINGTALK_WEBHOOK_URL")
        secret = os.getenv("DINGTALK_SECRET")
        if not webhook_url:
            return False

        url = webhook_url
        if secret:
            timestamp, sign = self._sign(secret)
            url = f"{webhook_url}&timestamp={timestamp}&sign={sign}"

        payload = {
            "msgtype": "markdown",
            "markdown": {"title": title, "text": f"## {title}\n\n{content}"},
        }
        try:
            resp = httpx.post(url, json=payload, timeout=10)
            return resp.status_code == 200
        except Exception as e:
            logger.warning(f"Dingtalk send failed: {e}")
            return False
