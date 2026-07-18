"""Validates a document's extracted fields against a required-docs checklist.

The agent uses this to decide what to still ask the user for before a
claim packet can be assembled.
"""

from typing import Any

from app.models.enums import DocType, ValidationStatus

# For each document type, the fields that must be present and non-empty.
REQUIRED_FIELDS: dict[DocType, list[str]] = {
    DocType.POLICY: ["policy_number", "provider_phone"],
    DocType.BILL: ["total_amount"],
    DocType.RECEIPT: ["total_amount"],
}

# What a complete claim needs at least one of.
REQUIRED_DOC_TYPES: list[DocType] = [DocType.POLICY, DocType.BILL]


def validate_document(doc_type: DocType, extracted: dict[str, Any] | None) -> ValidationStatus:
    """Returns VALID if all required fields for this doc type are present."""
    required = REQUIRED_FIELDS.get(doc_type)
    if required is None:
        return ValidationStatus.VALID  # no requirements -> nothing to fail
    if not extracted:
        return ValidationStatus.INVALID
    for field in required:
        if not extracted.get(field):
            return ValidationStatus.INVALID
    return ValidationStatus.VALID


def checklist_status(documents: list[Any]) -> dict[str, Any]:
    """Summarizes which required doc types are satisfied vs still missing.

    `documents` is a list of objects with `.doc_type` and
    `.validation_status`. Returns a dict the agent can turn into a request
    to the user.
    """
    valid_types = {
        d.doc_type
        for d in documents
        if d.validation_status == ValidationStatus.VALID
    }
    missing = [t.value for t in REQUIRED_DOC_TYPES if t not in valid_types]
    return {
        "complete": not missing,
        "missing_doc_types": missing,
        "have_doc_types": sorted({t.value for t in valid_types}),
    }
