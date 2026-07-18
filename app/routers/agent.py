"""The query_agent bridge: voice agents ask the claim's LangGraph thread."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Claim
from app.services.agent_runtime import build_turn_inputs, run_turn
from app.services.claim_service import build_context

router = APIRouter(prefix="/api/agent", tags=["agent"])

# Which voice agent maps to which persona in the graph.
_PERSONA = {"inbound": "user", "outbound": "provider"}


class AgentQuery(BaseModel):
    """A query_agent forward from the voice client."""

    thread_id: str
    query: str
    agent: str = "inbound"  # inbound | outbound


class AgentReply(BaseModel):
    response: str


@router.post("/query", response_model=AgentReply)
def query_agent(payload: AgentQuery, db: Session = Depends(get_db)) -> AgentReply:
    """Runs the claim's thread and returns text for the agent to speak."""
    claim = db.query(Claim).filter(Claim.thread_id == payload.thread_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Unknown thread_id")

    context = build_context(claim)
    context["packet"] = claim.packet  # provider persona answers from this
    persona = _PERSONA.get(payload.agent, "user")

    inputs = build_turn_inputs(persona, context, payload.query)
    return AgentReply(response=run_turn(claim.thread_id, inputs))
