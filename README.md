# Middleman

An AI voice agent that files insurance claims for you. You upload your policy and
report an incident by voice; the agent calls the insurance provider to file and
follow up, then sends you a summary + transcript after every call.

Hackathon MVP: FastAPI + Postgres + LangGraph (one thread per claim) + LandingAI
document extraction + Vocal Bridge voice + a minimal React webapp.

---

## Architecture

```
Browser (React + @vocalbridgeai/react)
   │  mic / transcript          │ query_agent → agent_response
   ▼                            ▼
FastAPI  ──/api/voice-token──▶ Vocal Bridge (2 web agents: inbound, outbound)
   │  /api/agent/query  ──▶ LangGraph claim thread (Postgres checkpointer)
   │  /documents/upload ──▶ LandingAI ADE (parse → extract)
   │  /webhooks/vocalbridge/call-completed ──▶ store transcript + outcome, notify
   ▼
Postgres (users, policies, claims, calls, documents) + LangGraph checkpoints
```

- **One LangGraph `thread_id` per claim.** User/policy data lives in normal tables
  and is injected into the thread as read-only context, so the outbound agent sees
  everything the inbound call learned.
- **Two personas, one agent:** user-facing (inbound, warm) and provider-facing
  (outbound, professional, answers only from the claim packet).
- Secrets are server-side only; the Vocal Bridge key is minted per session via
  `/api/voice-token`.

## Claim state machine

```
intake → docs_pending → packet_ready → calling_provider → awaiting_provider
      → resubmit ↺ calling_provider   → approved | denied → done
```

---

## Setup

### 1. Environment

```bash
cp .env.example .env
# Fill in: OPENAI_API_KEY, LANDINGAI_API_KEY, VOCALBRIDGE_API_KEY,
#          VOCALBRIDGE_AGENT_INBOUND_ID, VOCALBRIDGE_AGENT_OUTBOUND_ID
```

| Var | What |
|---|---|
| `DATABASE_URL` | Postgres (default matches docker-compose) |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | agent LLM (default `gpt-4o`) |
| `LANDINGAI_API_KEY` | ADE parse + extract (Bearer auth) |
| `VOCALBRIDGE_API_KEY` | `vb_…` account key, server-side only |
| `VOCALBRIDGE_AGENT_INBOUND_ID` | Middleman Claims Agent (user-facing) |
| `VOCALBRIDGE_AGENT_OUTBOUND_ID` | Middleman Outbound Agent (provider-facing) |

### 2. Run with Docker (Postgres + API)

```bash
docker compose up --build       # API on :8000, applies migrations automatically
```

### 3. Run locally (without Docker)

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head            # needs a Postgres reachable via DATABASE_URL
python -m scripts.seed          # demo user + parsed policy + open claim
uvicorn app.main:app --reload   # http://localhost:8000/docs
```

### 4. Webapp

```bash
cd web
npm install
npm run dev                     # http://localhost:5173 (proxies to :8000)
```

---

## Vocal Bridge agents

Managed with the `vb` CLI (from the `vocal-bridge` Claude Code plugin / PyPI). Both
are **web** agents with AI-Agent integration pointed at this backend.

```bash
vb auth login vb_your_key
vb agent list                   # shows the two Middleman agents + ids
```

Put the two agent ids in `.env`. To recreate them, see the prompts in
`app/agent/prompts.py` and configure `--ai-agent-enabled true` + a post-processing
prompt (JSON outcome for the outbound agent).

---

## Demo script (one human plays both sides)

1. `npm run dev` + `uvicorn` running. Open http://localhost:5173.
2. **New demo claim** (or use the seeded claim id).
3. **Start Customer Call** → allow mic. As the *customer*, report the incident and
   say you want Middleman to contact your provider. Watch the live transcript.
4. End the call → the intake transcript + summary land on the claim.
5. **Assemble Packet** → **Confirm Provider Contact** (claim → `calling_provider`).
6. **Start Provider Call** → now answer as the *Acme insurance rep*. Middleman
   presents the claim from the packet, you give a reference number and timeline.
7. End the call → outbound transcript + parsed outcome (reference, timeline) appear
   on the **same** claim, and a summary notification fires (logged to console).

The full claim — status, both transcripts, and summaries — is also available at
`GET /claims/{id}`.

---

## Tests

```bash
pytest -q        # state machine, packet assembler, document pipeline,
                 # voice-token, query bridge, claim actions, webhook
```

## Key endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/users` · `/claims` | create user / open a claim |
| POST | `/documents/upload` | store → LandingAI parse+extract → validate |
| GET | `/claims/{id}` | full status + call history + transcripts |
| GET | `/claims/{id}/checklist` | required docs still missing |
| POST | `/claims/{id}/assemble-packet` · `/confirm-provider` | drive the state machine |
| POST | `/api/voice-token?agent=inbound\|outbound` | mint a per-session VB token |
| POST | `/api/agent/query` | `query_agent` bridge → the claim's LangGraph thread |
| POST | `/webhooks/vocalbridge/call-completed` | store transcript + outcome, notify |
