# Dispatch — Bulk CSV Emailer

A clean, self-hosted **FastAPI + Pandas** bulk email tool. Upload a CSV of contacts, personalize subject and HTML body with `{name}`, preview every recipient's email live, test in **Test Mode**, or send via **SMTP TLS** using your own sender credentials.

## Features

- **Multi-user safe:** Anyone using the deployed app enters their own Sender Email and App Password per request (never saved on the server).
- **CSV Upload & Sample:** Upload any `.csv` with `name` and `email` columns, or download `sample_recipients.csv`.
- **Live Per-Recipient Preview:** Switch between loaded contacts to verify `{name}` personalization before sending.
- **Test Mode & Attachments:** Simulate a campaign safely in Test Mode, or send real emails with optional file attachments and 2-attempt retry handling.

## Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --reload
```

Open <http://localhost:8000>.

## Deploy (Render / Railway / Azure Container Apps)

Includes a `Dockerfile` and `/health` endpoint:
- **Start command (without Docker):** `uvicorn app:app --host 0.0.0.0 --port $PORT`
- **Docker:** `docker build -t dispatch-emailer . && docker run -p 8000:8000 dispatch-emailer`
