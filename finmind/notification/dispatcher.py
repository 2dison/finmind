from concurrent.futures import ThreadPoolExecutor
from loguru import logger
from finmind.notification.base import BaseChannel


class NotificationDispatcher:
    def __init__(self):
        self._channels: dict[str, BaseChannel] = {}

    def register_channel(self, name: str, channel: BaseChannel):
        self._channels[name] = channel

    def dispatch(self, title: str, content: str, content_type: str = "markdown"):
        active = {n: c for n, c in self._channels.items() if c.is_configured()}
        if not active:
            logger.info("No configured notification channels, skipping")
            return

        def _send(name: str, channel: BaseChannel):
            try:
                ok = channel.send(title, content, content_type)
                if ok:
                    logger.info(f"Notification sent via {name}")
                else:
                    logger.warning(f"Notification via {name} returned False")
            except Exception as e:
                logger.error(f"Notification via {name} failed: {e}")

        with ThreadPoolExecutor(max_workers=len(active)) as pool:
            for name, channel in active.items():
                pool.submit(_send, name, channel)
