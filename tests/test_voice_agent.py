"""Tests for Step 4 wiring: voice-token, query bridge, actions, webhook."""

import io

import pytest

from app.main import app as fastapi_app
from app.models.enums import ClaimState
from app.routers.agent import query_agent as _query_agent_route  # noqa: F401
from app.services.agent_runtime import run_turn
from app.services.landingai import LandingAIService, get_landingai
from app.services.vocalbridge import VocalBridgeService, get_vocalbridge
import app.routers.agent as agent_router


# --- voice-token ---

class FakeVB(VocalBridgeService):
    def __init__(self):
        self._agent_ids = {"inbound": "A", "outbound": "B"}

    def mint_token(self, which, participant_name):
        return {"token": f"tok-{which}", "room_name": f"room-{which}", "livekit_url": "wss://x"}


@pytest.fixture(autouse=True)
def _overrides():
    fastapi_app.dependency_overrides[get_vocalbridge] = lambda: FakeVB()
    yield
    fastapi_app.dependency_overrides.clear()


def test_voice_token_inbound(client):
    resp = client.post("/api/voice-token?agent=inbound")
    assert resp.status_code == 200
    assert resp.json()["token"] == "tok-inbound"


def test_voice_token_rejects_bad_agent(client):
    assert client.post("/api/voice-token?agent=nope").status_code == 422


# --- claim actions: packet + confirm ---

POLICY_FIELDS = {
    "policy_number": "ACME-12345",
    "provider_name": "Acme Insurance",
    "provider_phone": "+18005551234",
}
BILL_FIELDS = {"total_amount": "1450", "line_items": [{"description": "bumper"}]}


class FakeLandingAI(LandingAIService):
    def __init__(self, fields):
        self._fields = fields

    def analyze_document(self, doc_type, filename, data):
        return {**self._fields, "markdown": "# parsed"}


def _upload(client, user_id, claim_id, doc_type, fields):
    fastapi_app.dependency_overrides[get_landingai] = lambda: FakeLandingAI(fields)
    return client.post(
        "/documents/upload",
        data={"user_id": user_id, "claim_id": claim_id, "doc_type": doc_type},
        files={"file": (f"{doc_type}.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    )


def _ready_claim(client):
    """Creates a user + claim with policy & bill uploaded (checklist complete)."""
    user = client.post("/users", json={"name": "Dana", "email": "dana@example.com"}).json()
    claim = client.post("/claims", json={"user_id": user["id"], "incident_summary": "rear-ended"}).json()
    _upload(client, user["id"], claim["id"], "policy", POLICY_FIELDS)
    _upload(client, user["id"], claim["id"], "bill", BILL_FIELDS)
    return user, claim


def test_assemble_packet_and_confirm(client):
    _user, claim = _ready_claim(client)
    packed = client.post(f"/claims/{claim['id']}/assemble-packet")
    assert packed.status_code == 200
    body = packed.json()
    assert body["state"] == ClaimState.PACKET_READY.value
    assert body["packet"]["policy_number"] == "ACME-12345"

    confirmed = client.post(f"/claims/{claim['id']}/confirm-provider")
    assert confirmed.json()["state"] == ClaimState.CALLING_PROVIDER.value


# --- query_agent bridge (patched run_turn to avoid the real LLM) ---

def test_query_agent_bridge(client, monkeypatch):
    _user, claim = _ready_claim(client)
    client.post(f"/claims/{claim['id']}/assemble-packet")

    captured = {}

    def fake_run_turn(thread_id, inputs, llm=None):
        captured["thread_id"] = thread_id
        captured["persona"] = inputs["persona"]
        captured["packet"] = inputs["packet"]
        return "Speaking on behalf of the policyholder."

    monkeypatch.setattr(agent_router, "run_turn", fake_run_turn)

    resp = client.post(
        "/api/agent/query",
        json={"thread_id": claim["thread_id"], "query": "What's the claim?", "agent": "outbound"},
    )
    assert resp.status_code == 200
    assert resp.json()["response"].startswith("Speaking on behalf")
    assert captured["thread_id"] == claim["thread_id"]
    assert captured["persona"] == "provider"
    assert captured["packet"]["policy_number"] == "ACME-12345"


def test_query_agent_unknown_thread(client):
    resp = client.post("/api/agent/query", json={"thread_id": "nope", "query": "hi"})
    assert resp.status_code == 404


# --- call-completed webhook (provider outcome supplied, no LLM needed) ---

def test_call_completed_provider_updates_claim(client):
    _user, claim = _ready_claim(client)
    client.post(f"/claims/{claim['id']}/assemble-packet")
    client.post(f"/claims/{claim['id']}/confirm-provider")
    # move to awaiting_provider so PROVIDER_APPROVED is valid
    from app.agent.state_machine import ClaimEvent
    from app.services.claim_service import apply_event
    from app.models import Claim as ClaimModel

    resp = client.post(
        "/webhooks/vocalbridge/call-completed",
        json={
            "thread_id": claim["thread_id"],
            "direction": "outbound",
            "transcript": "Rep: your reference is ACM-778899...",
            "outcome": {
                "outcome": "in_progress",
                "claim_reference": "ACM-778899",
                "timeline": "3-5 business days",
                "user_summary": "Claim filed, under review.",
            },
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["outcome"]["claim_reference"] == "ACM-778899"

    detail = client.get(f"/claims/{claim['id']}").json()
    assert detail["reference_number"] == "ACM-778899"
    assert len(detail["calls"]) == 1
    assert detail["calls"][0]["direction"] == "outbound"
