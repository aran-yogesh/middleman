"""Tests for the claim_service DB bridge: context, packet, transitions."""

from app.models import Claim, Document, Policy, User
from app.models.enums import ClaimState, DocType, ValidationStatus
from app.services.claim_service import (
    apply_event,
    assemble_and_store_packet,
    build_context,
)
from app.agent.state_machine import ClaimEvent


def _seed_claim(db):
    """Creates a user + policy + valid docs + a docs_pending claim."""
    user = User(name="Dana", email="dana@example.com", phone="+15551112222")
    db.add(user)
    db.flush()
    policy = Policy(
        user_id=user.id,
        policy_number="ACME-999",
        provider_name="Acme Insurance",
        provider_phone="+18005551234",
    )
    db.add(policy)
    db.flush()
    claim = Claim(
        user_id=user.id,
        policy_id=policy.id,
        thread_id="claim-svc-1",
        state=ClaimState.DOCS_PENDING,
        incident_summary="Rear-ended at a stoplight.",
    )
    db.add(claim)
    db.flush()
    db.add(
        Document(
            user_id=user.id,
            claim_id=claim.id,
            filename="repair.pdf",
            storage_path="/x/repair.pdf",
            doc_type=DocType.BILL,
            extracted_fields={"total_amount": "1450", "line_items": [{"desc": "bumper"}]},
            validation_status=ValidationStatus.VALID,
        )
    )
    db.commit()
    db.refresh(claim)
    return claim


def test_build_context_shape(db_session):
    claim = _seed_claim(db_session)
    ctx = build_context(claim)
    assert ctx["policyholder"]["name"] == "Dana"
    assert ctx["policy"]["provider_phone"] == "+18005551234"
    assert len(ctx["documents"]) == 1
    assert "checklist" in ctx


def test_assemble_and_store_packet_advances_state(db_session):
    claim = _seed_claim(db_session)
    packet = assemble_and_store_packet(db_session, claim)
    assert packet["policy_number"] == "ACME-999"
    assert packet["total_amount"] == 1450.0
    assert claim.state == ClaimState.PACKET_READY
    assert claim.packet["policy_number"] == "ACME-999"


def test_apply_event_persists(db_session):
    claim = _seed_claim(db_session)
    assemble_and_store_packet(db_session, claim)
    state = apply_event(db_session, claim, ClaimEvent.USER_CONFIRMED)
    assert state == ClaimState.CALLING_PROVIDER
