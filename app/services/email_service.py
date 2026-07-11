import smtplib
from email.message import EmailMessage
import logging
from app.config import get_config

logger = logging.getLogger("email")

def send_verification_email(to_email, username, verification_url):
    """Send a simple verification email using SMTP settings from config."""
    cfg = get_config()
    host = cfg.SMTP_HOST
    port = cfg.SMTP_PORT
    user = cfg.SMTP_USER
    password = cfg.SMTP_PASSWORD
    mail_from = cfg.SMTP_FROM

    if not host or not user or not password:
        logger.warning("SMTP not configured; cannot send verification email")
        return False

    msg = EmailMessage()
    msg["Subject"] = "Verify your email"
    msg["From"] = mail_from
    msg["To"] = to_email
    msg.set_content(f"Hi {username},\n\nPlease verify your email by clicking the link below:\n{verification_url}\n\nIf you did not create an account, you can ignore this message.\n")

    try:
        with smtplib.SMTP(host, port) as smtp:
            smtp.starttls()
            smtp.login(user, password)
            smtp.send_message(msg)
        logger.info(f"Sent verification email to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send verification email: {e}", exc_info=True)
        return False
