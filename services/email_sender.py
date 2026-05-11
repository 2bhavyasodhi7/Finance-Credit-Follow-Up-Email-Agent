"""Email sender -- dry-run (default) or real SMTP dispatch."""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


class EmailSender:
    def send(self, to_email: str, subject: str, body: str, 
             sender_name: str = None) -> tuple[bool, str]:
        raise NotImplementedError


class DryRunSender(EmailSender):
    """Simulates sending -- logs everything, sends nothing."""

    def __init__(self):
        self.sent_log = []

    def send(self, to_email: str, subject: str, body: str,
             sender_name: str = None) -> tuple[bool, str]:
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "to": to_email,
            "from": sender_name or config.SENDER_NAME,
            "subject": subject,
            "body_preview": body[:200] + "..." if len(body) > 200 else body,
            "mode": "DRY-RUN (simulated)",
        }
        self.sent_log.append(log_entry)

        print("\n" + "=" * 70)
        print("DRY-RUN EMAIL (Not Actually Sent)")
        print("=" * 70)
        print(f"  To:      {to_email}")
        print(f"  From:    {sender_name or config.SENDER_NAME} <{config.SENDER_EMAIL}>")
        print(f"  Subject: {subject}")
        print(f"  Time:    {log_entry['timestamp']}")
        print("-" * 70)
        print(body)
        print("=" * 70 + "\n")

        return True, "Dry-Run: Email logged successfully (not sent)"


class SMTPSender(EmailSender):
    """Real SMTP sender -- requires credentials in .env."""

    def send(self, to_email: str, subject: str, body: str,
             sender_name: str = None) -> tuple[bool, str]:
        try:
            msg = MIMEMultipart('alternative')
            msg['From'] = f"{sender_name or config.SENDER_NAME} <{config.SENDER_EMAIL}>"
            msg['To'] = to_email
            msg['Subject'] = subject

            text_part = MIMEText(body, 'plain', 'utf-8')
            html_body = body.replace('\n', '<br>')
            html_part = MIMEText(f"<html><body>{html_body}</body></html>", 'html', 'utf-8')

            msg.attach(text_part)
            msg.attach(html_part)

            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
                server.starttls()
                server.login(config.SMTP_USERNAME, config.SMTP_PASSWORD)
                server.send_message(msg)

            return True, "Email sent successfully via SMTP"

        except smtplib.SMTPAuthenticationError:
            return False, "SMTP authentication failed -- check credentials"
        except smtplib.SMTPRecipientsRefused:
            return False, f"Recipient refused: {to_email}"
        except Exception as e:
            return False, f"SMTP error: {str(e)}"


def get_email_sender() -> EmailSender:
    """Returns DryRunSender or SMTPSender based on config."""
    if config.DRY_RUN_MODE:
        return DryRunSender()
    else:
        return SMTPSender()
