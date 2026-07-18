"""Tests for the claim state machine transitions."""

import pytest

from app.agent.state_machine import (
    ClaimEvent,
    InvalidTransition,
    allowed_events,
    next_state,
)
from app.models.enums import ClaimState


def test_happy_path_to_approved():
    s = ClaimState.INTAKE
    s = next_state(s, ClaimEvent.INCIDENT_CAPTURED)
    assert s == ClaimState.DOCS_PENDING
    s = next_state(s, ClaimEvent.DOCS_COMPLETE)
    assert s == ClaimState.PACKET_READY
    s = next_state(s, ClaimEvent.USER_CONFIRMED)
    assert s == ClaimState.CALLING_PROVIDER
    s = next_state(s, ClaimEvent.CALL_STARTED)
    assert s == ClaimState.AWAITING_PROVIDER
    s = next_state(s, ClaimEvent.PROVIDER_APPROVED)
    assert s == ClaimState.APPROVED
    s = next_state(s, ClaimEvent.FINALIZED)
    assert s == ClaimState.DONE


def test_resubmit_loops_back_to_calling():
    s = ClaimState.AWAITING_PROVIDER
    s = next_state(s, ClaimEvent.PROVIDER_NEEDS_MORE)
    assert s == ClaimState.RESUBMIT
    s = next_state(s, ClaimEvent.USER_CONFIRMED)
    assert s == ClaimState.CALLING_PROVIDER


def test_denied_path():
    s = next_state(ClaimState.AWAITING_PROVIDER, ClaimEvent.PROVIDER_DENIED)
    assert s == ClaimState.DENIED
    assert next_state(s, ClaimEvent.FINALIZED) == ClaimState.DONE


def test_invalid_transition_raises():
    with pytest.raises(InvalidTransition):
        next_state(ClaimState.INTAKE, ClaimEvent.PROVIDER_APPROVED)


def test_allowed_events():
    assert ClaimEvent.INCIDENT_CAPTURED in allowed_events(ClaimState.INTAKE)
    assert allowed_events(ClaimState.DONE) == []
