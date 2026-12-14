from pathlib import Path
import tempfile
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates

from email_sender import (
    DEFAULT_BODY,
    DEFAULT_SMTP_PORT,
    DEFAULT_SMTP_SERVER,
    DEFAULT_SUBJECT,
    load_recipients,
    render_email_html,
    send_bulk_emails,
)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CSV = BASE_DIR / "recipients.csv"

app = FastAPI(title="Dispatch — Bulk Email Tool")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    recipients = load_recipients(DEFAULT_CSV) if DEFAULT_CSV.exists() else []
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "recipients": recipients,
            "default_subject": DEFAULT_SUBJECT,
            "default_body": DEFAULT_BODY,
            "default_smtp_server": DEFAULT_SMTP_SERVER,
            "default_smtp_port": DEFAULT_SMTP_PORT,
        },
    )


@app.get("/api/sample-csv", response_class=PlainTextResponse)
def sample_csv():
    content = "name,email\nAli Raza,ali@example.com\nSara Khan,sara@example.com\n"
    return PlainTextResponse(
        content=content,
        headers={"Content-Disposition": "attachment; filename=sample_recipients.csv"},
    )


@app.post("/api/preview-csv")
async def preview_csv(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    content = await file.read()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        recipients = load_recipients(tmp_path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        tmp_path.unlink(missing_ok=True)

    return {"count": len(recipients), "recipients": recipients}


@app.post("/api/preview-email")
async def preview_email(
    name: str = Form("Ali"),
    subject: str = Form(DEFAULT_SUBJECT),
    body_html: str = Form(DEFAULT_BODY),
    sender_email: str = Form(""),
):
    return {
        "subject": subject.replace("{name}", name),
        "html": render_email_html(name, body_html, sender_email.strip()),
    }


@app.post("/api/send")
async def trigger_send(
    subject: str = Form(DEFAULT_SUBJECT),
    body_html: str = Form(DEFAULT_BODY),
    dry_run: bool = Form(True),
    sender_email: str = Form(""),
    sender_password: str = Form(""),
    smtp_server: str = Form(DEFAULT_SMTP_SERVER),
    smtp_port: int = Form(DEFAULT_SMTP_PORT),
    csv_file: UploadFile | None = File(None),
    attachment: UploadFile | None = File(None),
):
    tmp_csv_path: Path | None = None
    tmp_att_path: Path | None = None

    try:
        if csv_file and csv_file.filename:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
                tmp.write(await csv_file.read())
                tmp_csv_path = Path(tmp.name)
            csv_target = tmp_csv_path
        else:
            if not DEFAULT_CSV.exists():
                raise HTTPException(status_code=400, detail="Please upload a CSV file.")
            csv_target = DEFAULT_CSV

        if attachment and attachment.filename:
            suffix = Path(attachment.filename).suffix
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(await attachment.read())
                tmp_att_path = Path(tmp.name)

        summary = send_bulk_emails(
            csv_file_path=csv_target,
            subject_template=subject,
            body_html=body_html,
            attachment_file=str(tmp_att_path) if tmp_att_path else None,
            dry_run=dry_run,
            smtp_server=smtp_server,
            smtp_port=smtp_port,
            sender_email=sender_email,
            sender_password=sender_password,
        )
        return summary
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if tmp_csv_path:
            tmp_csv_path.unlink(missing_ok=True)
        if tmp_att_path:
            tmp_att_path.unlink(missing_ok=True)
