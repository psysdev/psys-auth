import logging
from app.core.config import settings
import httpx
logger = logging.getLogger(__name__)

class EmailDeliveryError(Exception):
    pass

def send_email(
    recipient: str,
    subject: str,
    html_body:str,
    text_body: str
):
    if not settings.resend_api_key or not settings.email_from:
        raise EmailDeliveryError("Email provider is not configured!")

    api_key = settings.resend_api_key.get_secret_value()

    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization":f"Bearer {api_key}",
                "Content-Type":"application/json"
            },
            json={
                "from":settings.email_from,
                "to":[recipient],
                "subject": subject,
                "html": html_body,
                "text": text_body
            },
            timeout = 15.0
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        status_code = (
            exc.response.status_code
            if isinstance(exc, httpx.HTTPStatusError)
            else None
        )
        logger.warning(
            "Resend Deliver failed. HTTP Status: %s",
            status_code
        )
        raise EmailDeliveryError(
            "Unable to send email"
        ) from exc

def create_frontend_link(path:str,link:str)->str:
    if not settings.frontend_url:
        raise EmailDeliveryError("Frontend URL is not configured")
    
    return(
        f"{settings.frontend_url.rstrip('/')}"
        f"/{path}#token={token}"
    )

def send_verification_email(
    recipient:str,
    token:str
):
    link = escape(
        create_frontend_link("verify-email",token),
        quote=True
    )
    send_email(
        recipient=recipient,
        subject='Verify your PSYS account',
        html_body=f"""
        <h2>Verify your email address</h2>
        <p>Thank you for registering with PSYS.</p>
        <p>Click below to verify your email address:</p>
        <p><a href="{link}">Verify email</a></p>
        <p>This link expires in 24 hours.</p>
        <p>If you did not register, ignore this email.</p>
        """,
        text_body=f"""
        Verify your PSYS account:
        {link}
        This link expires in 24 hours.
        If you did not register, ignore this email.
        """
    )

def send_password_reset_email(
    recipient: str,
    token: str
):
    link = escape(
        create_frontend_link("reset-password",token),
        quote=True
    )
    send_email(
        recipient=recipient,
        subject="Reset your PSYS password",
        html_body=f"""
        <h2>Password reset requested</h2>
        <p>Click below to reset your password</p>
        <p><a href="{link}">Reset password</a></p>
        <p>This link expires in 30 minutes.</p>
        <p>If you did not request this, ignore this email.</p>
        """,
        text_body=f"""
        Reset your PSYS password:
        {link}
        This link expires in 30 minutes.
        If you did not request this, ignore this email.
        """
    )