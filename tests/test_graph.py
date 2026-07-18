"""Tests for the LangGraph agent and call-completion parsing (fake LLM)."""

from langchain_core.messages import AIMessage, HumanMessage

from app.agent.call_completion import (
    llm_extractor,
    outcome_to_event,
    parse_transcript,
)
from app.agent.graph import build_agent_graph
from app.agent.state_machine import ClaimEvent
from app.models.enums import CallDirection


class FakeLLM:
    """Records the messages it receives and returns a canned AIMessage."""

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.last_messages = None

    def invoke(self, messages):
        self.last_messages = messages
        return AIMessage(content=self.reply)


def test_graph_runs_persona_and_persists_thread():
    llm = FakeLLM("Hi, this is Middleman. Can you confirm your name?")
    graph = build_agent_graph(llm)  # default MemorySaver
    config = {"configurable": {"thread_id": "claim-test-1"}}

    out = graph.invoke(
        {
            "persona": "user",
            "context": {"policyholder": {"name": "Dana"}},
            "messages": [HumanMessage(content="I want to file a claim")],
        },
        config,
    )
    assert out["messages"][-1].content.startswith("Hi, this is Middleman")
    # The system prompt for the user persona should have been prepended.
    assert "POLICYHOLDER" in llm.last_messages[0].content

    # Second turn on the same thread reuses persisted state.
    out2 = graph.invoke({"messages": [HumanMessage(content="Dana")]}, config)
    assert len(out2["messages"]) == 4  # 2 human + 2 ai across turns


def test_provider_persona_uses_packet():
    llm = FakeLLM("Calling on behalf of the policyholder regarding claim ACME-999.")
    graph = build_agent_graph(llm)
    graph.invoke(
        {
            "persona": "provider",
            "packet": {"policy_number": "ACME-999"},
            "messages": [HumanMessage(content="Acme claims, how can I help?")],
        },
        {"configurable": {"thread_id": "claim-test-2"}},
    )
    assert "CLAIM PACKET" in llm.last_messages[0].content
    assert "ACME-999" in llm.last_messages[0].content


def test_parse_transcript_normalizes_date():
    llm = FakeLLM(
        '{"status": "approved", "reference_number": "REF-42", '
        '"next_steps": "check mailed", "follow_up_date": "2026-08-01", "summary": "Approved."}'
    )
    outcome = parse_transcript("...transcript...", llm_extractor(llm))
    assert outcome["status"] == "approved"
    assert outcome["reference_number"] == "REF-42"
    assert outcome["follow_up_date"].isoformat() == "2026-08-01"


def test_parse_transcript_handles_fenced_json():
    llm = FakeLLM('```json\n{"status": "denied", "reference_number": null}\n```')
    outcome = parse_transcript("x", llm_extractor(llm))
    assert outcome["status"] == "denied"
    assert outcome["follow_up_date"] is None


def test_outcome_to_event_mapping():
    assert outcome_to_event(CallDirection.OUTBOUND, {"status": "approved"}) == ClaimEvent.PROVIDER_APPROVED
    assert outcome_to_event(CallDirection.OUTBOUND, {"status": "needs_more_info"}) == ClaimEvent.PROVIDER_NEEDS_MORE
    # Inbound calls don't drive provider transitions.
    assert outcome_to_event(CallDirection.INBOUND, {"status": "approved"}) is None
