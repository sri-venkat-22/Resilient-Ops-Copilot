import { useEffect, useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { useData } from "@/api/client";
import { State, when } from "@/components/shared";
import type { Run } from "./catalog";
export interface Detail extends Run {
  trace_id: string;
  summary: string;
  initial_settlement?: number | null;
  snapshot: {
    settlement?: { total: number; settled: number };
    job?: { status: string };
  };
  proposal?: {
    id: string;
    hash: string;
    args: object;
    tool: string;
    preconditions: string[];
    revision: number;
    evidence_ids: string[];
    runbook_id: string;
  };
  decisions: {
    proposal_id: string;
    operator: string;
    decision: string;
    decided_at: string;
  }[];
  receipts: {
    committed_at: string;
    proposal_id: string;
    action_json: string;
    result_json: string;
  }[];
}
export interface EventRow {
  id: number;
  at: string;
  kind: string;
  data: Record<string, any>;
  trace_id: string;
}
export function RunPicker({ mode, rid }: { mode: string; rid?: string }) {
  const q = useData<Run[]>("/runs?limit=200", 5000),
    navigate = useNavigate();
  if (!q.data) return <State error={q.error} />;
  return (
    <select
      className="max-w-full"
      aria-label="Select simulation"
      value={rid || ""}
      onChange={(e) => navigate("/" + mode + "/" + e.target.value)}
    >
      <option disabled value="">
        Select simulation
      </option>
      {rid && !q.data.some((r) => r.run_id === rid) && (
        <option value={rid}>{rid}</option>
      )}
      {q.data.map((r) => (
        <option key={r.run_id} value={r.run_id}>
          {r.scenario_id} • {r.run_id.slice(0, 8)} • {when(r.created_at)}
        </option>
      ))}
    </select>
  );
}
export function useEvents(rid: string, onUpdate: () => void) {
  const [events, set] = useState<EventRow[]>([]),
    [status, change] = useState("Connecting");
  const refresh = useRef(onUpdate);
  useEffect(() => {
    refresh.current = onUpdate;
  }, [onUpdate]);
  useEffect(() => {
    let timer: number,
      retry: number,
      cursor = 0,
      delay = 500,
      closed = false;
    let source: EventSource;
    function connect() {
      if (closed) return;
      source = new EventSource(
        "/api/v1/runs/" + rid + "/stream" + (cursor ? "?after=" + cursor : ""),
      );
      source.onopen = () => {
        change("Connected");
        delay = 500;
      };
      source.onmessage = (e) => {
        const row = JSON.parse(e.data) as EventRow;
        if (row.id <= cursor) return;
        cursor = row.id;
        set((old) => [...old, row]);
        window.clearTimeout(timer);
        timer = window.setTimeout(() => refresh.current(), 150);
      };
      source.addEventListener("end", () => {
        closed = true;
        source.close();
        change("Recorded");
        window.clearTimeout(timer);
        refresh.current();
      });
      source.onerror = () => {
        source.close();
        if (closed) return;
        change("Reconnecting");
        retry = window.setTimeout(connect, delay);
        delay = Math.min(delay * 2, 10000);
      };
    }
    connect();
    return () => {
      closed = true;
      source.close();
      clearTimeout(timer);
      clearTimeout(retry);
    };
  }, [rid]);
  return { events, status };
}
