"""Vocal Bridge server-side client: mints LiveKit session tokens.

The API key never leaves the backend. We pick the agent (inbound vs
outbound) per session and pass its id as X-Agent-Id.
"""

import httpx

from app.config import get_settings


class VocalBridgeService:
    """Thin wrapper over the Vocal Bridge token endpoint."""

    def __init__(self) -> None:
        settings = get_settings()
        self.api_key = settings.vocalbridge_api_key
        self.base_url = settings.vocalbridge_base_url.rstrip("/")
        self._agent_ids = {
            "inbound": settings.vocalbridge_agent_inbound_id,
            "outbound": settings.vocalbridge_agent_outbound_id,
        }

    def agent_id(self, which: str) -> str:
        """Maps 'inbound'/'outbound' to the configured agent UUID."""
        agent_id = self._agent_ids.get(which)
        if not agent_id:
            raise ValueError(f"No agent id configured for '{which}'")
        return agent_id

    def mint_token(self, which: str, participant_name: str) -> dict:
        """Requests a LiveKit access token for the given agent.

        Returns the Vocal Bridge response: livekit_url, token, room_name,
        participant_identity, expires_in.
        """
        resp = httpx.post(
            f"{self.base_url}/api/v1/token",
            headers={
                "X-API-Key": self.api_key,
                "X-Agent-Id": self.agent_id(which),
                "Content-Type": "application/json",
            },
            json={"participant_name": participant_name},
            timeout=30.0,
        )
        resp.raise_for_status()
        return resp.json()


def get_vocalbridge() -> VocalBridgeService:
    """FastAPI dependency returning a VocalBridgeService."""
    return VocalBridgeService()
