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

## Webhook endpoint

`https://<CLOUD-RUN-URL>/webhook/github`
