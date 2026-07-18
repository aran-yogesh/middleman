"""Voice token minting for Vocal Bridge (key stays server-side).

Frontend calls this with ?agent=inbound|outbound and an optional
thread_id so the client can tag query_agent forwards to the right claim.
"""

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from app.services.vocalbridge import VocalBridgeService, get_vocalbridge

router = APIRouter(prefix="/api/voice-token", tags=["voice"])


@router.post("")
def mint_voice_token(
    agent: str = Query("inbound", pattern="^(inbound|outbound)$"),
    participant_name: str = Query("User"),
    vb: VocalBridgeService = Depends(get_vocalbridge),
) -> dict:
    """Mints a per-session Vocal Bridge/LiveKit token for the chosen agent."""
    try:
        return vb.mint_token(agent, participant_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Token request failed: {exc}") from exc
