"""Optional SMTP email & WhatsApp Business API notification dispatcher."""
import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


def send_email_notification(to_email: str, subject: str, body: str) -> bool:
    """Send an email via SMTP when SMTP_HOST is configured. Returns True if dispatched."""
    host = os.getenv("SMTP_HOST", "").strip()
    if not host or not to_email:
        return False

    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", "noreply@smartretail.local").strip()

    msg = EmailMessage()
    msg["From"] = from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    for attempt in range(2):
        try:
            with smtplib.SMTP(host, port, timeout=8) as server:
                server.starttls()
                if user and password:
                    server.login(user, password)
                server.send_message(msg)
            return True
        except Exception as exc:
            logger.warning("SMTP dispatch attempt %s failed: %s", attempt + 1, exc)
    return False


def send_whatsapp_notification(to_phone: Optional[str], message: str) -> bool:
    """Send a WhatsApp Business API message when WHATSAPP_API_URL & TOKEN are configured."""
    api_url = os.getenv("WHATSAPP_API_URL", "").strip()
    token = os.getenv("WHATSAPP_API_TOKEN", "").strip()
    if not api_url or not token or not to_phone:
        return False

    for attempt in range(2):
        try:
            resp = httpx.post(
                api_url,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json={
                    "messaging_product": "whatsapp",
                    "to": to_phone,
                    "type": "text",
                    "text": {"body": message},
                },
                timeout=8.0,
            )
            if resp.status_code < 300:
                return True
        except Exception as exc:
            logger.warning("WhatsApp dispatch attempt %s failed: %s", attempt + 1, exc)
    return False
