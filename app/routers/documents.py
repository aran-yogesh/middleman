"""Document upload + parse endpoints (LandingAI ADE pipeline)."""

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Claim, Document, Policy, User
from app.models.enums import DocType
from app.schemas import DocumentOut
from app.services.landingai import LandingAIService, get_landingai
from app.services.storage import StorageService, get_storage
from app.services.validation import validate_document

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentOut, status_code=201)
async def upload_document(
    user_id: int = Form(...),
    doc_type: DocType = Form(DocType.OTHER),
    claim_id: int | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage),
    landingai: LandingAIService = Depends(get_landingai),
) -> Document:
    """Stores a file, extracts fields via ADE, validates, and persists it.

    On a valid policy document we also upsert the user's Policy record so
    provider details are available when the agent calls the insurer.
    """
    if not db.get(User, user_id):
        raise HTTPException(status_code=404, detail="User not found")
    if claim_id is not None and not db.get(Claim, claim_id):
        raise HTTPException(status_code=404, detail="Claim not found")

    data = await file.read()
    storage_path = storage.save(file.filename or "upload", data)

    try:
        extracted = landingai.analyze_document(doc_type, file.filename or "upload", data)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Document extraction failed: {exc}") from exc

    validation_status = validate_document(doc_type, extracted)

    doc = Document(
        user_id=user_id,
        claim_id=claim_id,
        filename=file.filename or "upload",
        storage_path=storage_path,
        doc_type=doc_type,
        extracted_fields=extracted,
        validation_status=validation_status,
    )
    db.add(doc)

    if doc_type == DocType.POLICY and extracted.get("policy_number"):
        _upsert_policy(db, user_id, extracted)

    db.commit()
    db.refresh(doc)
    return doc


def _upsert_policy(db: Session, user_id: int, extracted: dict) -> Policy:
    """Creates or updates the user's policy from extracted policy fields."""
    policy = (
        db.query(Policy)
        .filter(Policy.user_id == user_id, Policy.policy_number == extracted["policy_number"])
        .first()
    )
    if policy is None:
        policy = Policy(user_id=user_id, policy_number=extracted["policy_number"])
        db.add(policy)
    policy.provider_name = extracted.get("provider_name") or policy.provider_name
    policy.provider_phone = extracted.get("provider_phone") or policy.provider_phone
    policy.coverage_details = _as_dict(extracted.get("coverage_details")) or policy.coverage_details or {}
    return policy


def _as_dict(value) -> dict:
    """Wraps a coverage value in a dict; ADE may return a string summary."""
    if isinstance(value, dict):
        return value
    return {"summary": value} if value else {}


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, db: Session = Depends(get_db)) -> Document:
    """Fetches a stored document and its extracted fields."""
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc
