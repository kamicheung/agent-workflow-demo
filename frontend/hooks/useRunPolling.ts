"use client";

import { useEffect, useRef, useState } from "react";
import {
  fetchProvenance,
  fetchRun,
  fetchStages,
  fetchTrace,
  RunDetail,
  StagesResponse,
  TraceEvent,
} from "@/lib/api";

export function useRunPolling(runId: string | null, intervalMs = 500) {
  const [detail, setDetail] = useState<RunDetail | null>(null);
  const [events, setEvents] = useState<TraceEvent[]>([]);
  const [stages, setStages] = useState<StagesResponse | null>(null);
  const [provenance, setProvenance] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<number | null>(null);

  useEffect(() => {
    if (!runId) return;

    const poll = async () => {
      try {
        const d = await fetchRun(runId);
        setError(null);
        setDetail(d);
        const [trace, stageData] = await Promise.all([fetchTrace(runId), fetchStages(runId)]);
        setEvents(trace);
        setStages(stageData);
        if (d.status === "completed" || d.status === "failed") {
          const prov = await fetchProvenance(runId);
          setProvenance(prov);
          if (timer.current) {
            window.clearInterval(timer.current);
            timer.current = null;
          }
        }
      } catch (e) {
        const msg = e instanceof Error ? e.message : String(e);
        setError(msg);
        if (timer.current) {
          window.clearInterval(timer.current);
          timer.current = null;
        }
      }
    };

    poll();
    timer.current = window.setInterval(poll, intervalMs);
    return () => {
      if (timer.current) window.clearInterval(timer.current);
    };
  }, [runId, intervalMs]);

  return { detail, events, stages, provenance, error };
}

export function checklistIcon(status: string) {
  switch (status) {
    case "done":
      return "✅";
    case "active":
      return "▶️";
    case "failed":
      return "❌";
    default:
      return "⬜";
  }
}

const STAGES = ["preflight", "planner", "generator", "evaluator", "report"];

export function workflowStatus(stage: string, current: string | undefined, runStatus: string) {
  if (!current) return "pending";
  const ci = STAGES.indexOf(current);
  const si = STAGES.indexOf(stage);
  if (runStatus === "completed" && si <= ci) return "done";
  if (si < ci) return "done";
  if (si === ci && runStatus === "running") return "active";
  return "pending";
}
