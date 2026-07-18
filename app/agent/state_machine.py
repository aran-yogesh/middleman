"""The claim state machine as a pure, testable transition table.

States (from the spec):
  intake -> docs_pending -> packet_ready -> calling_provider ->
  awaiting_provider -> resubmit (loops to calling_provider) ->
  approved | denied -> done
"""

import enum

from app.models.enums import ClaimState


class ClaimEvent(str, enum.Enum):
    """Events that drive a claim between states."""

    INCIDENT_CAPTURED = "incident_captured"   # intake done
    DOCS_REQUESTED = "docs_requested"         # agent asked for docs
    DOCS_COMPLETE = "docs_complete"           # checklist satisfied
    USER_CONFIRMED = "user_confirmed"         # user approved calling provider
    CALL_STARTED = "call_started"             # outbound call placed
    PROVIDER_APPROVED = "provider_approved"
    PROVIDER_DENIED = "provider_denied"
    PROVIDER_NEEDS_MORE = "provider_needs_more"  # resubmit loop
    FINALIZED = "finalized"                    # wrap up -> done


# (current_state, event) -> next_state
_TRANSITIONS: dict[tuple[ClaimState, ClaimEvent], ClaimState] = {
    (ClaimState.INTAKE, ClaimEvent.INCIDENT_CAPTURED): ClaimState.DOCS_PENDING,
    (ClaimState.DOCS_PENDING, ClaimEvent.DOCS_COMPLETE): ClaimState.PACKET_READY,
    (ClaimState.PACKET_READY, ClaimEvent.USER_CONFIRMED): ClaimState.CALLING_PROVIDER,
    (ClaimState.CALLING_PROVIDER, ClaimEvent.CALL_STARTED): ClaimState.AWAITING_PROVIDER,
    (ClaimState.AWAITING_PROVIDER, ClaimEvent.PROVIDER_APPROVED): ClaimState.APPROVED,
    (ClaimState.AWAITING_PROVIDER, ClaimEvent.PROVIDER_DENIED): ClaimState.DENIED,
    (ClaimState.AWAITING_PROVIDER, ClaimEvent.PROVIDER_NEEDS_MORE): ClaimState.RESUBMIT,
    (ClaimState.RESUBMIT, ClaimEvent.USER_CONFIRMED): ClaimState.CALLING_PROVIDER,
    (ClaimState.APPROVED, ClaimEvent.FINALIZED): ClaimState.DONE,
    (ClaimState.DENIED, ClaimEvent.FINALIZED): ClaimState.DONE,
}

# Terminal states that accept no further events.
TERMINAL_STATES = {ClaimState.DONE}


class InvalidTransition(Exception):
    """Raised when an event is not allowed from the current state."""


def next_state(current: ClaimState, event: ClaimEvent) -> ClaimState:
    """Returns the state reached by applying `event` to `current`.

    Raises InvalidTransition if the (state, event) pair is not defined.
    """
    try:
        return _TRANSITIONS[(current, event)]
    except KeyError as exc:
        raise InvalidTransition(f"Cannot apply {event.value} from {current.value}") from exc


def allowed_events(current: ClaimState) -> list[ClaimEvent]:
    """Lists the events valid from the current state (for UI/agent hints)."""
    return [event for (state, event) in _TRANSITIONS if state == current]
