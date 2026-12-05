"""Send the OTP email. If SMTP is not configured, the code is only printed in the terminal (development)."""

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger("vetsight.email")


class EmailDeliveryError(Exception):
    """Raised when SMTP is configured but the email could not be sent."""


def send_otp_email(to_email: str, otp: str, minutes: int) -> None:
    settings = get_settings()

    if not settings.smtp_host:
        # Development mode: no real email, show the code in the terminal instead.
        print(f"[DEV] OTP for {to_email}: {otp} (valid for {minutes} minutes)", flush=True)
        return

    msg = EmailMessage()
    msg["Subject"] = "VetSight AI verification code"
    msg["From"] = settings.smtp_from
    msg["To"] = to_email
    msg.set_content(
        f"Your VetSight AI verification code is: {otp}\n\n"
        f"It is valid for {minutes} minutes. If you did not request this, you can ignore this email."
    )

    try:
        if settings.smtp_port == 465:
            server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15)
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
            server.starttls()
        with server:
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
    except Exception as exc:  # network error, wrong password, blocked port, ...
        logger.error("Could not send OTP email: %s", exc)
        raise EmailDeliveryError(str(exc)) from exc
