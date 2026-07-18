"""Vocal Bridge post-call handling.

Fires on EVERY completed call (inbound or outbound). The client posts the
collected transcript and (optionally) the agent's post-processing JSON.
We store the call, parse the outcome, advance the claim, and notify the user.
"""

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agent.call_completion import llm_extractor, outcome_to_event, parse_transcript
from app.agent.llm import get_llm
from app.config import get_settings
from app.database import get_db
from app.models import Call, Claim
from app.models.enums import CallDirection, CallStatus
from app.services.claim_service import apply_event
from app.services.notifications import call_summary_body, notify_user

router = APIRouter(prefix="/webhooks/vocalbridge", tags=["webhooks"])


class CallCompleted(BaseModel):
    """Payload the client sends when a call ends."""

    thread_id: str
    direction: CallDirection
    transcript: str = ""
    outcome: dict | None = None  # agent post-processing JSON, if available
    vocalbridge_call_id: str | None = None


@router.post("/call-completed")
def call_completed(payload: CallCompleted, db: Session = Depends(get_db)) -> dict:
    """Records a finished call and updates its claim."""
    claim = db.query(Claim).filter(Claim.thread_id == payload.thread_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Unknown thread_id")

    outcome = payload.outcome or parse_transcript(payload.transcript, llm_extractor(get_llm()))
    call = _store_call(db, claim, payload, outcome)
    _apply_outcome(db, claim, payload.direction, outcome)
    _notify(claim, outcome)

    return {"call_id": call.id, "claim_state": claim.state.value, "outcome": _jsonable(outcome)}


def _store_call(db: Session, claim: Claim, payload: CallCompleted, outcome: dict) -> Call:
    """Persists the call row with transcript and parsed outcome."""
    call = Call(
        claim_id=claim.id,
        direction=payload.direction,
        status=CallStatus.COMPLETED,
        vocalbridge_call_id=payload.vocalbridge_call_id,
        transcript=payload.transcript or None,
        outcome=_jsonable(outcome),
        ended_at=datetime.now(timezone.utc),
    )
    db.add(call)
    db.commit()
    db.refresh(call)
    return call


def _apply_outcome(db: Session, claim: Claim, direction: CallDirection, outcome: dict) -> None:
    """Advances claim state and records reference / follow-up from outcome."""
    status = outcome.get("status") or outcome.get("outcome")
    event = outcome_to_event(direction, {"status": status})
    if event:
        apply_event(db, claim, event)

    reference = outcome.get("reference_number") or outcome.get("claim_reference")
    follow_up = _as_date(outcome.get("follow_up_date"))
    if reference:
        claim.reference_number = reference
    if follow_up:
        claim.follow_up_date = follow_up
    db.commit()


def _notify(claim: Claim, outcome: dict) -> None:
    """Emails/logs the post-call summary to the policyholder."""
    if not claim.user:
        return
    link = f"{get_settings().app_base_url}/claims/{claim.id}"
    notify_user(claim.user.email, f"Claim #{claim.id} update", call_summary_body(claim.id, outcome, link))


def _as_date(value) -> date | None:
    """Parses an ISO date string, tolerating None/freeform text."""
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _jsonable(outcome: dict) -> dict:
    """Makes an outcome JSON-serializable (dates -> ISO strings)."""
    return {k: (v.isoformat() if isinstance(v, date) else v) for k, v in outcome.items()}
