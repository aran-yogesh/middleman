"""Bridges the DB and the agent: context, packet, and state transitions.

Kept free of LLM calls so it is fully unit-testable.
"""

from typing import Any

from sqlalchemy.orm import Session

from app.agent.packet import assemble_packet
from app.agent.state_machine import ClaimEvent, next_state
from app.models import Claim
from app.models.enums import ClaimState, ValidationStatus
from app.services.validation import checklist_status


def build_context(claim: Claim) -> dict[str, Any]:
    """Snapshots the policyholder, policy, incident, and validated docs.

    This is the read-only context injected into the claim's thread. It is
    derived from DB relationships, not owned by the graph.
    """
    user = claim.user
    policy = claim.policy or _latest_policy(user)
    valid_docs = [d for d in claim.documents if d.validation_status == ValidationStatus.VALID]
    return {
        "claim_id": claim.id,
        "policyholder": {
            "name": user.name if user else None,
            "email": user.email if user else None,
            "phone": user.phone if user else None,
        },
        "policy": {
            "policy_number": policy.policy_number if policy else None,
            "provider_name": policy.provider_name if policy else None,
            "provider_phone": policy.provider_phone if policy else None,
        },
        "incident_summary": claim.incident_summary,
        "documents": [_doc_snapshot(d) for d in valid_docs],
        "checklist": checklist_status(claim.documents),
    }


def assemble_and_store_packet(db: Session, claim: Claim) -> dict[str, Any]:
    """Assembles the claim packet, stores it, and moves to packet_ready.

    Assembling implies intake is done, so an INTAKE claim is first walked
    through docs_pending before landing on packet_ready.
    """
    packet = assemble_packet(build_context(claim))
    claim.packet = packet
    if claim.state == ClaimState.INTAKE:
        claim.state = next_state(claim.state, ClaimEvent.INCIDENT_CAPTURED)
    claim.state = next_state(claim.state, ClaimEvent.DOCS_COMPLETE)
    db.commit()
    db.refresh(claim)
    return packet


def apply_event(db: Session, claim: Claim, event: ClaimEvent) -> ClaimState:
    """Applies a state-machine event to the claim and persists it."""
    claim.state = next_state(claim.state, event)
    db.commit()
    db.refresh(claim)
    return claim.state


def _latest_policy(user):
    """Falls back to the user's most recent policy when the claim has none."""
    if not user or not user.policies:
        return None
    return max(user.policies, key=lambda p: p.id)


def _doc_snapshot(doc) -> dict[str, Any]:
    """A compact view of a document for the context/packet."""
    return {
        "id": doc.id,
        "doc_type": doc.doc_type.value,
        "filename": doc.filename,
        "extracted_fields": doc.extracted_fields,
    }
