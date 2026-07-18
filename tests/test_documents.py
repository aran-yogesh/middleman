"""Tests for the LandingAI document pipeline (mocked ADE responses)."""

import io

import pytest

from app.models.enums import DocType, ValidationStatus
from app.services.landingai import LandingAIService, get_landingai
from app.services.validation import checklist_status, validate_document
from app.main import app as fastapi_app


class FakeLandingAI(LandingAIService):
    """Returns canned extracted fields instead of calling the network."""

    def __init__(self, fields: dict) -> None:
        self._fields = fields

    def analyze_document(self, doc_type, filename, data):
        return {**self._fields, "markdown": "# parsed"}


def _use_fake_landingai(fields: dict) -> None:
    fastapi_app.dependency_overrides[get_landingai] = lambda: FakeLandingAI(fields)


POLICY_ADE = {
    "policy_number": "ACME-12345",
    "provider_name": "Acme Insurance",
    "provider_phone": "+18005551234",
    "coverage_details": "Collision up to $5000",
}

BILL_ADE = {
    "total_amount": "1450.00",
    "date": "2026-07-01",
    "line_items": [{"description": "bumper", "amount": "1450.00"}],
}


# --- Unit tests: validation ---

def test_validate_document_missing_field():
    assert validate_document(DocType.POLICY, {"policy_number": "X"}) == ValidationStatus.INVALID
    assert validate_document(
        DocType.POLICY, {"policy_number": "X", "provider_phone": "1"}
    ) == ValidationStatus.VALID


def test_checklist_reports_missing():
    class Doc:
        def __init__(self, dt, vs):
            self.doc_type, self.validation_status = dt, vs

    docs = [Doc(DocType.POLICY, ValidationStatus.VALID)]
    status = checklist_status(docs)
    assert status["complete"] is False
    assert "bill" in status["missing_doc_types"]


# --- Endpoint tests ---

@pytest.fixture(autouse=True)
def _clear_overrides():
    yield
    fastapi_app.dependency_overrides.pop(get_landingai, None)


def test_upload_policy_creates_policy(client):
    user = client.post("/users", json={"name": "Pat", "email": "pat@example.com"}).json()
    _use_fake_landingai(POLICY_ADE)

    resp = client.post(
        "/documents/upload",
        data={"user_id": user["id"], "doc_type": "policy"},
        files={"file": ("policy.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    )
    assert resp.status_code == 201
    doc = resp.json()
    assert doc["validation_status"] == "valid"
    assert doc["extracted_fields"]["policy_number"] == "ACME-12345"

    policies = client.get(f"/users/{user['id']}/policies").json()
    assert len(policies) == 1
    assert policies[0]["provider_phone"] == "+18005551234"


def test_upload_then_checklist(client):
    user = client.post("/users", json={"name": "Sam", "email": "sam@example.com"}).json()
    claim = client.post("/claims", json={"user_id": user["id"]}).json()

    _use_fake_landingai(POLICY_ADE)
    client.post(
        "/documents/upload",
        data={"user_id": user["id"], "claim_id": claim["id"], "doc_type": "policy"},
        files={"file": ("policy.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    )
    _use_fake_landingai(BILL_ADE)
    client.post(
        "/documents/upload",
        data={"user_id": user["id"], "claim_id": claim["id"], "doc_type": "bill"},
        files={"file": ("bill.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    )

    checklist = client.get(f"/claims/{claim['id']}/checklist").json()
    assert checklist["complete"] is True
    assert checklist["missing_doc_types"] == []
