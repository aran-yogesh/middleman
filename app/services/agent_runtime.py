"""Runs one LangGraph turn on a claim's thread for the query_agent bridge.

Both voice agents forward their `query_agent` calls here with the claim's
thread_id, so the outbound agent sees everything the inbound call learned.
"""

from typing import Any

from langchain_core.messages import HumanMessage

from app.agent.graph import build_agent_graph
from app.agent.checkpointer import postgres_checkpointer
from app.agent.llm import get_llm


def run_turn(thread_id: str, inputs: dict[str, Any], llm=None) -> str:
    """Invokes the claim's thread with `inputs` and returns the reply text.

    `inputs` carries persona, context, packet, and the new `messages`.
    Pass a fake `llm` in tests; production uses the OpenAI model and a
    Postgres checkpointer keyed by thread_id.
    """
    model = llm or get_llm()
    with postgres_checkpointer() as checkpointer:
        graph = build_agent_graph(model, checkpointer=checkpointer)
        result = graph.invoke(inputs, {"configurable": {"thread_id": thread_id}})
    return result["messages"][-1].content


def build_turn_inputs(persona: str, context: dict, query: str) -> dict[str, Any]:
    """Packs a query into graph inputs for the given persona and context.

    The packet is read from context (present once packet_ready) so the
    provider persona answers strictly from it.
    """
    return {
        "persona": persona,
        "context": context,
        "packet": context.get("packet"),
        "messages": [HumanMessage(content=query)],
    }
