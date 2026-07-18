"""FastAPI application entrypoint: mounts all routers."""

from fastapi import FastAPI

from app.routers import agent, claims, documents, users, voice, webhooks

app = FastAPI(title="Middleman", description="AI voice agent that files insurance claims.")

app.include_router(users.router)
app.include_router(documents.router)
app.include_router(claims.router)
app.include_router(webhooks.router)
app.include_router(voice.router)
app.include_router(agent.router)


@app.get("/health", tags=["health"])
def health() -> dict:
    """Liveness probe."""
    return {"status": "ok"}
