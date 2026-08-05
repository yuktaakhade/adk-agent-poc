# Deploy GitHub Branch Notifier to Google Cloud Run (Windows PowerShell).
# Default service name matches the live Cloud Run service (keeps webhook URL stable).
param(
    [string]$ServiceName = $(if ($env:SERVICE_NAME) { $env:SERVICE_NAME } else { "adk-github-slack-agent" }),
    [string]$Region = $(if ($env:REGION) { $env:REGION } else { "us-central1" })
)

$ErrorActionPreference = "Stop"

$ProjectId = if ($env:GOOGLE_CLOUD_PROJECT) {
    $env:GOOGLE_CLOUD_PROJECT
} else {
    (gcloud config get-value project 2>$null)
}

if (-not $ProjectId -or $ProjectId -eq "(unset)") {
    throw "Set GOOGLE_CLOUD_PROJECT or run: gcloud config set project <PROJECT_ID>"
}
if (-not $env:SLACK_WEBHOOK_URL) {
    throw "SLACK_WEBHOOK_URL must be set before deploying."
}
if (-not $env:GITHUB_WEBHOOK_SECRET) {
    throw "GITHUB_WEBHOOK_SECRET must be set before deploying."
}

$envVars = "SLACK_WEBHOOK_URL=$($env:SLACK_WEBHOOK_URL),GITHUB_WEBHOOK_SECRET=$($env:GITHUB_WEBHOOK_SECRET)"
if ($env:GOOGLE_API_KEY) {
    $envVars += ",GOOGLE_API_KEY=$($env:GOOGLE_API_KEY)"
}
if ($env:GEMINI_MODEL) {
    $envVars += ",GEMINI_MODEL=$($env:GEMINI_MODEL)"
}

Write-Host "Deploying $ServiceName to Cloud Run (project=$ProjectId, region=$Region)"

gcloud run deploy $ServiceName `
  --source . `
  --project $ProjectId `
  --region $Region `
  --allow-unauthenticated `
  --set-env-vars $envVars

$serviceUrl = gcloud run services describe $ServiceName `
  --project $ProjectId `
  --region $Region `
  --format "value(status.url)"

Write-Host ""
Write-Host "Deployment complete."
Write-Host "  Service URL:        $serviceUrl"
Write-Host "  GitHub webhook URL: $serviceUrl/webhook/github"
