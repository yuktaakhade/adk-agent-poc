#!/usr/bin/env bash
# Deploy GitHub Branch Notifier to Google Cloud Run.
# Default service name matches the live Cloud Run service (keeps webhook URL stable).
set -euo pipefail

SERVICE_NAME="${SERVICE_NAME:-adk-github-slack-agent}"
REGION="${REGION:-us-central1}"
PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null)}"

if [[ -z "${PROJECT_ID}" || "${PROJECT_ID}" == "(unset)" ]]; then
  echo "Error: set GOOGLE_CLOUD_PROJECT or run: gcloud config set project <PROJECT_ID>"
  exit 1
fi

if [[ -z "${SLACK_WEBHOOK_URL:-}" ]]; then
  echo "Error: SLACK_WEBHOOK_URL must be set before deploying."
  exit 1
fi

if [[ -z "${GITHUB_WEBHOOK_SECRET:-}" ]]; then
  echo "Error: GITHUB_WEBHOOK_SECRET must be set before deploying."
  exit 1
fi

ENV_VARS="SLACK_WEBHOOK_URL=${SLACK_WEBHOOK_URL},GITHUB_WEBHOOK_SECRET=${GITHUB_WEBHOOK_SECRET}"
if [[ -n "${GOOGLE_API_KEY:-}" ]]; then
  ENV_VARS+=",GOOGLE_API_KEY=${GOOGLE_API_KEY}"
fi
if [[ -n "${GEMINI_MODEL:-}" ]]; then
  ENV_VARS+=",GEMINI_MODEL=${GEMINI_MODEL}"
fi

echo "Deploying ${SERVICE_NAME} to Cloud Run"
echo "  project: ${PROJECT_ID}"
echo "  region:  ${REGION}"

gcloud run deploy "${SERVICE_NAME}" \
  --source . \
  --project "${PROJECT_ID}" \
  --region "${REGION}" \
  --allow-unauthenticated \
  --set-env-vars "${ENV_VARS}"

SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" \
  --project "${PROJECT_ID}" \
  --region "${REGION}" \
  --format 'value(status.url)')"

echo
echo "Deployment complete."
echo "  Service URL:        ${SERVICE_URL}"
echo "  GitHub webhook URL: ${SERVICE_URL}/webhook/github"
