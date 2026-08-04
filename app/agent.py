import os
import logging
from typing import Dict, Any, Optional
import httpx

try:
    from google.adk.agents import Agent
except ImportError:
    Agent = None

logger = logging.getLogger(__name__)


async def send_slack_notification(
    repository: str,
    branch_name: str,
    created_by: str,
    repo_url: Optional[str] = None,
    webhook_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Sends a formatted Slack notification message via Webhook when a new branch is created.

    Args:
        repository: Name of the repository (e.g. owner/repo).
        branch_name: The name of the newly created branch.
        created_by: GitHub handle of the user who created the branch.
        repo_url: Optional URL to the repository.
        webhook_url: Optional override Slack Webhook URL.
    """
    target_webhook = webhook_url or os.environ.get("SLACK_WEBHOOK_URL")

    if not target_webhook:
        logger.warning(
            "SLACK_WEBHOOK_URL not configured. Simulating notification sending."
        )
        return {
            "status": "simulated",
            "message": f"Slack notification simulated for branch '{branch_name}' in repository '{repository}' created by @{created_by}.",
        }

    branch_url = f"{repo_url}/tree/{branch_name}" if repo_url else None

    # Slack Block Kit Payload
    payload = {
        "blocks": [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "🌿 New Branch Created in GitHub",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": (
                            f"*Repository:*\n<{repo_url}|{repository}>"
                            if repo_url
                            else f"*Repository:*\n{repository}"
                        ),
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Branch Name:*\n`{branch_name}`",
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Created By:*\n@{created_by}",
                    },
                    {
                        "type": "mrkdwn",
                        "text": "*Event Type:*\n`create (branch)`",
                    },
                ],
            },
        ]
    }

    if branch_url:
        payload["blocks"].append(
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "View Branch on GitHub ↗",
                            "emoji": True,
                        },
                        "url": branch_url,
                        "style": "primary",
                    }
                ],
            }
        )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(target_webhook, json=payload)
            response.raise_for_status()
            logger.info(
                "Successfully sent Slack notification for branch %s in %s",
                branch_name,
                repository,
            )
            return {
                "status": "success",
                "message": f"Notification delivered to Slack channel for branch '{branch_name}'.",
            }
    except Exception as e:
        logger.error("Failed to send Slack notification: %s", str(e))
        return {"status": "error", "error": str(e)}


def create_adk_agent():
    """Initializes and returns the Google ADK Agent instance if ADK SDK is available."""
    if Agent is not None:
        return Agent(
            name="github_branch_notifier_agent",
            model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
            instruction=(
                "You are an AI agent built with Google ADK for GitHub repository monitoring. "
                "When a new branch creation event is received, evaluate the branch details and invoke the "
                "`send_slack_notification` tool to notify team members on Slack."
            ),
            tools=[send_slack_notification],
        )
    return None


github_branch_agent = create_adk_agent()


async def process_github_branch_event(event_data: dict) -> dict:
    """
    Processes a GitHub branch creation event payload and invokes the Slack notification logic.
    """
    repository = event_data.get("repository", {}).get("full_name", "Unknown Repository")
    repo_url = event_data.get("repository", {}).get("html_url")
    branch_name = event_data.get("ref", "unknown-branch")
    sender = event_data.get("sender", {}).get("login", "unknown-user")

    # Deliver notification using the Slack tool
    result = await send_slack_notification(
        repository=repository,
        branch_name=branch_name,
        created_by=sender,
        repo_url=repo_url,
    )

    return {
        "event": "branch_created",
        "repository": repository,
        "branch": branch_name,
        "sender": sender,
        "slack_result": result,
    }
