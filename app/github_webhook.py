import hmac
import hashlib
import os
import logging
from typing import Optional, Tuple, Dict, Any

logger = logging.getLogger(__name__)


def verify_github_signature(
    raw_body: bytes,
    signature_header: Optional[str],
    secret: Optional[str] = None,
) -> bool:
    """
    Verifies GitHub HMAC SHA-256 signature (X-Hub-Signature-256).

    Args:
        raw_body: The raw HTTP request body bytes.
        signature_header: The 'X-Hub-Signature-256' header value from GitHub.
        secret: Webhook secret. If None, checks GITHUB_WEBHOOK_SECRET environment variable.

    Returns:
        True if signature matches or if no secret is configured; False if verification fails.
    """
    webhook_secret = secret or os.environ.get("GITHUB_WEBHOOK_SECRET")

    # If no secret is configured, skip verification with a warning
    if not webhook_secret:
        logger.warning(
            "GITHUB_WEBHOOK_SECRET is not configured. Skipping HMAC signature validation."
        )
        return True

    if not signature_header:
        logger.error("Missing X-Hub-Signature-256 header in request.")
        return False

    if not signature_header.startswith("sha256="):
        logger.error("Invalid signature format. Must start with 'sha256='.")
        return False

    expected_signature = signature_header[len("sha256=") :]
    mac = hmac.new(
        key=webhook_secret.encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256,
    )
    computed_signature = mac.hexdigest()

    is_valid = hmac.compare_digest(computed_signature, expected_signature)
    if not is_valid:
        logger.error("GitHub webhook HMAC signature mismatch.")

    return is_valid


def inspect_github_event(
    event_type: Optional[str],
    payload: Dict[str, Any],
) -> Tuple[bool, Optional[str], Dict[str, Any]]:
    """
    Inspects GitHub webhook event type and payload.

    Args:
        event_type: Header value of 'X-GitHub-Event' (e.g., 'create', 'push', 'ping').
        payload: Parsed JSON payload of the event.

    Returns:
        Tuple of (is_branch_created: bool, message: str, event_details: dict)
    """
    if event_type == "ping":
        zen = payload.get("zen", "GitHub ping received")
        return False, f"Ping event acknowledged: {zen}", payload

    if event_type != "create":
        return (
            False,
            f"Event type '{event_type}' ignored. Only 'create' events are processed.",
            payload,
        )

    ref_type = payload.get("ref_type")
    if ref_type != "branch":
        return (
            False,
            f"Create event for ref_type '{ref_type}' ignored. Only 'branch' creation is tracked.",
            payload,
        )

    branch_name = payload.get("ref")
    repo_name = payload.get("repository", {}).get("full_name", "unknown")
    sender = payload.get("sender", {}).get("login", "unknown")

    details = {
        "repository": repo_name,
        "branch": branch_name,
        "ref_type": ref_type,
        "sender": sender,
        "repo_url": payload.get("repository", {}).get("html_url"),
    }

    return (
        True,
        f"New branch '{branch_name}' created in repository '{repo_name}' by @{sender}.",
        details,
    )
