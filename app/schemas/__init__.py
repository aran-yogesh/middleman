"""Pydantic request/response schemas for the API layer."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.enums import (
    CallDirection,
    CallStatus,
    ClaimState,
    DocType,
    ValidationStatus,
)


class UserCreate(BaseModel):
    """Payload to register a policyholder."""

    name: str
    email: EmailStr
    phone: str | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    phone: str | None
    created_at: datetime


class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    provider_name: str | None
    provider_phone: str | None
    policy_number: str | None
    coverage_details: dict


class ClaimCreate(BaseModel):
    """Payload to open a new claim for a user."""

    user_id: int
    policy_id: int | None = None
    incident_summary: str | None = None


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    doc_type: DocType
    validation_status: ValidationStatus
    extracted_fields: dict | None
    created_at: datetime


class CallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    direction: CallDirection
    status: CallStatus
    vocalbridge_call_id: str | None
    transcript: str | None
    outcome: dict | None
    started_at: datetime
    ended_at: datetime | None


class ClaimOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    policy_id: int | None
    thread_id: str
    state: ClaimState
    incident_summary: str | None
    packet: dict | None
    reference_number: str | None
    follow_up_date: date | None
    created_at: datetime
    updated_at: datetime


class ClaimDetail(ClaimOut):
    """Full claim view with call history and documents (powers the frontend)."""

    calls: list[CallOut] = []
    documents: list[DocumentOut] = []
