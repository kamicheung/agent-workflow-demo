"use client";

import { StageSection, StagesResponse, TraceEvent } from "@/lib/api";

type Props = {
  stages: StagesResponse | null;
  selectedStage: string;
  onSelectStage: (id: string) => void;
};

function statusClass(status: string) {
  switch (status) {
    case "done":
      return "ok";
    case "active":
      return "warn";
    case "failed":
      return "bad";
    default:
      return "sub";
  }
}

function CheckList({ items }: { items: Array<Record<string, unknown>> }) {
  if (!items.length) return <p className="sub">No checks yet.</p>;
  return (
    <ul className="checklist stage-checks">
      {items.map((item, i) => {
        const status = String(item.status ?? "unknown");
        const id = String(item.id ?? i);
        const detail = item.detail ? String(item.detail) : null;
        return (
          <li key={id}>
            <span className={status === "passed" ? "ok" : status === "failed" ? "bad" : "sub"}>
              {status === "passed" ? "✓" : status === "failed" ? "✗" : "○"}
            </span>{" "}
            <strong>{id}</strong>
            {item.recipe_id ? ` · recipe ${String(item.recipe_id)}` : ""}
            {Array.isArray(item.policy_ids)
              ? ` · policies ${(item.policy_ids as string[]).join(", ")}`
              : ""}
            {detail && <pre className="check-detail">{detail}</pre>}
          </li>
        );
      })}
    </ul>
  );
}

function JsonBlock({ value }: { value: unknown }) {
  if (value == null) return <p className="sub">Not available yet.</p>;
  return <pre className="stage-pre">{JSON.stringify(value, null, 2)}</pre>;
}

function TextBlock({ value }: { value: unknown }) {
  if (value == null || value === "") return <p className="sub">Not available yet.</p>;
  return <pre className="stage-pre">{String(value)}</pre>;
}

function FilesBlock({ files }: { files: Record<string, string> }) {
  const names = Object.keys(files);
  if (!names.length) return <p className="sub">No generated files yet.</p>;
  return (
    <div className="file-tabs">
      {names.map((name) => (
        <details key={name} className="file-panel">
          <summary>{name}</summary>
          <pre className="stage-pre">{files[name]}</pre>
        </details>
      ))}
    </div>
  );
}

function SectionBody({ section }: { section: StageSection }) {
  switch (section.kind) {
    case "text":
      return <TextBlock value={section.content} />;
    case "json":
      return <JsonBlock value={section.content} />;
    case "checks":
      return (
        <CheckList
          items={
            Array.isArray(section.content) ? (section.content as Array<Record<string, unknown>>) : []
          }
        />
      );
    case "files":
      return <FilesBlock files={(section.content as Record<string, string>) ?? {}} />;
    case "events":
      return (
        <div className="timeline">
          {(Array.isArray(section.content) ? section.content : []).map((e: TraceEvent, i: number) => (
            <div key={i} className="timeline-row">
              <span className="sub">{e.timestamp.slice(11, 19)}</span> {e.type}
              {e.payload?.verdict ? ` → ${String(e.payload.verdict)}` : ""}
            </div>
          ))}
        </div>
      );
    default:
      return <JsonBlock value={section.content} />;
  }
}

export default function StageInspector({ stages, selectedStage, onSelectStage }: Props) {
  if (!stages) {
    return (
      <div className="card stage-inspector">
        <h2>Stage inspector</h2>
        <p className="sub">Waiting for run data…</p>
      </div>
    );
  }

  const active = stages.stages.find((s) => s.id === selectedStage) ?? stages.stages[0];

  return (
    <div className="stage-layout">
      <div className="card stage-nav">
        <h2>Pipeline stages</h2>
        {stages.stages.map((stage) => (
          <button
            key={stage.id}
            type="button"
            className={`stage-nav-btn ${stage.id === active.id ? "selected" : ""}`}
            onClick={() => onSelectStage(stage.id)}
          >
            <span className={statusClass(stage.status)}>
              {stage.status === "done" ? "✓" : stage.status === "active" ? "▶" : stage.status === "failed" ? "✗" : "○"}
            </span>
            <span className="stage-nav-label">
              <strong>{stage.label}</strong>
              <span className="sub">{stage.summary}</span>
            </span>
          </button>
        ))}
      </div>

      <div className="card stage-inspector">
        <h2>{active.label}</h2>
        <p className="sub">{active.summary}</p>

        {active.events.length > 0 && (
          <details className="stage-section" open>
            <summary>Stage events ({active.events.length})</summary>
            <SectionBody
              section={{ id: "events", label: "Events", kind: "events", content: active.events }}
            />
          </details>
        )}

        {active.sections.map((section) => (
          <details key={section.id} className="stage-section" open={section.id !== "provenance"}>
            <summary>{section.label}</summary>
            <SectionBody section={section} />
          </details>
        ))}
      </div>
    </div>
  );
}
