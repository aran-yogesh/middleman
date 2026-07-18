"""Import every model so Alembic autogenerate and Base.metadata see them."""

from app.models.call import Call
from app.models.claim import Claim
from app.models.document import Document
from app.models.enums import (
    CallDirection,
    CallStatus,
    ClaimState,
    DocType,
    ValidationStatus,
)
from app.models.policy import Policy
from app.models.user import User

__all__ = [
    "Call",
    "Claim",
    "Document",
    "Policy",
    "User",
    "CallDirection",
    "CallStatus",
    "ClaimState",
    "DocType",
    "ValidationStatus",
]
