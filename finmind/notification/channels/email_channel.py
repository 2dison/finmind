import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from loguru import logger
from finmind.notification.base import BaseChannel


class EmailChannel(BaseChannel):
    def is_configured(self) -> bool:
        return bool(
            os.getenv("SMTP_HOST") and
            os.getenv("SMTP_USER") and
            os.getenv("SMTP_PASSWORD") and
            os.getenv("EMAIL_RECEIVERS")
        )

    def send(self, title: str, content: str, content_type: str = "markdown") -> bool:
        host = os.getenv("SMTP_HOST")
        port = int(os.getenv("SMTP_PORT", "465"))
        user = os.getenv("SMTP_USER")
        password = os.getenv("SMTP_PASSWORD")
        receivers_raw = os.getenv("EMAIL_RECEIVERS", "")
        receivers = [r.strip() for r in receivers_raw.split(",") if r.strip()]
        if not receivers:
            return False

        msg = MIMEMultipart("alternative")
        msg["Subject"] = title
        msg["From"] = user
        msg["To"] = ", ".join(receivers)

        if content_type == "markdown":
            html_content = content.replace("\n", "<br>")
            part = MIMEText(f"<html><body>{html_content}</body></html>", "html", "utf-8")
        else:
            part = MIMEText(content, "plain", "utf-8")
        msg.attach(part)

        try:
            with smtplib.SMTP_SSL(host, port) as server:
                server.login(user, password)
                server.sendmail(user, receivers, msg.as_string())
            return True
        except Exception as e:
            logger.warning(f"Email send failed: {e}")
            return False
