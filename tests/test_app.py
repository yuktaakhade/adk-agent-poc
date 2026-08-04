import hmac
import hashlib
import json
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.github_webhook import verify_github_signature

client = TestClient(app)


def compute_signature(payload_bytes: bytes, secret: str) -> str:
    mac = hmac.new(key=secret.encode("utf-8"), msg=payload_bytes, digestmod=hashlib.sha256)
    return f"sha256={mac.hexdigest()}"


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "Google ADK GitHub Webhook Agent"


def test_github_ping_event():
    payload = {"zen": "Mind your words, format your code."}
    response = client.post(
        "/webhook/github",
        json=payload,
        headers={"X-GitHub-Event": "ping"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ignored"
    assert "Ping event acknowledged" in response.json()["message"]


def test_github_create_tag_event():
    payload = {
        "ref": "v1.0.0",
        "ref_type": "tag",
        "repository": {"full_name": "owner/repo"},
    }
    response = client.post(
        "/webhook/github",
        json=payload,
        headers={"X-GitHub-Event": "create"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ignored"
    assert "tag" in response.json()["message"]


def test_github_create_branch_event():
    payload = {
        "ref": "feature/ai-agent-integration",
        "ref_type": "branch",
        "master_branch": "main",
        "repository": {
            "full_name": "octocat/hello-world",
            "html_url": "https://github.com/octocat/hello-world",
        },
        "sender": {
            "login": "octocat",
        },
    }
    response = client.post(
        "/webhook/github",
        json=payload,
        headers={"X-GitHub-Event": "create"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "processed"
    assert "feature/ai-agent-integration" in data["message"]
    assert data["result"]["branch"] == "feature/ai-agent-integration"
    assert data["result"]["repository"] == "octocat/hello-world"


def test_signature_verification_with_secret(monkeypatch):
    secret = "my_super_secret_token"
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", secret)

    payload = {"ref": "feature/test", "ref_type": "branch"}
    payload_bytes = json.dumps(payload).encode("utf-8")
    sig = compute_signature(payload_bytes, secret)

    assert verify_github_signature(payload_bytes, sig, secret) is True
    assert verify_github_signature(payload_bytes, "sha256=invalid", secret) is False

    # Test via API Client with valid signature
    response = client.post(
        "/webhook/github",
        content=payload_bytes,
        headers={
            "X-GitHub-Event": "create",
            "X-Hub-Signature-256": sig,
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 200

    # Test via API Client with invalid signature
    response_invalid = client.post(
        "/webhook/github",
        content=payload_bytes,
        headers={
            "X-GitHub-Event": "create",
            "X-Hub-Signature-256": "sha256=bad_signature",
            "Content-Type": "application/json",
        },
    )
    assert response_invalid.status_code == 401
