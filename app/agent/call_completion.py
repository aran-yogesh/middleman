"""Parses a finished call transcript into a structured outcome.

Runs on EVERY call completion (inbound or outbound). Extraction is
delegated to an injectable function so tests can bypass the LLM.
"""

import json
from datetime import date
from typing import Any, Callable

from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.state_machine import ClaimEvent
from app.models.enums import CallDirection

_EXTRACTION_PROMPT = """You extract structured claim outcomes from a call transcript.
Return ONLY a JSON object with these keys:
  "status": one of "approved", "denied", "needs_more_info", "in_progress"
  "reference_number": the claim/reference number mentioned, or null
  "next_steps": short string of what happens next, or null
  "follow_up_date": an ISO date (YYYY-MM-DD) if one was given, else null
  "summary": one or two sentence summary of the call
Do not include any prose outside the JSON."""

# Provider-call status -> the state-machine event it fires.
_STATUS_TO_EVENT = {
    "approved": ClaimEvent.PROVIDER_APPROVED,
    "denied": ClaimEvent.PROVIDER_DENIED,
    "needs_more_info": ClaimEvent.PROVIDER_NEEDS_MORE,
}


def parse_transcript(transcript: str, extractor: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
    """Turns a transcript into a normalized outcome dict via `extractor`."""
    outcome = extractor(transcript)
    # Normalize the follow-up date to a date object when present.
    raw_date = outcome.get("follow_up_date")
    outcome["follow_up_date"] = _parse_date(raw_date)
    return outcome


def llm_extractor(llm) -> Callable[[str], dict[str, Any]]:
    """Returns an extractor that asks the LLM for the structured outcome."""

    def extract(transcript: str) -> dict[str, Any]:
        response = llm.invoke(
            [SystemMessage(content=_EXTRACTION_PROMPT), HumanMessage(content=transcript)]
        )
        return _loads_json(response.content)

    return extract


def outcome_to_event(direction: CallDirection, outcome: dict[str, Any]) -> ClaimEvent | None:
    """Maps a parsed outcome to the state-machine event it should trigger.

    Inbound (user) calls don't drive provider transitions here; the agent
    advances intake/docs states separately.
    """
    if direction != CallDirection.OUTBOUND:
        return None
    return _STATUS_TO_EVENT.get(outcome.get("status", ""))


def _parse_date(value: Any) -> date | None:
    """Parses an ISO date string to a date, tolerating None/garbage."""
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _loads_json(content: Any) -> dict[str, Any]:
    """Parses a JSON object from possibly-fenced model output."""
    text = content if isinstance(content, str) else str(content)
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1].removeprefix("json").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"status": "in_progress", "summary": text[:500], "reference_number": None}
