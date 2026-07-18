import { useEffect, useRef } from "react";
import {
  VocalBridgeProvider,
  useVocalBridge,
  useTranscript,
  useAgentActions,
} from "@vocalbridgeai/react";
import { api } from "./api";

// One live call with a Vocal Bridge web agent. `agent` is "inbound" or
// "outbound"; the token route maps it to the right agent id server-side.
export default function CallPanel({ agent, threadId, onDone }) {
  const direction = agent === "inbound" ? "inbound" : "outbound";
  return (
    <VocalBridgeProvider
      auth={{ tokenUrl: `/api/voice-token?agent=${agent}` }}
      participantName={agent === "inbound" ? "Customer" : "Insurance Rep"}
    >
      <CallInner agent={agent} direction={direction} threadId={threadId} onDone={onDone} />
    </VocalBridgeProvider>
  );
}

function CallInner({ agent, direction, threadId, onDone }) {
  const { state, connect, disconnect, toggleMicrophone, isMicrophoneEnabled, sendAction } =
    useVocalBridge();
  const { transcript } = useTranscript();

  // Keep the latest transcript reachable from async handlers.
  const transcriptRef = useRef(transcript);
  useEffect(() => {
    transcriptRef.current = transcript;
  }, [transcript]);

  // When the voice agent delegates, answer from the claim's LangGraph thread.
  useAgentActions(async (action, payload) => {
    if (action !== "query_agent") return;
    const query = payload?.query || payload?.text || payload?.question || "";
    try {
      const { response } = await api.queryAgent({ thread_id: threadId, query, agent });
      await sendAction("agent_response", { response });
    } catch (err) {
      await sendAction("agent_response", {
        response: "One moment — I'll follow up on that detail.",
      });
      console.error("query_agent bridge failed", err);
    }
  });

  async function endCall() {
    const text = transcriptRef.current
      .map((e) => `${e.role === "user" ? "Caller" : "Agent"}: ${e.text}`)
      .join("\n");
    try {
      await api.callCompleted({ thread_id: threadId, direction, transcript: text });
    } catch (err) {
      console.error("callCompleted failed", err);
    }
    disconnect();
    onDone?.();
  }

  const title = agent === "inbound" ? "Customer Call" : "Provider Call";

  return (
    <div className="call-panel">
      <h3>{title}</h3>
      {state !== "connected" ? (
        <button onClick={connect} disabled={state === "connecting"}>
          {state === "connecting" ? "Connecting…" : `Start ${title}`}
        </button>
      ) : (
        <div className="call-controls">
          <button onClick={toggleMicrophone}>{isMicrophoneEnabled ? "Mute" : "Unmute"}</button>
          <button onClick={endCall}>End &amp; save call</button>
        </div>
      )}
      <div className="transcript live">
        {transcript.length === 0 && <em>Transcript will appear here as you speak…</em>}
        {transcript.map((e, i) => (
          <p key={i}>
            <strong>{e.role === "user" ? "You" : "Agent"}:</strong> {e.text}
          </p>
        ))}
      </div>
    </div>
  );
}
