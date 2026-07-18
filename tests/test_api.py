"""Smoke tests for the step-1 scaffold: health, users, claims."""


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_and_get_user(client):
    resp = client.post("/users", json={"name": "Ada Lovelace", "email": "ada@example.com"})
    assert resp.status_code == 201
    user = resp.json()
    assert user["email"] == "ada@example.com"

    got = client.get(f"/users/{user['id']}")
    assert got.status_code == 200
    assert got.json()["name"] == "Ada Lovelace"


def test_duplicate_email_rejected(client):
    client.post("/users", json={"name": "A", "email": "dup@example.com"})
    resp = client.post("/users", json={"name": "B", "email": "dup@example.com"})
    assert resp.status_code == 409


def test_create_claim_gets_thread_id(client):
    user = client.post("/users", json={"name": "Grace", "email": "grace@example.com"}).json()
    resp = client.post("/claims", json={"user_id": user["id"], "incident_summary": "fender bender"})
    assert resp.status_code == 201
    claim = resp.json()
    assert claim["thread_id"].startswith("claim-")
    assert claim["state"] == "intake"
    assert claim["incident_summary"] == "fender bender"


def test_claim_detail_includes_calls_and_documents(client):
    user = client.post("/users", json={"name": "Alan", "email": "alan@example.com"}).json()
    claim = client.post("/claims", json={"user_id": user["id"]}).json()
    detail = client.get(f"/claims/{claim['id']}").json()
    assert detail["calls"] == []
    assert detail["documents"] == []


def test_claim_for_missing_user_404(client):
    resp = client.post("/claims", json={"user_id": 9999})
    assert resp.status_code == 404
