# Google ADK GitHub Branch Webhook Agent

An AI Agent built with the **Google Agent Development Kit (ADK)** and deployed to **Google Cloud Run**. It listens for GitHub `create` webhook events and sends real-time notifications to a Slack channel whenever a new branch is created in a GitHub repository.

---

## 🌟 Architecture Overview

```
[GitHub Repository] ---> (Branch Created) ---> [GitHub Webhook POST]
                                                     |
                                                     v
                                      [Google Cloud Run (FastAPI)]
                                                     |
                                      - HMAC SHA256 Signature Verification
                                      - Filter 'create' event (ref_type=='branch')
                                                     |
                                                     v
                                       [Google ADK Agent & Tool]
                                                     |
                                                     v
                                      [Slack Incoming Webhook URL]
                                                     |
                                                     v
                                      [Slack Channel Notification 🌿]
```

---

## 🚀 Features

- **Google Agent Development Kit (ADK)**: Core agent logic using `google-adk` tools and prompts.
- **GitHub Webhook Security**: HMAC SHA-256 signature verification (`X-Hub-Signature-256`) to ensure incoming requests come from GitHub.
- **Targeted Event Filtering**: Filters for `create` events where `ref_type == 'branch'`. Ignores tag creation, ping, and non-branch events.
- **Rich Slack Block Kit Formatting**: Sends interactive cards displaying Repository, Branch Name, Author (`@user`), and a button link to view the branch on GitHub.
- **Cloud Run Native**: Exposes port `8080` with `/health` and `/` endpoints ready for serverless autoscaling on Google Cloud Run.

---

## 🛠 Project Structure

```
adk-agent-poc/
├── app/
│   ├── __init__.py
│   ├── agent.py            # Google ADK Agent & Slack Tool definition
│   ├── github_webhook.py   # Signature validation & event parser
│   └── main.py             # FastAPI Web Application & endpoints
├── tests/
│   ├── __init__.py
│   └── test_app.py         # Pytest test suite for webhooks & tools
├── Dockerfile              # Multi-stage Python container
├── .dockerignore
├── requirements.txt        # Dependencies
├── deploy.sh               # Cloud Run deployment script
├── .env.example            # Environment variable template
└── README.md               # Documentation
```

---

## ⚙️ Prerequisites

1. **Python 3.10+**
2. **Google Cloud SDK (`gcloud`)** signed in with a GCP project enabled for Cloud Run and Cloud Build.
3. **Slack Webhook URL** created in your Slack workspace (Incoming Webhooks app).
4. **GitHub Repository** with admin access to set up webhooks.

---

## 💻 Local Setup & Development

### 1. Clone & Setup Virtual Environment

```bash
git clone <your-repo-url>
cd adk-agent-poc

python -m venv .venv
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Update your `.env` file:
```env
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
GITHUB_WEBHOOK_SECRET=your_secret_key_here
GEMINI_API_KEY=your_gemini_api_key
PORT=8080
```

### 3. Run the Local Development Server

```bash
uvicorn app.main:app --reload --port 8080
```

Visit `http://localhost:8080/health` to verify the service is running.

---

## 🧪 Running Tests

Execute the automated `pytest` test suite:

```bash
pytest tests/
```

Tests cover:
- Health check endpoints (`/health` & `/`)
- GitHub `ping` event handling
- Ignoring non-branch create events (e.g. `tag` creation)
- Validating branch creation webhook payload processing
- HMAC SHA-256 signature verification

---

## ☁️ Deploying to Google Cloud Run

### Option 1: Using `deploy.sh` Script

```bash
# Set your environment variables
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
export GITHUB_WEBHOOK_SECRET="your_secret_key"
export REGION="us-central1"

chmod +x deploy.sh
./deploy.sh
```

### Option 2: Using `gcloud` CLI directly

```bash
gcloud run deploy adk-github-slack-agent \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK,GITHUB_WEBHOOK_SECRET=your_secret_key"
```

After deployment, `gcloud` will output the Cloud Run Service URL, e.g.:
`https://adk-github-slack-agent-xyz-uc.a.run.app`

Your GitHub Webhook URL will be:
`https://adk-github-slack-agent-xyz-uc.a.run.app/webhook/github`

---

## 🔗 GitHub Webhook Configuration

1. Go to your GitHub Repository -> **Settings** -> **Webhooks** -> **Add webhook**.
2. **Payload URL**: `https://<YOUR-CLOUD-RUN-URL>/webhook/github`
3. **Content type**: `application/json`
4. **Secret**: Enter the secret configured in `GITHUB_WEBHOOK_SECRET`.
5. **Which events would you like to trigger this webhook?**:
   - Select **Let me select individual events**.
   - Check **Branch or tag creation** (`create`).
6. Click **Add webhook**.

---

## 💬 Sample Slack Notification

When a developer creates a new branch `feature/new-login-flow` in `octocat/hello-world`:

```
🌿 New Branch Created in GitHub
-------------------------------------------
Repository:    octocat/hello-world
Branch Name:   feature/new-login-flow
Created By:    @octocat
Event Type:    create (branch)
-------------------------------------------
[ View Branch on GitHub ↗ ]
```

---

## 📄 License

MIT License.
