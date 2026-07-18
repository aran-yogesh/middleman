"""Tests for the claim packet assembler."""

from app.agent.packet import assemble_packet

CONTEXT = {
    "policyholder": {"name": "Dana", "email": "dana@example.com", "phone": "+15551112222"},
    "policy": {
        "policy_number": "ACME-999",
        "provider_name": "Acme Insurance",
        "provider_phone": "+18005551234",
    },
    "incident_summary": "Rear-ended at a stoplight on 2026-07-01.",
    "documents": [
        {
            "id": 1,
            "doc_type": "bill",
            "filename": "repair.pdf",
            "extracted_fields": {
                "total_amount": "$1,450.00",
                "line_items": [{"desc": "bumper", "amount": 1450}],
            },
        },
        {
            "id": 2,
            "doc_type": "receipt",
            "filename": "tow.pdf",
            "extracted_fields": {"total_amount": "200", "line_items": [{"desc": "tow"}]},
        },
    ],
}


def test_assemble_packet_core_fields():
    packet = assemble_packet(CONTEXT)
    assert packet["policyholder"]["name"] == "Dana"
    assert packet["policy_number"] == "ACME-999"
    assert packet["provider_phone"] == "+18005551234"
    assert packet["incident_summary"].startswith("Rear-ended")


def test_assemble_packet_totals_and_items():
    packet = assemble_packet(CONTEXT)
    # 1450 + 200, tolerant of $ and commas
    assert packet["total_amount"] == 1650.0
    assert len(packet["itemized_amounts"]) == 2


def test_assemble_packet_evidence_list():
    packet = assemble_packet(CONTEXT)
    assert {"document_id": 1, "type": "bill", "filename": "repair.pdf"} in packet["evidence"]
    assert len(packet["evidence"]) == 2


def test_assemble_packet_handles_empty_context():
    packet = assemble_packet({})
    assert packet["total_amount"] == 0.0
    assert packet["evidence"] == []
    assert packet["policy_number"] is None
