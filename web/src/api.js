// Thin wrappers over the FastAPI backend (same-origin via the Vite proxy).

async function jsonFetch(url, options) {
  const resp = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!resp.ok) throw new Error(`${resp.status} ${await resp.text()}`);
  return resp.json();
}

export const api = {
  createUser: (body) => jsonFetch("/users", { method: "POST", body: JSON.stringify(body) }),

  createClaim: (body) => jsonFetch("/claims", { method: "POST", body: JSON.stringify(body) }),

  getClaim: (id) => jsonFetch(`/claims/${id}`),

  checklist: (id) => jsonFetch(`/claims/${id}/checklist`),

  assemblePacket: (id) => jsonFetch(`/claims/${id}/assemble-packet`, { method: "POST" }),

  confirmProvider: (id) => jsonFetch(`/claims/${id}/confirm-provider`, { method: "POST" }),

  // Forward a query_agent event to the claim's LangGraph thread.
  queryAgent: (body) =>
    jsonFetch("/api/agent/query", { method: "POST", body: JSON.stringify(body) }),

  // Report a finished call so the transcript + outcome land on the claim.
  callCompleted: (body) =>
    jsonFetch("/webhooks/vocalbridge/call-completed", {
      method: "POST",
      body: JSON.stringify(body),
    }),
};
