# GitHub Branch Notifier POC Guide

## What this POC does

This service receives GitHub webhook events and posts a Slack notification when a new branch is created.

Flow:

1. GitHub sends `POST /webhook/github` with event `create`.
2. Service verifies `X-Hub-Signature-256` if `GITHUB_WEBHOOK_SECRET` is configured.
3. Service checks `ref_type == branch`.
4. Service sends a formatted Slack message through `SLACK_WEBHOOK_URL`.

## Components

- `main.py`
  - FastAPI app
  - Endpoints: `/`, `/health`, `/webhook/github`
- `webhook_security.py`
  - Signature verification and event filtering
- `github_branch_notifier/agent.py`
  - ADK agent and Slack send tool
- `Dockerfile`
  - Container entrypoint: `uvicorn main:app`

## Current live configuration snapshot

- Cloud Run service: `github-branch-notifier`
- Cloud Run URL: `https://github-branch-notifier-plp3zzbtgq-uc.a.run.app`
- GitHub webhook URL: `https://github-branch-notifier-987650370740.us-central1.run.app/webhook/github`
- GitHub webhook event: `create`
- Latest webhook deliveries: `200 OK`

## Environment variables

Use `.env.example` as template.

- `SLACK_WEBHOOK_URL`
  - Required for real Slack notifications.
  - If missing, app returns `simulated` in result and logs warning.
- `GITHUB_WEBHOOK_SECRET`
  - Recommended for security.
  - If missing, signature verification is skipped in current code.
- `GEMINI_MODEL`
  - Optional (default: `gemini-2.5-flash`).
- `GOOGLE_API_KEY`
  - Optional for local interactive ADK usage.
- `PORT`
  - Set by Cloud Run automatically.

## GitHub webhook setup

Repository: `yuktaakhade/github-branch-notifier`

1. Go to Settings -> Webhooks -> Add/Edit webhook.
2. Payload URL: `<cloud-run-url>/webhook/github`.
3. Content type: `application/json`.
4. Secret: same as `GITHUB_WEBHOOK_SECRET` (if using signature verification).
5. Select event: `Branch or tag creation` (`create`).

## Slack setup

1. Create Slack Incoming Webhook in the desired channel.
2. Set that URL as `SLACK_WEBHOOK_URL` in Cloud Run env vars.
3. Trigger a branch creation and verify message in Slack.

## Deploy / update commands

```bash
gcloud run deploy github-branch-notifier \
  --source . \
  --project cybage-devops \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "SLACK_WEBHOOK_URL=...,GITHUB_WEBHOOK_SECRET=...,GEMINI_MODEL=gemini-2.5-flash"
```

## Health checks

- `GET /health` should return `{ "status": "healthy" }`
- GitHub webhook delivery page should show `200 OK`
- Cloud Run logs should show `Sent Slack notification ...`

## Troubleshooting

- 401 from webhook delivery:
  - Secret mismatch between GitHub and Cloud Run `GITHUB_WEBHOOK_SECRET`.
- 403 from Cloud Run URL:
  - Missing public invoke permission (`allUsers` invoker).
- 200 delivery but no Slack message:
  - Wrong Slack webhook URL or different workspace/channel.

## Notes

- Current code allows missing `GITHUB_WEBHOOK_SECRET` (dev-friendly, less secure).
- For production, keep secret non-empty and matching in both GitHub + Cloud Run.
