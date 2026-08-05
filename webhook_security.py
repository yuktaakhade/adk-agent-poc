"""GitHub webhook signature verification and create-event filtering."""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
from typing import Any, Optional

logger = logging.getLogger(__name__)


def verify_github_signature(
    raw_body: bytes,
    signature_header: Optional[str],
    secret: Optional[str] = None,
) -> bool:
    """Verify the GitHub X-Hub-Signature-256 HMAC SHA-256 header.

    If no webhook secret is configured, verification is skipped (dev mode).
    """
    webhook_secret = secret if secret is not None else os.environ.get(
        "GITHUB_WEBHOOK_SECRET"
    )

    if not webhook_secret:
        logger.warning(
            "GITHUB_WEBHOOK_SECRET is not set; skipping signature verification."
        )
        return True

    if not signature_header or not signature_header.startswith("sha256="):
        logger.error("Missing or malformed X-Hub-Signature-256 header.")
        return False

    expected = signature_header.removeprefix("sha256=")
    digest = hmac.new(
        webhook_secret.encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256,
    ).hexdigest()

    valid = hmac.compare_digest(digest, expected)
    if not valid:
        logger.error("GitHub webhook signature mismatch.")
    return valid


def is_branch_create_event(
    event_type: Optional[str],
    payload: dict[str, Any],
) -> tuple[bool, str]:
    """Return whether the webhook is a branch create event, plus a status message."""
    if event_type == "ping":
        zen = payload.get("zen", "pong")
        return False, f"Ping acknowledged: {zen}"

    if event_type != "create":
        return (
            False,
            f"Ignored event '{event_type}'. Only 'create' events are handled.",
        )

    ref_type = payload.get("ref_type")
    if ref_type != "branch":
        return (
            False,
            f"Ignored create event for ref_type '{ref_type}'. Only branches.",
        )

    branch = payload.get("ref", "unknown")
    repo = payload.get("repository", {}).get("full_name", "unknown")
    sender = payload.get("sender", {}).get("login", "unknown")
    return (
        True,
        f"Branch '{branch}' created in '{repo}' by @{sender}.",
    )
