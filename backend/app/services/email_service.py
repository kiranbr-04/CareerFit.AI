"""Email delivery service using real SMTP when configured, with secure dev link previews."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


def send_auth_email(
    *,
    to_email: str,
    subject: str,
    body_text: str,
    action_url: str,
    raw_token: str,
) -> Optional[dict]:
    """
    Send an authentication email via SMTP when SMTP_HOST is configured.
    In development mode without SMTP credentials, returns a preview dict so users
    can verify or reset locally without external email infrastructure.
    """
    settings = get_settings()
    if settings.smtp_host.strip():
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from
        msg["To"] = to_email
        msg.set_content(f"{body_text}\n\n{action_url}\n")

        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
                if settings.smtp_use_tls:
                    server.starttls()
                if settings.smtp_user.strip() and settings.smtp_password:
                    server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(msg)
            logger.info("Dispatched SMTP email '%s' to %s.", subject, to_email)
            return None
        except Exception as exc:
            logger.warning("SMTP send failed (%s).", type(exc).__name__)
            if settings.app_env != "development":
                raise RuntimeError("Unable to deliver authentication email via SMTP.") from exc

    logger.info("Development email preview for '%s': %s", subject, action_url)
    if settings.app_env == "development":
        return {"preview_url": action_url, "preview_token": raw_token}
    return None
