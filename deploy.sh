#!/bin/bash
# Script to deploy Google ADK GitHub Webhook Agent to Google Cloud Run

set -e

SERVICE_NAME=${SERVICE_NAME:-"adk-github-slack-agent"}
REGION=${REGION:-"us-central1"}
PROJECT_ID=$(gcloud config get-value project 2>/dev/null)

if [ -z "$PROJECT_ID" ]; then
  echo "Error: Google Cloud Project ID is not set. Run 'gcloud config set project <PROJECT_ID>' first."
  exit 1
fi

echo "=========================================================="
echo "Deploying $SERVICE_NAME to Google Cloud Run"
echo "Project ID: $PROJECT_ID"
echo "Region:     $REGION"
echo "=========================================================="

# Build and deploy using Cloud Build & Cloud Run source deployment
gcloud run deploy "$SERVICE_NAME" \
  --source . \
  --region "$REGION" \
  --allow-unauthenticated \
  --set-env-vars "SLACK_WEBHOOK_URL=${SLACK_WEBHOOK_URL},GITHUB_WEBHOOK_SECRET=${GITHUB_WEBHOOK_SECRET}"

echo "=========================================================="
echo "Deployment Complete!"
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" --region "$REGION" --format 'value(status.url)')
echo "Cloud Run Endpoint URL: ${SERVICE_URL}"
echo "GitHub Webhook URL:    ${SERVICE_URL}/webhook/github"
echo "=========================================================="
