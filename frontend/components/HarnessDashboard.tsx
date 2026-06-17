"use client";

import { useEffect, useState } from "react";
import { createRun, StageItem, ArtifactItem } from "@/lib/api";
import StageInspector from "@/components/StageInspector";
import { checklistIcon, useRunPolling } from "@/hooks/useRunPolling";

const EXAMPLE =
  "Build a FastAPI endpoint that accepts customer feedback and stores it in Postgres.";

export default function HarnessDashboard() {
  const [input, setInput] = useState(EXAMPLE);
  const [runId, setRunId] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [selectedStage, setSelectedStage] = useState("preflight");
  const { detail, events, stages, provenance, error } = useRunPolling(runId);

  useEffect(() => {
    if (detail?.current_node && detail.status === "running") {
      setSelectedStage(detail.current_node);
    }
  }, [detail?.current_node, detail?.status]);

  useEffect(() => {
    if (detail && (detail.status === "completed" || detail.status === "failed")) {
      setRunning(false);
    }
  }, [detail]);

  useEffect(() => {
    if (error) {
      setRunning(false);
    }
  }, [error]);

  const onRun = async () => {
    setSubmitError(null);
    setRunning(true);
    setRunId(null);
    setSelectedStage("preflight");
    try {
      const { run_id } = await createRun(input.trim());
      setRunId(run_id);
    } catch (e) {
      setSubmitError(e instanceof Error ? e.message : String(e));
      setRunning(false);
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>Agentic Delivery Harness</h1>
        <p className="sub">
          Planner → Generator → Evaluator with preflight, policies, artifacts, and traceability.
        </p>
      </header>

      <div className="composer">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={running}
          placeholder="Describe what to build…"
        />
        <div className="examples">
          <button type="button" className="chip" onClick={() => setInput(EXAMPLE)}>
            Feedback API example
          </button>
        </div>
        <button type="button" onClick={onRun} disabled={running || input.trim().length < 10}>
          {running ? "Running…" : "Run harness"}
        </button>
        {submitError && <p className="bad">{submitError}</p>}
        {error && <p className="bad">{error}</p>}
      </div>

      {runId && (
        <>
          <p className="sub">
            Run <span className="pill">{runId.slice(0, 8)}</span>
            {detail?.current_node && (
              <>
                {" "}
                · stage <span className="pill">{detail.current_node}</span>
              </>
            )}
            {detail?.verdict && (
              <>
                {" "}
                · verdict{" "}
                <span className={detail.verdict === "passed" ? "ok" : "bad"}>{detail.verdict}</span>
              </>
            )}
          </p>

          <StageInspector
            stages={stages}
            selectedStage={selectedStage}
            onSelectStage={setSelectedStage}
          />

          <div className="grid secondary-grid">
            <div className="card">
              <h2>Progress</h2>
              <ul className="checklist">
                {(detail?.stage_checklist ?? []).map((s: StageItem) => (
                  <li key={s.name}>
                    {checklistIcon(s.status)} {s.name}{" "}
                    <span className="sub">({s.status})</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="card">
              <h2>Artifacts</h2>
              {(detail?.artifacts ?? []).map((a: ArtifactItem) => (
                <div key={a.key} className="artifact-row">
                  <span>{a.key}</span>
                  <span className={a.present ? "ok" : "sub"}>{a.present ? "present" : "missing"}</span>
                </div>
              ))}
            </div>

            <div className="card">
              <h2>Timeline</h2>
              <div className="timeline">
                {events.map((e, i) => (
                  <div key={i} className="timeline-row">
                    <span className="sub">{e.timestamp.slice(11, 19)}</span> [{e.node}] {e.type}
                    {e.payload?.verdict ? ` → ${String(e.payload.verdict)}` : ""}
                    {e.payload?.path ? ` · ${String(e.payload.path)}` : ""}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {detail?.report_summary && (
            <div className="card final">
              <h2>Final output</h2>
              <p>{detail.report_summary}</p>
              {provenance && (
                <>
                  <h3 className="sub">Provenance</h3>
                  <pre className="provenance">{JSON.stringify(provenance, null, 2)}</pre>
                </>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
