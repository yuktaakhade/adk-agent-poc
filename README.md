# GitHub Branch Notifier

Google ADK agent deployed to **Google Cloud Run**. It listens for GitHub `create` webhook events and posts a Slack notification whenever a new branch is created.

```
GitHub (create branch)
        │
        ▼
Cloud Run  /webhook/github
  · verify X-Hub-Signature-256
  · accept create + ref_type=branch only
        │
        ▼
ADK agent tool: send_slack_notification
        │
        ▼
Slack Incoming Webhook → channel
```

## Project layout

```
github-branch-notifier/
├── github_branch_notifier/
│   ├── __init__.py
│   └── agent.py          # ADK root_agent + Slack tool
├── main.py               # FastAPI webhook service
├── webhook_security.py   # HMAC + event filtering
├── tests/
├── Dockerfile
├── deploy.sh / deploy.ps1
├── requirements.txt
└── .env.example
```

## Naming

| Layer | Name | Convention |
|-------|------|------------|
| Python package / agent | `github_branch_notifier` | snake_case |
| Cloud Run service | `adk-github-slack-agent` | kebab-case (live service; keep to preserve webhook URL) |
| Display name | GitHub Branch Notifier | Title Case |

## Prerequisites

- Python 3.10+
- Google Cloud project with Cloud Run and Cloud Build enabled
- `gcloud` CLI authenticated (`gcloud auth login`)
- Slack Incoming Webhook URL
- GitHub repo admin access (to register the webhook)
- Optional: `GOOGLE_API_KEY` for interactive ADK agent runs (`adk run`)

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` with your Slack webhook URL and GitHub webhook secret.

Start the server:

```powershell
uvicorn main:app --reload --port 8080
```

Health check: `http://localhost:8080/health`

Optional interactive agent (ADK CLI):

```powershell
adk run github_branch_notifier
```

## Tests

```powershell
pytest tests/ -q
```

## Deploy to Cloud Run

### PowerShell

```powershell
$env:SLACK_WEBHOOK_URL = "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
$env:GITHUB_WEBHOOK_SECRET = "your-strong-secret"
$env:GOOGLE_CLOUD_PROJECT = "your-gcp-project-id"
# optional:
# $env:GOOGLE_API_KEY = "your-key"
# $env:REGION = "us-central1"

.\deploy.ps1
```

### Bash / Cloud Shell

```bash
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
export GITHUB_WEBHOOK_SECRET="your-strong-secret"
export GOOGLE_CLOUD_PROJECT="your-gcp-project-id"
chmod +x deploy.sh
./deploy.sh
```

Or deploy directly:

```bash
gcloud run deploy adk-github-slack-agent \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "SLACK_WEBHOOK_URL=...,GITHUB_WEBHOOK_SECRET=..."
```

After deploy, use:

`https://<CLOUD-RUN-URL>/webhook/github`

## Configure the GitHub webhook

1. Repository → **Settings** → **Webhooks** → **Add webhook**
2. **Payload URL**: `https://<CLOUD-RUN-URL>/webhook/github`
3. **Content type**: `application/json`
4. **Secret**: same value as `GITHUB_WEBHOOK_SECRET`
5. Events: **Let me select individual events** → enable **Branch or tag creation**
6. Save

GitHub will send a `ping` (acknowledged) and later `create` events. Only `ref_type=branch` triggers Slack.

## Environment variables

| Variable | Required | Purpose |
|----------|----------|---------|
| `SLACK_WEBHOOK_URL` | Yes (prod) | Slack Incoming Webhook |
| `GITHUB_WEBHOOK_SECRET` | Yes (prod) | HMAC signature verification |
| `GOOGLE_API_KEY` | Optional | Gemini for interactive ADK runs |
| `GEMINI_MODEL` | Optional | Defaults to `gemini-2.5-flash` |
| `PORT` | Optional | Defaults to `8080` (Cloud Run sets this) |
