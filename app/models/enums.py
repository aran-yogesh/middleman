"""Enumerations shared across models and the agent state machine."""

import enum


class ClaimState(str, enum.Enum):
    """The lifecycle states a claim moves through (see build spec)."""

    INTAKE = "intake"
    DOCS_PENDING = "docs_pending"
    PACKET_READY = "packet_ready"
    CALLING_PROVIDER = "calling_provider"
    AWAITING_PROVIDER = "awaiting_provider"
    RESUBMIT = "resubmit"
    APPROVED = "approved"
    DENIED = "denied"
    DONE = "done"


class CallDirection(str, enum.Enum):
    """Who initiated the call."""

    INBOUND = "inbound"   # user -> agent
    OUTBOUND = "outbound"  # agent -> insurance provider


class CallStatus(str, enum.Enum):
    """Where a call is in its own lifecycle."""

    INITIATED = "initiated"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class DocType(str, enum.Enum):
    """The kinds of documents we parse."""

    POLICY = "policy"
    BILL = "bill"
    RECEIPT = "receipt"
    PHOTO = "photo"
    OTHER = "other"


class ValidationStatus(str, enum.Enum):
    """Result of validating an extracted document against the checklist."""

    PENDING = "pending"
    VALID = "valid"
    INVALID = "invalid"
    MISSING = "missing"
