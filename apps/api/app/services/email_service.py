import logging
import smtplib
from email.message import EmailMessage
from app.core.config import get_settings

logger = logging.getLogger("nova.email")


class EmailDeliveryError(Exception):
    pass


def send_email(to_email: str, subject: str, body: str) -> bool:
    """Send email via configured SMTP server.

    Returns True when dispatched via SMTP, False in development when SMTP is unconfigured.
    Never logs verification/reset tokens or sensitive URLs.
    """
    s = get_settings()
    if not s.smtp_host:
        if s.env.strip().lower() == "development":
            logger.info("[DEV EMAIL CAPTURE] SMTP not configured; email '%s' was NOT sent.", subject)
            return False
        raise EmailDeliveryError("Email provider is not configured.")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = s.email_from
    msg["To"] = to_email
    msg.set_content(body)
    try:
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=10) as server:
            server.starttls()
            if s.smtp_user and s.smtp_password:
                server.login(s.smtp_user, s.smtp_password)
            server.send_message(msg)
        return True
    except (smtplib.SMTPException, OSError) as exc:
        logger.error("SMTP delivery failed for subject '%s'.", subject)
        raise EmailDeliveryError("Failed to dispatch email.") from exc
