"""FastAPI service: GitHub create webhooks -> ADK agent Slack notifications."""

from __future__ import annotations

import json
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse

from github_branch_agent.agent import process_branch_created_event, root_agent
from webhook_security import is_branch_create_event, verify_github_signature

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("github_branch_agent")

app = FastAPI(
    title="ADK GitHub Branch Notifier",
    description=(
        "Google ADK agent that listens for GitHub create webhooks and posts "
        "Slack notifications when a new branch is created."
    ),
    version="1.0.0",
)


@app.get("/")
async def root() -> dict:
    return {
        "service": "ADK GitHub Branch Notifier",
        "agent": root_agent.name,
        "status": "running",
        "endpoints": {
            "health": "/health",
            "github_webhook": "/webhook/github",
        },
    }


@app.get("/health")
async def health() -> dict:
    return {"status": "healthy"}


@app.post("/webhook/github")
async def github_webhook(
    request: Request,
    x_github_event: str | None = Header(default=None, alias="X-GitHub-Event"),
    x_hub_signature_256: str | None = Header(
        default=None, alias="X-Hub-Signature-256"
    ),
):
    """Receive GitHub webhooks; notify Slack on branch create events."""
    raw_body = await request.body()

    if not verify_github_signature(raw_body, x_hub_signature_256):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Hub-Signature-256.",
        )

    try:
        payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload.",
        ) from exc

    should_notify, message = is_branch_create_event(x_github_event, payload)
    if not should_notify:
        logger.info("Webhook ignored: %s", message)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"status": "ignored", "message": message},
        )

    logger.info("Processing branch create: %s", message)
    result = await process_branch_created_event(payload)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"status": "processed", "message": message, "result": result},
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
