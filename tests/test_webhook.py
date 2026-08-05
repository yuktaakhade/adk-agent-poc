"""Tests for health endpoints, webhook filtering, and signature checks."""

from __future__ import annotations

import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from main import app
from webhook_security import verify_github_signature

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_webhook_secret(monkeypatch):
    """Avoid loading the real .env secret into unsigned webhook tests."""
    monkeypatch.delenv("GITHUB_WEBHOOK_SECRET", raising=False)


def _sign(body: bytes, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "GitHub Branch Notifier"
    assert data["agent"] == "github_branch_notifier"


def test_ping_event() -> None:
    response = client.post(
        "/webhook/github",
        json={"zen": "Keep it logically awesome."},
        headers={"X-GitHub-Event": "ping"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ignored"
    assert "Ping acknowledged" in body["message"]


def test_create_tag_ignored() -> None:
    response = client.post(
        "/webhook/github",
        json={
            "ref": "v1.0.0",
            "ref_type": "tag",
            "repository": {"full_name": "acme/demo"},
            "sender": {"login": "octocat"},
        },
        headers={"X-GitHub-Event": "create"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ignored"


def test_create_branch_processed() -> None:
    response = client.post(
        "/webhook/github",
        json={
            "ref": "feature/slack-alerts",
            "ref_type": "branch",
            "repository": {
                "full_name": "acme/demo",
                "html_url": "https://github.com/acme/demo",
            },
            "sender": {"login": "octocat"},
        },
        headers={"X-GitHub-Event": "create"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "processed"
    assert data["result"]["branch"] == "feature/slack-alerts"
    assert data["result"]["repository"] == "acme/demo"
    assert data["result"]["slack_result"]["status"] == "simulated"


def test_signature_verification(monkeypatch) -> None:
    secret = "test-webhook-secret"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)

    payload = {
        "ref": "feature/secured",
        "ref_type": "branch",
        "repository": {
            "full_name": "acme/demo",
            "html_url": "https://github.com/acme/demo",
        },
        "sender": {"login": "octocat"},
    }
    body = json.dumps(payload).encode("utf-8")
    good_sig = _sign(body, secret)

    assert verify_github_signature(body, good_sig, secret) is True
    assert verify_github_signature(body, "sha256=deadbeef", secret) is False

    ok = client.post(
        "/webhook/github",
        content=body,
        headers={
            "X-GitHub-Event": "create",
            "X-Hub-Signature-256": good_sig,
            "Content-Type": "application/json",
        },
    )
    assert ok.status_code == 200

    bad = client.post(
        "/webhook/github",
        content=body,
        headers={
            "X-GitHub-Event": "create",
            "X-Hub-Signature-256": "sha256=bad",
            "Content-Type": "application/json",
        },
    )
    assert bad.status_code == 401
