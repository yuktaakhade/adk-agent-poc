# GitHub Branch Notifier

Google ADK agent on **Cloud Run**. It listens for GitHub `create` events and sends Slack notifications for new branches.

For full POC details and configuration, see `docs/POC_GUIDE.md`.

## Project layout

```
github-branch-notifier/
├── github_branch_notifier/   # ADK agent + Slack tool
├── main.py                   # FastAPI webhook service
├── webhook_security.py       # HMAC validation + event filtering
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

## Local run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload --port 8080
```

## Deploy (manual)

```bash
gcloud run deploy github-branch-notifier \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "SLACK_WEBHOOK_URL=...,GITHUB_WEBHOOK_SECRET=...,GEMINI_MODEL=gemini-2.5-flash"
```

## Required env vars

- `SLACK_WEBHOOK_URL`
- `GITHUB_WEBHOOK_SECRET` (optional in this code path, but recommended for security)

## Cloud SQL persistence (MySQL)

When Slack delivery succeeds, we store these fields in a MySQL table:

- `repo`, `branch`, `creator`
- `message` (Slack payload `text`)
- `status` (`success`)
- `created_at` (server timestamp)

Required env vars for Cloud Run:

- `DB_INSTANCE_CONNECTION_NAME`
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`
- `DB_TABLE` (optional; default `slack_notifications`)

Deploy with Cloud SQL connection:

```bash
gcloud run deploy github-branch-notifier \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --add-cloudsql-instances "$DB_INSTANCE_CONNECTION_NAME" \
  --set-env-vars "SLACK_WEBHOOK_URL=...,GITHUB_WEBHOOK_SECRET=...,DB_INSTANCE_CONNECTION_NAME=...,DB_NAME=...,DB_USER=...,DB_PASSWORD=...,DB_TABLE=slack_notifications,GEMINI_MODEL=gemini-2.5-flash"
```

## Webhook endpoint

`https://<CLOUD-RUN-URL>/webhook/github`
