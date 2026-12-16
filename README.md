# Dispatch — Bulk CSV Emailer

Dispatch is a lightweight, self-hosted bulk email application built with **FastAPI**. It provides a clean web workspace for uploading recipient lists, personalizing messages, previewing emails per contact, and sending campaigns through your own SMTP account.

The application is designed for simple, controlled outreach workflows where you want full ownership of sender credentials and deployment.

## Overview

- Upload a CSV of recipients (`name`, `email`) or use the included sample data.
- Compose an HTML email template with `{name}` personalization.
- Preview the rendered subject and message for each recipient before sending.
- Run a **Dry Run** to simulate delivery without sending mail.
- Send real emails via **SMTP (TLS)** with optional file attachments.
- Use per-request sender credentials (not stored on the server).

## Key Features

- **Web-based campaign workspace** — Simple UI for managing recipients, message content, and delivery.
- **CSV import** — Upload a `.csv` file with required `name` and `email` columns.
- **Sample CSV download** — Built-in endpoint to download a ready-to-use sample file.
- **Live personalization preview** — See the final subject and HTML body for each recipient.
- **Dry Run mode** — Validate a campaign safely before sending.
- **SMTP delivery** — Send messages through configurable SMTP host/port (defaults to Gmail SMTP).
- **Attachment support** — Include a single file attachment per campaign.
- **Per-recipient delivery report** — View status (`simulated`, `sent`, `failed`) after execution.
- **Retry handling** — Delivery attempts are retried up to 2 times per recipient during live sends.
- **Health check endpoint** — `/health` endpoint for deployment monitoring.

## Tech Stack

- **Backend:** FastAPI, Uvicorn
- **Templating/UI:** Jinja2, Tailwind CSS (CDN), Vanilla JavaScript
- **Data handling:** Pandas
- **Email delivery:** Python `smtplib`, `email.mime`
- **Configuration:** `python-dotenv`

## Project Structure

```text
.
├── app.py                 # FastAPI app, routes, request handling
├── email_sender.py        # Recipient loading, email rendering, SMTP sending logic
├── templates/
│   └── index.html         # Web UI
├── recipients.csv         # Default/sample recipient list
├── requirements.txt       # Python dependencies
├── Dockerfile             # Container image definition
├── render.yaml            # Render deployment configuration
├── vercel.json            # Vercel deployment configuration
├── .env.example           # Example environment variables
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10+ (Python 3.12 recommended)
- An SMTP-enabled email account
- For Gmail: a Google App Password (recommended instead of your normal account password)

### 1. Clone and enter the project

```bash
git clone <your-repository-url>
cd "EMAIL AUTOMATION SYSTEM"
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables (optional)

Copy the example file and update values as needed:

```bash
cp .env.example .env
```

Example `.env`:

```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=your-email@gmail.com
SENDER_PASSWORD=your-16-char-app-password
```

> **Note:** The web UI accepts sender credentials per request. Environment credentials are used as a fallback by the sending logic when request credentials are not provided.

### 5. Run the application

```bash
uvicorn app:app --reload
```

Open: [http://localhost:8000](http://localhost:8000)

## Usage

1. **Enter sender details**  
   Provide the sender email and app password in the UI. You can also adjust SMTP host/port if needed.

2. **Load recipients**  
   Upload a CSV file with `name` and `email` columns, or use the default `recipients.csv` included in the project.

3. **Compose your message**  
   Set the subject and HTML body. Use `{name}` anywhere in the subject/body for personalization.

4. **Preview**  
   Use the recipient selector to confirm the rendered email for each contact.

5. **Test or send**  
   - **Dry Run:** Simulates delivery and generates a report without sending emails.
   - **Live Send:** Sends emails through the configured SMTP server.

6. **Review delivery report**  
   Check per-recipient status and details after the campaign completes.

## CSV Format

The recipient CSV must contain these columns:

- `name`
- `email`

Example:

```csv
name,email
Ali Raza,ali@example.com
Sara Khan,sara@example.com
```

You can also download a sample file from:

- `GET /api/sample-csv`

## API Endpoints

| Method | Endpoint             | Description |
|--------|----------------------|-------------|
| `GET`  | `/`                  | Renders the web workspace |
| `GET`  | `/health`            | Health check (`{"status":"ok"}`) |
| `GET`  | `/api/sample-csv`    | Downloads a sample recipient CSV |
| `POST` | `/api/preview-csv`   | Uploads and validates a CSV, returns parsed recipients |
| `POST` | `/api/preview-email` | Renders a personalized subject/body preview |
| `POST` | `/api/send`          | Runs a dry run or sends a campaign via SMTP |

### `POST /api/send` (form fields)

| Field             | Type      | Description |
|-------------------|-----------|-------------|
| `subject`         | string    | Email subject template (supports `{name}`) |
| `body_html`       | string    | HTML body template (supports `{name}`) |
| `dry_run`         | boolean   | `true` to simulate, `false` to send |
| `sender_email`    | string    | Sender email address |
| `sender_password` | string    | SMTP/App password |
| `smtp_server`     | string    | SMTP host (default: `smtp.gmail.com`) |
| `smtp_port`       | integer   | SMTP port (default: `587`) |
| `csv_file`        | file      | Optional CSV upload |
| `attachment`      | file      | Optional attachment |

## Deployment

### Docker

Build and run locally with Docker:

```bash
docker build -t dispatch-emailer .
docker run -p 8000:8000 -e PORT=8000 dispatch-emailer
```

Then open [http://localhost:8000](http://localhost:8000).

> The included `Dockerfile` defaults to port `7860` when `PORT` is not set (useful for platforms that expect that convention). Override with `-e PORT=...` as needed.

### Render

This repository includes a `render.yaml` for Render deployment.

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn app:app --host 0.0.0.0 --port $PORT`
- **Health check path:** `/health`

### Vercel

A `vercel.json` configuration is included for Python deployment on Vercel.

> **Note:** Serverless environments may impose execution time limits. For larger campaigns or long-running SMTP operations, a container or persistent web service (e.g., Render, Railway, Azure Container Apps) is generally more reliable.

### Generic (No Docker)

Run with:

```bash
uvicorn app:app --host 0.0.0.0 --port $PORT
```

## Security & Operational Notes

- **Credentials are not persisted by the app.** Sender email/password are passed per request from the UI.
- **Use app passwords where possible.** For Gmail, enable 2-Step Verification and create an App Password.
- **Validate recipients before live sends.** Use Dry Run mode to confirm template rendering and recipient parsing.
- **Logging:** Delivery logs are written to `email_delivery.log` (or the system temp directory on Vercel).
- **SMTP/provider limits apply.** Your email provider may enforce rate limits, sending quotas, or anti-spam restrictions.

## Troubleshooting

- **"CSV must contain 'name' and 'email' columns."**  
  Ensure the CSV header includes both required columns (case-insensitive).

- **Authentication errors during send**  
  Confirm the sender email, app password, SMTP host, and port are correct. For Gmail, use an App Password.

- **No recipients loaded**  
  Upload a valid CSV or ensure `recipients.csv` exists in the project root.

- **Attachment or send failures for some contacts**  
  Check the Delivery Report details returned by the app and review `email_delivery.log`.

## License

No license file is currently included in this repository. Add a `LICENSE` file if you plan to distribute or open-source this project.
