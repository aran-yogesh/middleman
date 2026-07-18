"""Postgres checkpointer setup for persisting per-claim threads."""

from contextlib import contextmanager

from langgraph.checkpoint.postgres import PostgresSaver

from app.config import get_settings


def _psycopg_conn_string() -> str:
    """Converts the SQLAlchemy DATABASE_URL to a raw psycopg conn string."""
    return get_settings().database_url.replace("postgresql+psycopg://", "postgresql://")


@contextmanager
def postgres_checkpointer():
    """Yields a PostgresSaver, creating its tables on first use.

    Usage:
        with postgres_checkpointer() as cp:
            graph = build_agent_graph(llm, checkpointer=cp)
    """
    with PostgresSaver.from_conn_string(_psycopg_conn_string()) as saver:
        saver.setup()
        yield saver
