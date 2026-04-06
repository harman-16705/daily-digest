"""
email_sender.py — Stage 5: Email delivery via Resend API.

Resend is a developer-first email service with a generous free tier
(3000 emails/month). No credit card required for free tier.
Sign up at: https://resend.com
"""
import logging
import resend

from .config import cfg

log = logging.getLogger(__name__)


def send_digest_email(html_content: str, plain_text: str, subject: str = None) -> bool:
    """
    Sends the digest email via Resend API.

    Args:
        html_content : Full HTML string (from email_template.build_email_html)
        plain_text   : Fallback plain text (from email_template.build_plain_text)
        subject      : Email subject (defaults to cfg.subject)

    Returns:
        True if sent successfully, False otherwise.
    """
    resend.api_key = cfg.resend_api_key
    email_subject = subject or cfg.subject

    try:
        params: resend.Emails.SendParams = {
            "from":    cfg.from_email,
            "to":      [cfg.to_email],
            "subject": email_subject,
            "html":    html_content,
            "text":    plain_text,
        }

        response = resend.Emails.send(params)

        if response and response.get("id"):
            log.info(f"Email sent successfully! ID: {response['id']}")
            log.info(f"  To:      {cfg.to_email}")
            log.info(f"  Subject: {email_subject}")
            return True
        else:
            log.error(f"Resend returned unexpected response: {response}")
            return False

    except resend.exceptions.ResendError as e:
        log.error(f"Resend API error: {e}")
        return False
    except Exception as e:
        log.error(f"Unexpected error sending email: {e}")
        return False


def save_email_preview(html_content: str, path: str = "digest_preview.html") -> None:
    """
    Save the HTML email to a file for local preview.
    Useful during development — open in browser to check design.
    """
    with open(path, "w", encoding="utf-8") as f:
        f.write(html_content)
    log.info(f"Email preview saved to: {path}")
    print(f"\n  Preview saved → open in browser: {path}\n")
