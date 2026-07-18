"""Notification stub: emails the user a call summary, or logs it.

If SMTP_HOST is unset we just log to the console — enough for the demo.
"""

import logging
import smtplib
from email.message import EmailMessage

from app.config import get_settings

logger = logging.getLogger("middleman.notifications")


def notify_user(email: str, subject: str, body: str) -> None:
    """Sends an email if SMTP is configured, otherwise logs the message."""
    settings = get_settings()
    if not settings.smtp_host:
        logger.info("NOTIFY %s | %s\n%s", email, subject, body)
        return

    msg = EmailMessage()
    msg["From"] = settings.notify_from
    msg["To"] = email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        server.starttls()
        if settings.smtp_user:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)


def call_summary_body(claim_id: int, outcome: dict, link: str) -> str:
    """Formats the post-call summary email body from a parsed outcome."""
    lines = [
        f"Update on your claim #{claim_id}:",
        "",
        outcome.get("summary") or outcome.get("user_summary") or "Your call has completed.",
        "",
        f"Status: {outcome.get('status') or outcome.get('outcome') or 'in progress'}",
    ]
    if outcome.get("reference_number") or outcome.get("claim_reference"):
        lines.append(f"Reference: {outcome.get('reference_number') or outcome.get('claim_reference')}")
    if outcome.get("follow_up_date") or outcome.get("timeline"):
        lines.append(f"Next: {outcome.get('follow_up_date') or outcome.get('timeline')}")
    lines += ["", f"Full details: {link}"]
    return "\n".join(lines)
