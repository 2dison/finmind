from finmind.notification.base import BaseChannel
from finmind.notification.dispatcher import NotificationDispatcher


class MockChannel(BaseChannel):
    def __init__(self, configured=True):
        self._configured = configured
        self.sent = []

    def is_configured(self) -> bool:
        return self._configured

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        self.sent.append((title, content))
        return True


def test_dispatch_sends_to_configured_channels():
    ch1 = MockChannel(configured=True)
    ch2 = MockChannel(configured=False)
    dispatcher = NotificationDispatcher()
    dispatcher.register_channel("ch1", ch1)
    dispatcher.register_channel("ch2", ch2)
    dispatcher.dispatch("Test Title", "Test Content")
    assert len(ch1.sent) == 1
    assert len(ch2.sent) == 0


def test_dispatch_with_no_channels_does_not_raise():
    dispatcher = NotificationDispatcher()
    dispatcher.dispatch("Title", "Content")


def test_dispatch_error_does_not_propagate():
    class FailChannel(BaseChannel):
        def is_configured(self) -> bool:
            return True
        def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
            raise RuntimeError("Network error")

    dispatcher = NotificationDispatcher()
    dispatcher.register_channel("fail", FailChannel())
    dispatcher.dispatch("Title", "Content")
