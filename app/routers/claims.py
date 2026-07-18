"""Claim creation, listing, and full detail (status + calls + transcripts)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agent.state_machine import ClaimEvent, InvalidTransition
from app.database import get_db
from app.models import Claim, User
from app.schemas import ClaimCreate, ClaimDetail, ClaimOut
from app.services.claim_service import apply_event, assemble_and_store_packet
from app.services.validation import checklist_status

router = APIRouter(prefix="/claims", tags=["claims"])


@router.post("", response_model=ClaimOut, status_code=201)
def create_claim(payload: ClaimCreate, db: Session = Depends(get_db)) -> Claim:
    """Opens a new claim with its own LangGraph thread_id."""
    if not db.get(User, payload.user_id):
        raise HTTPException(status_code=404, detail="User not found")
    claim = Claim(
        user_id=payload.user_id,
        policy_id=payload.policy_id,
        incident_summary=payload.incident_summary,
        thread_id=f"claim-{uuid.uuid4().hex}",
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    return claim


@router.get("", response_model=list[ClaimOut])
def list_claims(user_id: int | None = None, db: Session = Depends(get_db)) -> list[Claim]:
    """Lists claims, optionally filtered by user."""
    query = db.query(Claim)
    if user_id is not None:
        query = query.filter(Claim.user_id == user_id)
    return query.all()


@router.get("/{claim_id}", response_model=ClaimDetail)
def get_claim(claim_id: int, db: Session = Depends(get_db)) -> Claim:
    """Returns full claim status, call history, and transcripts."""
    claim = db.get(Claim, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return claim


@router.get("/{claim_id}/checklist")
def get_checklist(claim_id: int, db: Session = Depends(get_db)) -> dict:
    """Reports which required documents are satisfied vs still missing."""
    claim = db.get(Claim, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return checklist_status(claim.documents)


@router.post("/{claim_id}/assemble-packet", response_model=ClaimOut)
def assemble_packet(claim_id: int, db: Session = Depends(get_db)) -> Claim:
    """Assembles the claim packet and moves the claim to packet_ready."""
    claim = _require_claim(db, claim_id)
    try:
        assemble_and_store_packet(db, claim)
    except InvalidTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return claim


@router.post("/{claim_id}/confirm-provider", response_model=ClaimOut)
def confirm_provider(claim_id: int, db: Session = Depends(get_db)) -> Claim:
    """User confirms contacting the provider -> calling_provider."""
    claim = _require_claim(db, claim_id)
    try:
        apply_event(db, claim, ClaimEvent.USER_CONFIRMED)
    except InvalidTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return claim


def _require_claim(db: Session, claim_id: int) -> Claim:
    """Loads a claim or raises 404."""
    claim = db.get(Claim, claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return claim
