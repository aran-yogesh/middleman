import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import CallPanel from "./CallPanel";

// Full claim thread view: status, both call transcripts, post-call summaries,
// and the demo action buttons.
export default function ClaimView({ claimId }) {
  const [claim, setClaim] = useState(null);
  const [checklist, setChecklist] = useState(null);
  const [activeAgent, setActiveAgent] = useState(null);
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    try {
      setClaim(await api.getClaim(claimId));
      setChecklist(await api.checklist(claimId));
    } catch (e) {
      setError(String(e));
    }
  }, [claimId]);

  useEffect(() => {
    reload();
  }, [reload]);

  async function run(action) {
    setError("");
    try {
      await action();
      await reload();
    } catch (e) {
      setError(String(e));
    }
  }

  if (error) return <p className="error">{error}</p>;
  if (!claim) return <p>Loading claim…</p>;

  const canAssemble = checklist?.complete && ["intake", "docs_pending"].includes(claim.state);
  const canConfirm = claim.state === "packet_ready";
  const canCallProvider = claim.state === "calling_provider";

  return (
    <div className="claim">
      <header>
        <h2>Claim #{claim.id}</h2>
        <span className={`badge state-${claim.state}`}>{claim.state}</span>
      </header>

      <section className="grid">
        <div>
          <h4>Status</h4>
          <ul className="kv">
            <li><span>Thread</span><code>{claim.thread_id}</code></li>
            <li><span>Reference</span>{claim.reference_number || "—"}</li>
            <li><span>Follow-up</span>{claim.follow_up_date || "—"}</li>
            <li><span>Incident</span>{claim.incident_summary || "—"}</li>
          </ul>
        </div>
        <div>
          <h4>Documents checklist</h4>
          {checklist ? (
            <p>
              {checklist.complete
                ? "✅ All required documents present."
                : `Missing: ${checklist.missing_doc_types.join(", ") || "none"}`}
            </p>
          ) : "…"}
        </div>
      </section>

      <section className="actions">
        <button onClick={() => setActiveAgent("inbound")}>🎙️ Start Customer Call</button>
        <button disabled={!canAssemble} onClick={() => run(() => api.assemblePacket(claim.id))}>
          📦 Assemble Packet
        </button>
        <button disabled={!canConfirm} onClick={() => run(() => api.confirmProvider(claim.id))}>
          ✅ Confirm Provider Contact
        </button>
        <button
          disabled={!canCallProvider}
          className={canCallProvider ? "ready" : ""}
          onClick={() => setActiveAgent("outbound")}
        >
          📞 Start Provider Call
        </button>
      </section>

      {activeAgent && (
        <CallPanel
          agent={activeAgent}
          threadId={claim.thread_id}
          onDone={() => {
            setActiveAgent(null);
            reload();
          }}
        />
      )}

      {claim.packet && (
        <section>
          <h4>Claim packet</h4>
          <pre className="packet">{JSON.stringify(claim.packet, null, 2)}</pre>
        </section>
      )}

      <section>
        <h4>Call history</h4>
        {claim.calls.length === 0 && <p><em>No calls yet.</em></p>}
        {claim.calls.map((c) => (
          <div key={c.id} className="call-record">
            <div className="call-head">
              <span className={`badge dir-${c.direction}`}>{c.direction}</span>
              <span>{c.status}</span>
            </div>
            {c.outcome && (
              <p className="summary">
                {c.outcome.user_summary || c.outcome.summary || JSON.stringify(c.outcome)}
              </p>
            )}
            {c.transcript && <pre className="transcript">{c.transcript}</pre>}
          </div>
        ))}
      </section>
    </div>
  );
}
