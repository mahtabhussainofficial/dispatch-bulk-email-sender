import logging
import os
import smtplib
import tempfile
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

LOG_FILE = (
    Path(tempfile.gettempdir()) / "email_delivery.log"
    if os.getenv("VERCEL")
    else Path(__file__).resolve().parent / "email_delivery.log"
)

_handlers: list[logging.Handler] = [logging.StreamHandler()]
try:
    _handlers.append(logging.FileHandler(str(LOG_FILE)))
except OSError:
    pass

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=_handlers,
)

DEFAULT_SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
DEFAULT_SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
ENV_SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")
ENV_SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "")

DEFAULT_SUBJECT = "Quick update for {name}"
DEFAULT_BODY = """<p>Hi {name},</p>
<p>Just following up to confirm your details have been updated in our system.</p>
<p>Reply directly to this email if you need any changes.</p>"""


def render_email_html(recipient_name: str, body_html: str = DEFAULT_BODY, sender_name: str = "") -> str:
    safe_body = body_html.replace("{name}", recipient_name)
    sign_off = sender_name or "Team"
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8" />
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background-color: #f4f4f5; padding: 24px; margin: 0; }}
    .card {{ max-width: 560px; margin: 0 auto; background-color: #ffffff; padding: 28px; border-radius: 8px; border: 1px solid #e4e4e7; }}
    p {{ color: #3f3f46; line-height: 1.6; font-size: 14px; margin: 0 0 12px; }}
    .footer {{ margin-top: 24px; padding-top: 16px; border-top: 1px solid #e4e4e7; font-size: 12px; color: #71717a; }}
  </style>
</head>
<body>
  <div class="card">
    {safe_body}
    <div class="footer">
      Regards,<br><strong>{sign_off}</strong>
    </div>
  </div>
</body>
</html>"""


def create_email(
    recipient_name: str,
    recipient_email: str,
    sender_email: str,
    subject_template: str = DEFAULT_SUBJECT,
    body_html: str = DEFAULT_BODY,
    attachment_path: str | None = None,
) -> MIMEMultipart:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject_template.replace("{name}", recipient_name)
    msg["From"] = sender_email
    msg["To"] = recipient_email

    html_content = render_email_html(recipient_name, body_html, sender_email)
    msg.attach(MIMEText(html_content, "html"))

    if attachment_path and os.path.exists(attachment_path):
        filename = os.path.basename(attachment_path)
        with open(attachment_path, "rb") as attachment:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f"attachment; filename={filename}")
            msg.attach(part)

    return msg


def load_recipients(csv_file_path: str | Path) -> list[dict]:
    df = pd.read_csv(csv_file_path)
    df.columns = [str(c).strip().lower() for c in df.columns]
    if "name" not in df.columns or "email" not in df.columns:
        raise ValueError("CSV must contain 'name' and 'email' columns.")

    recipients = []
    for _, row in df.dropna(subset=["name", "email"]).iterrows():
        name = str(row["name"]).strip()
        email = str(row["email"]).strip()
        if name and email:
            recipients.append({"name": name, "email": email})
    return recipients


def send_bulk_emails(
    csv_file_path: str | Path,
    subject_template: str = DEFAULT_SUBJECT,
    body_html: str = DEFAULT_BODY,
    attachment_file: str | None = None,
    dry_run: bool = False,
    smtp_server: str | None = None,
    smtp_port: int | None = None,
    sender_email: str | None = None,
    sender_password: str | None = None,
) -> dict:
    recipients = load_recipients(csv_file_path)
    results = []
    success_count = 0
    failure_count = 0

    active_sender = (sender_email or ENV_SENDER_EMAIL).strip()
    active_password = (sender_password or ENV_SENDER_PASSWORD).strip()
    active_server = (smtp_server or DEFAULT_SMTP_SERVER).strip()
    active_port = int(smtp_port or DEFAULT_SMTP_PORT)

    if dry_run:
        for item in recipients:
            results.append({**item, "status": "simulated", "detail": "Dry run — not sent"})
            success_count += 1
        return {
            "total": len(recipients),
            "sent": success_count,
            "failed": 0,
            "dry_run": True,
            "results": results,
        }

    if not active_sender or not active_password:
        raise RuntimeError(
            "Enter your Sender Email and App Password (or enable Test Mode) before sending."
        )

    server = smtplib.SMTP(active_server, active_port, timeout=20)
    try:
        server.starttls()
        server.login(active_sender, active_password)

        for item in recipients:
            name, email = item["name"], item["email"]
            msg = create_email(
                name, email, active_sender, subject_template, body_html, attachment_file
            )
            retries = 2
            for attempt in range(1, retries + 1):
                try:
                    server.sendmail(active_sender, email, msg.as_string())
                    logging.info(f"SUCCESS: Email sent to {email}")
                    success_count += 1
                    results.append({**item, "status": "sent", "detail": "Delivered"})
                    break
                except Exception as exc:
                    if attempt == retries:
                        logging.error(f"FAILURE: Could not send to {email}: {exc}")
                        failure_count += 1
                        results.append({**item, "status": "failed", "detail": str(exc)})
    finally:
        server.quit()

    return {
        "total": len(recipients),
        "sent": success_count,
        "failed": failure_count,
        "dry_run": False,
        "results": results,
    }


if __name__ == "__main__":
    summary = send_bulk_emails("recipients.csv", dry_run=True)
    print(f"Total: {summary['total']} | Sent: {summary['sent']} | Failed: {summary['failed']}")
