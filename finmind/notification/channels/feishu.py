import os
import httpx
from loguru import logger
from finmind.notification.base import BaseChannel


class FeishuChannel(BaseChannel):
    def is_configured(self) -> bool:
        return bool(os.getenv("FEISHU_APP_ID") and os.getenv("FEISHU_APP_SECRET"))

    def _get_token(self) -> str | None:
        app_id = os.getenv("FEISHU_APP_ID")
        app_secret = os.getenv("FEISHU_APP_SECRET")
        try:
            resp = httpx.post(
                "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
                json={"app_id": app_id, "app_secret": app_secret},
                timeout=10,
            )
            data = resp.json()
            return data.get("tenant_access_token")
        except Exception as e:
            logger.warning(f"Feishu get_token failed: {e}")
            return None

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        chat_id = os.getenv("FEISHU_CHAT_ID")
        if not chat_id:
            logger.warning("FEISHU_CHAT_ID not configured")
            return False
        token = self._get_token()
        if not token:
            return False
        try:
            resp = httpx.post(
                "https://open.feishu.cn/open-apis/im/v1/messages",
                headers={"Authorization": f"Bearer {token}"},
                params={"receive_id_type": "chat_id"},
                json={
                    "receive_id": chat_id,
                    "content": f'{{"text": "**{title}**\\n\\n{content}"}}',
                    "msg_type": "text",
                },
                timeout=10,
            )
            return resp.status_code == 200
        except Exception as e:
            logger.warning(f"Feishu send failed: {e}")
            return False
