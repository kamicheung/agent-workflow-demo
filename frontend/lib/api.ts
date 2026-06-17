export type StageItem = { name: string; status: string };
export type ArtifactItem = {
  key: string;
  relative_path: string;
  present: boolean;
  size_bytes: number | null;
};
export type TraceEvent = {
  type: string;
  node: string;
  timestamp: string;
  payload: Record<string, unknown>;
};

export type StageSection = {
  id: string;
  label: string;
  kind: "text" | "json" | "checks" | "files" | "events";
  content: unknown;
};

export type StageDetail = {
  id: string;
  label: string;
  status: string;
  summary: string;
  events: TraceEvent[];
  sections: StageSection[];
};

export type StagesResponse = {
  run_id: string;
  status: string;
  current_node: string;
  verdict: string | null;
  stage_order: string[];
  stages: StageDetail[];
};

export type RunDetail = {
  run_id: string;
  status: string;
  current_node: string;
  verdict: string | null;
  report_summary: string | null;
  error: string | null;
  stage_checklist: StageItem[];
  artifacts: ArtifactItem[];
};

const API = "/api";

export async function createRun(request: string): Promise<{ run_id: string }> {
  const res = await fetch(`${API}/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function readError(res: Response): Promise<string> {
  const text = await res.text();
  try {
    const body = JSON.parse(text) as { detail?: string };
    if (body.detail) return body.detail;
  } catch {
    /* plain text */
  }
  return text || `HTTP ${res.status}`;
}

export async function fetchRun(runId: string): Promise<RunDetail> {
  const res = await fetch(`${API}/runs/${runId}`);
  if (res.status === 404) {
    throw new Error(
      "Run not found — the API likely restarted mid-run. Refresh the page and click Run harness again.",
    );
  }
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export async function fetchTrace(runId: string): Promise<TraceEvent[]> {
  const res = await fetch(`${API}/runs/${runId}/trace`);
  if (!res.ok) throw new Error(await res.text());
  const body = await res.json();
  return body.events ?? [];
}

export async function fetchStages(runId: string): Promise<StagesResponse> {
  const res = await fetch(`${API}/runs/${runId}/stages`);
  if (res.status === 404) {
    throw new Error("Run stages not found.");
  }
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export async function fetchProvenance(runId: string): Promise<Record<string, unknown>> {
  const res = await fetch(`${API}/runs/${runId}/provenance`);
  if (!res.ok) return {};
  return res.json();
}
