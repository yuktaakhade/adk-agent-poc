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

---

## Next step: Store Slack notification fields in Cloud SQL (MySQL)

Goal: whenever Slack delivery succeeds, persist the data we send to Slack into a MySQL table.

### What gets stored (selected columns)

- `repo`
- `branch`
- `creator`
- `message` (Slack payload `text`)
- `status` (stored as `success` in this POC since we only save on Slack success)
- `created_at` (server timestamp)

### How it’s wired in code

- `main.py`
  - runs `init_slack_notifications_table()` at startup (no-op if DB env vars aren’t set)
- `github_branch_notifier/agent.py`
  - after `httpx` posts to Slack successfully (HTTP 200), inserts one row into Cloud SQL
- `db/slack_storage.py`
  - creates the table (`CREATE TABLE IF NOT EXISTS`)
  - inserts rows (`INSERT INTO slack_notifications ...`)

### Cloud Run + Cloud SQL deployment wiring

1. Provision a MySQL Cloud SQL instance and create a DB + user.
2. Deploy the service with Cloud SQL connectivity:

```bash
gcloud run deploy github-branch-notifier \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --add-cloudsql-instances "$DB_INSTANCE_CONNECTION_NAME" \
  --set-env-vars "SLACK_WEBHOOK_URL=...,DB_INSTANCE_CONNECTION_NAME=...,DB_NAME=...,DB_USER=...,DB_PASSWORD=...,DB_TABLE=slack_notifications,GEMINI_MODEL=gemini-2.5-flash"
```

3. Set `DB_PASSWORD` via Secret Manager in real deployments (not shown here for brevity).

### Verification

- Trigger a GitHub branch `create` event.
- Check Cloud Run logs contain `Sent Slack notification ...`
- Check MySQL table `slack_notifications` has a new row with the expected `repo/branch/creator`.
