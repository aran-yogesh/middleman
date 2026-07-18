"""The per-claim LangGraph: a conversational agent with a Postgres checkpointer.

One thread_id per claim. The graph drives whichever persona the current
call needs; user/policy data is injected as `context` and never owned by
the thread.
"""

from typing import Callable

from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.agent.prompts import render_system_prompt
from app.agent.state import ClaimGraphState


def _agent_node(llm) -> Callable[[ClaimGraphState], dict]:
    """Builds the single LLM node, closed over the model to use."""

    def agent(state: ClaimGraphState) -> dict:
        """Produces the next assistant turn for the active persona."""
        system = render_system_prompt(
            persona=state.get("persona", "user"),
            context=state.get("context", {}),
            packet=state.get("packet"),
        )
        response = llm.invoke([SystemMessage(content=system), *state.get("messages", [])])
        return {"messages": [response]}

    return agent


def build_agent_graph(llm, checkpointer=None):
    """Compiles the claim agent graph.

    Pass a fake `llm` (any object with `.invoke`) and the default in-memory
    checkpointer in tests; pass ChatOpenAI + a PostgresSaver in prod.
    """
    graph = StateGraph(ClaimGraphState)
    graph.add_node("agent", _agent_node(llm))
    graph.add_edge(START, "agent")
    graph.add_edge("agent", END)
    return graph.compile(checkpointer=checkpointer or MemorySaver())
