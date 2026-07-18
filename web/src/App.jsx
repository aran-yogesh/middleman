import { useState } from "react";
import { api } from "./api";
import ClaimView from "./ClaimView";
import "./styles.css";

// Entry screen: pick an existing claim by id, or spin up a fresh demo claim
// (creates a user + claim in one click).
export default function App() {
  const [claimId, setClaimId] = useState(null);
  const [idInput, setIdInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function newDemoClaim() {
    setBusy(true);
    setError("");
    try {
      const email = `demo+${Date.now()}@example.com`;
      const user = await api.createUser({ name: "Demo Customer", email });
      const claim = await api.createClaim({ user_id: user.id, incident_summary: "" });
      setClaimId(claim.id);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="app">
      <h1>Middleman</h1>
      <p className="tagline">AI voice agent that files insurance claims for you.</p>

      {!claimId ? (
        <div className="start">
          <button onClick={newDemoClaim} disabled={busy}>
            {busy ? "Creating…" : "➕ New demo claim"}
          </button>
          <div className="or">or</div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (idInput) setClaimId(Number(idInput));
            }}
          >
            <input
              placeholder="Open claim id…"
              value={idInput}
              onChange={(e) => setIdInput(e.target.value)}
            />
            <button type="submit">Open</button>
          </form>
          {error && <p className="error">{error}</p>}
        </div>
      ) : (
        <div>
          <button className="link" onClick={() => setClaimId(null)}>← back</button>
          <ClaimView claimId={claimId} />
        </div>
      )}
    </div>
  );
}
