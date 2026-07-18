"""Assembles the structured claim packet handed to the provider-facing agent.

Pure functions (no DB, no LLM) so the assembler is trivially testable.
"""

from typing import Any


def assemble_packet(context: dict[str, Any]) -> dict[str, Any]:
    """Builds the claim packet JSON from a claim's injected context.

    `context` is the snapshot the graph is given: policyholder, policy,
    incident summary, and the list of validated documents. Returns the
    structured packet: policyholder, policy number, incident summary,
    itemized amounts, and an evidence list.
    """
    policyholder = context.get("policyholder", {})
    policy = context.get("policy", {})
    documents = context.get("documents", [])

    line_items, total = _itemize(documents)

    return {
        "policyholder": {
            "name": policyholder.get("name"),
            "email": policyholder.get("email"),
            "phone": policyholder.get("phone"),
        },
        "policy_number": policy.get("policy_number"),
        "provider_name": policy.get("provider_name"),
        "provider_phone": policy.get("provider_phone"),
        "incident_summary": context.get("incident_summary"),
        "itemized_amounts": line_items,
        "total_amount": total,
        "evidence": [_evidence_entry(d) for d in documents],
    }


def _itemize(documents: list[dict[str, Any]]) -> tuple[list[dict], float]:
    """Collects line items and sums totals across bill/receipt documents."""
    line_items: list[dict] = []
    total = 0.0
    for doc in documents:
        fields = doc.get("extracted_fields") or {}
        for item in fields.get("line_items") or []:
            line_items.append(item)
        amount = _to_float(fields.get("total_amount"))
        if amount is not None:
            total += amount
    return line_items, round(total, 2)


def _evidence_entry(doc: dict[str, Any]) -> dict[str, Any]:
    """One evidence-list entry describing a supporting document."""
    return {
        "document_id": doc.get("id"),
        "type": doc.get("doc_type"),
        "filename": doc.get("filename"),
    }


def _to_float(value: Any) -> float | None:
    """Parses a currency-ish value to float, tolerating '$' and commas."""
    if value is None:
        return None
    try:
        return float(str(value).replace("$", "").replace(",", "").strip())
    except (ValueError, AttributeError):
        return None
