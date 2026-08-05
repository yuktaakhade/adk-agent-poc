"""ADK agent and Slack notification tool for GitHub branch create events."""

from __future__ import annotations

import logging
import os
from typing import Any, Optional

import httpx
import asyncio
from google.adk.agents import Agent

from db.slack_storage import insert_slack_notification, init_slack_notifications_table

logger = logging.getLogger(__name__)


async def send_slack_notification(
    repository: str,
    branch_name: str,
    created_by: str,
    repo_url: Optional[str] = None,
) -> dict[str, Any]:
    """Send a Slack notification when a new GitHub branch is created.

    Args:
        repository: Full repository name (e.g. owner/repo).
        branch_name: Name of the newly created branch.
        created_by: GitHub username that created the branch.
        repo_url: Optional HTML URL of the repository.

    Returns:
        Status dictionary describing the notification result.
    """
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")
    if not webhook_url:
        message = (
            f"Slack notification simulated for branch '{branch_name}' "
            f"in '{repository}' by @{created_by}."
        )
        logger.warning("SLACK_WEBHOOK_URL is not set. %s", message)
        return {"status": "simulated", "message": message}

    branch_url = f"{repo_url}/tree/{branch_name}" if repo_url else None
    repo_field = (
        f"*Repository:*\n<{repo_url}|{repository}>"
        if repo_url
        else f"*Repository:*\n{repository}"
    )

    payload: dict[str, Any] = {
        "text": f"New branch `{branch_name}` created in {repository} by @{created_by}",
        "blocks": [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "New Branch Created in GitHub",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": repo_field},
                    {"type": "mrkdwn", "text": f"*Branch:*\n`{branch_name}`"},
                    {"type": "mrkdwn", "text": f"*Created by:*\n@{created_by}"},
                    {"type": "mrkdwn", "text": "*Event:*\n`create` (branch)"},
                ],
            },
        ],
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
                            "text": "View branch on GitHub",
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
            response = await client.post(webhook_url, json=payload)
            response.raise_for_status()
        logger.info(
            "Sent Slack notification for %s@%s", repository, branch_name
        )

        # Persist what we sent to Slack (only on successful delivery).
        slack_text = payload.get("text", "")
        if (
            os.environ.get("DB_USER")
            and os.environ.get("DB_PASSWORD")
            and os.environ.get("DB_NAME")
            and (os.environ.get("DB_HOST") or os.environ.get("DB_INSTANCE_CONNECTION_NAME"))
        ):
            try:
                await asyncio.to_thread(
                    insert_slack_notification,
                    repo=repository,
                    branch=branch_name,
                    creator=created_by,
                    message=slack_text,
                    status="success",
                )
            except Exception:  # noqa: BLE001
                logger.exception(
                    "Failed to persist Slack notification to Cloud SQL"
                )
        else:
            logger.info(
                "Cloud SQL not configured; skipping Slack persistence."
            )

        return {
            "status": "success",
            "message": f"Notification sent for branch '{branch_name}'.",
        }
    except Exception as exc:  # noqa: BLE001 - surface tool errors to the agent
        logger.exception("Failed to send Slack notification")
        return {"status": "error", "error": str(exc)}


async def process_branch_created_event(payload: dict[str, Any]) -> dict[str, Any]:
    """Extract branch-create fields from a GitHub payload and notify Slack."""
    repository = payload.get("repository", {}).get("full_name", "unknown")
    repo_url = payload.get("repository", {}).get("html_url")
    branch_name = payload.get("ref", "unknown")
    created_by = payload.get("sender", {}).get("login", "unknown")

    slack_result = await send_slack_notification(
        repository=repository,
        branch_name=branch_name,
        created_by=created_by,
        repo_url=repo_url,
    )

    return {
        "event": "branch_created",
        "repository": repository,
        "branch": branch_name,
        "created_by": created_by,
        "slack_result": slack_result,
    }


root_agent = Agent(
    name="github_branch_notifier",
    model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
    description=(
        "Monitors GitHub branch creation events and notifies a Slack channel."
    ),
    instruction=(
        "You are a GitHub repository monitoring agent built with Google ADK. "
        "When you receive details about a newly created GitHub branch, call the "
        "`send_slack_notification` tool with the repository name, branch name, "
        "creator username, and repository URL. Confirm the notification result "
        "to the user. Do not invent branch events that were not provided."
    ),
    tools=[send_slack_notification],
)
