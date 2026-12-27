from fastapi.testclient import TestClient

from cite_match.api import MAX_CHARACTERS, app

client = TestClient(app)


def test_check_returns_a_report():
    response = client.post("/api/check", json={"text": "Shown [2].\n\nReferences\n\n[1] Entry."})
    assert response.status_code == 200
    assert response.json()["missing"][0]["citation"] == "[2]"
    assert response.json()["uncited"] == ["Entry."]


def test_unusable_draft_returns_the_reason():
    response = client.post("/api/check", json={"text": "No list."})
    assert response.status_code == 422
    assert "heading" in response.json()["detail"]


def test_rejects_oversized_drafts():
    assert client.post("/api/check", json={"text": "x" * (MAX_CHARACTERS + 1)}).status_code == 422


def test_serves_the_page():
    assert "cite-match" in client.get("/").text
