"""The LangGraph state object carried through a single claim's thread."""

from typing import Annotated, Any, TypedDict

from langgraph.graph.message import add_messages

from app.models.enums import ClaimState


class ClaimGraphState(TypedDict, total=False):
    """State persisted per claim thread by the Postgres checkpointer.

    User/policy data lives in the DB and is injected here as `context`;
    it is not owned by the thread.
    """

    claim_id: int
    thread_id: str
    state: ClaimState

    # Injected read-only context (policyholder + policy + docs snapshot).
    context: dict[str, Any]

    # Conversation with whoever is on the call (user or provider).
    messages: Annotated[list, add_messages]

    # Which persona to drive: "user" (inbound) or "provider" (outbound).
    persona: str

    # Assembled claim packet once packet_ready.
    packet: dict[str, Any]

    # Parsed outcome of the most recent completed call.
    last_outcome: dict[str, Any]
