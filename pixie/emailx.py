"""Email sending via SMTP (Gmail, Outlook, or any provider)."""
import logging
import smtplib
from email.mime.text import MIMEText
from email.utils import formataddr

from . import business, config

log = logging.getLogger("pixie.email")


def send_email(to: str, subject: str, body: str) -> str:
    if not business.email_configured():
        return (
            "EMAIL_NOT_CONFIGURED: set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS in .env "
            "(for Gmail: smtp.gmail.com, port 587, and an App Password from "
            "myaccount.google.com/apppasswords)"
        )
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = formataddr(("PIXIE", config.SMTP_USER))
    msg["To"] = to
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as server:
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASS)
            server.send_message(msg)
    except Exception as exc:
        log.warning("send failed: %s", exc)
        return f"SEND_FAILED: {exc}"
    return f"email sent to {to}: '{subject}'"
