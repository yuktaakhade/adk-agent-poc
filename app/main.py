import os
import json
import logging
from fastapi import FastAPI, Request, HTTPException, Header, status
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from app.github_webhook import verify_github_signature, inspect_github_event
from app.agent import process_github_branch_event

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("adk_webhook_agent")

app = FastAPI(
    title="Google ADK GitHub Webhook Agent",
    description="AI Agent powered by Google ADK listening for GitHub branch creation webhooks and notifying Slack.",
    version="1.0.0",
)


@app.get("/")
async def root():
    """Root endpoint for status check."""
    return {
        "service": "Google ADK GitHub Webhook Agent",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "github_webhook": "/webhook/github",
        },
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for Google Cloud Run."""
    return {"status": "healthy"}


@app.post("/webhook/github")
async def github_webhook_endpoint(
    request: Request,
    x_github_event: str = Header(None, alias="X-GitHub-Event"),
    x_hub_signature_256: str = Header(None, alias="X-Hub-Signature-256"),
):
    """
    Endpoint listening for GitHub webhook POST events.
    Verifies HMAC SHA-256 signature and processes branch creation events via ADK agent.
    """
    raw_body = await request.body()

    # 1. Verify GitHub Signature
    if not verify_github_signature(raw_body, x_hub_signature_256):
        logger.warning("Unauthorized webhook request: Signature verification failed.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Hub-Signature-256 header.",
        )

    # 2. Parse JSON Payload
    try:
        payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload.",
        )

    # 3. Inspect GitHub Event
    is_branch_created, message, event_details = inspect_github_event(
        x_github_event, payload
    )

    if not is_branch_created:
        logger.info("Webhook event ignored: %s", message)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "ignored",
                "message": message,
            },
        )

    # 4. Delegate to Google ADK Agent / Slack Tool
    logger.info("Processing branch creation event: %s", message)
    agent_result = await process_github_branch_event(payload)

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "processed",
            "message": message,
            "result": agent_result,
        },
    )


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
