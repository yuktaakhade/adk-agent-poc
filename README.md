# GitHub Branch Notifier

Google ADK agent on **Cloud Run**. Listens for GitHub `create` webhook events and posts a Slack notification when a new branch is created.

```
GitHub (create branch) → Cloud Run /webhook/github → Slack
```

## Project layout

```
github-branch-notifier/
├── github_branch_notifier/   # ADK agent + Slack tool
├── main.py                   # FastAPI webhook service
├── webhook_security.py       # HMAC + event filtering
├── tests/
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload --port 8080
```

## Tests

```powershell
pytest tests/ -q
```

## Deploy to Cloud Run

```bash
gcloud run deploy github-branch-notifier \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "SLACK_WEBHOOK_URL=...,GITHUB_WEBHOOK_SECRET=...,GEMINI_MODEL=gemini-2.5-flash"
```

Webhook URL: `https://<CLOUD-RUN-URL>/webhook/github`

## GitHub webhook

1. **Settings** → **Webhooks** → **Add webhook**
2. Payload URL: Cloud Run URL + `/webhook/github`
3. Secret: same as `GITHUB_WEBHOOK_SECRET`
4. Events: **Branch or tag creation**

Only `ref_type=branch` triggers Slack.

## Environment variables

| Variable | Required | Purpose |
|----------|----------|---------|
| `SLACK_WEBHOOK_URL` | Yes | Slack Incoming Webhook |
| `GITHUB_WEBHOOK_SECRET` | Yes | HMAC signature verification |
| `GEMINI_MODEL` | Optional | Defaults to `gemini-2.5-flash` |
| `GOOGLE_API_KEY` | Optional | For `adk run` locally |
