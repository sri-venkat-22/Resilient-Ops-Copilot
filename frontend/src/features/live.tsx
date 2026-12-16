import { useMemo, useState, useEffect, useRef } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ReactFlow,
  Background,
  Controls,
  Handle,
  Position,
  type NodeProps,
  type Node,
  MarkerType,
  useReactFlow,
  useStore,
} from "@xyflow/react";
import {
  Activity,
  Play,
  Check,
  Clock3,
  Pause,
  ScanSearch,
  BookOpen,
  BrainCircuit,
  Bot,
  ShieldCheck,
  UserRound,
  Wrench,
  Flag,
  ArrowUpRight,
  RefreshCw,
  Maximize2,
  Minimize2,
  CircleAlert,
} from "lucide-react";
import { api, cache, launch, operator, useData, useModels } from "@/api/client";
import {
  Badge,
  Button,
  Facts,
  Heading,
  NewRun,
  Raw,
  State,
  Tabs,
  duration,
  human,
  terminal,
  when,
} from "@/components/shared";
import { Runs, useCatalog } from "./catalog";
import { RunPicker, useEvents, type Detail, type EventRow } from "./run";
const names: Record<string, string> = {
  collect: "Collect evidence",
  book: "Read runbook",
  memory: "Retrieve memory",
  diagnose: "AI diagnosis",
  propose: "Validate prerequisites",
  approval: "Human approval",
  execute: "Execute recovery",
  verify: "Verify settlement",
  end: "Complete",
};
const icons: Record<string, typeof Activity> = {
  collect: ScanSearch,
  book: BookOpen,
  memory: BrainCircuit,
  diagnose: Bot,
  propose: ShieldCheck,
  approval: UserRound,
  recheck: ShieldCheck,
  execute: Wrench,
  verify: ShieldCheck,
  end: Flag,
};
type Step = {
  name: string;
  label: string;
  state: string;
  rows: EventRow[];
  active: boolean;
};
function StepNode({ data: d }: NodeProps<Node<Step>>) {
  const Icon = icons[d.name] || Bot;
  return (
    <div className={"step " + d.state + (d.active ? " focusNode" : "")}>
      <Handle type="target" position={Position.Top} />
      <Icon />
      <span>{d.label}</span>
      {d.state === "ok" ? (
        <Check />
      ) : d.state === "failed" ? (
        <CircleAlert />
      ) : d.state === "pending" ? (
        <Clock3 />
      ) : d.state === "running" ? (
        <Activity />
      ) : null}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
const nodeTypes = { step: StepNode };
const stepSize = { width: 260, height: 48 };
// A streamed update replaces the controlled nodes. Keep the dimensions and
// connection points even if the browser has not run its ResizeObserver yet.
const stepHandles = [
  {
    type: "target" as const,
    position: Position.Top,
    x: stepSize.width / 2,
    y: 0,
  },
  {
    type: "source" as const,
    position: Position.Bottom,
    x: stepSize.width / 2,
    y: stepSize.height,
  },
];
const writes = ["rerun_job", "resume_batch", "rerun_on_standby"];
const reads = [
  "read_runbook",
  "get_job_status",
  "check_file",
  "read_logs",
  "read_control",
  "get_settlement_summary",
];

// Replay derives the state only from events before the playhead. A rejection
// never enters execution, and a committed write is still awaiting verification.
export function replayStatus(events: EventRow[]) {
  const last = events.findLast(
    (e) =>
      terminal(e.kind) ||
      e.kind === "decision" ||
      e.kind === "awaiting_approval" ||
      writes.includes(e.kind),
  );
  if (!last) return events.length ? "investigating" : "queued";
  if (last.kind === "decision")
    return last.data.choice === "reject" ? "rejected" : "executing";
  return writes.includes(last.kind) ? "verifying" : last.kind;
}

export function stages(r: Detail, events: EventRow[], status: string) {
  const result: Step[] = [];
  const finished = terminal(status);
  const add = (
    name: string,
    rows: EventRow[],
    complete: boolean,
    current = false,
    error = false,
    label = names[name],
  ) => {
    if (
      finished &&
      !complete &&
      !current &&
      !error &&
      !rows.length &&
      name !== "end"
    )
      return;
    result.push({
      name,
      label,
      rows,
      active: false,
      state: error
        ? "failed"
        : complete
          ? "ok"
          : current
            ? finished
              ? "failed"
              : "running"
            : "waiting",
    });
  };
  const stage = (key: string) => events.filter((e) => e.data.stage === key);
  const complete = (key: string) =>
    stage(key).some((e) => e.kind === "stage_completed");
  const legacy = !r.config.console;
  const tools = events.filter(
    (e) => e.kind === "tool_completed" || (legacy && reads.includes(e.kind)),
  );
  const book = tools.filter((e) => (e.data.tool || e.kind) === "read_runbook");
  const evidence = tools.filter(
    (e) => (e.data.tool || e.kind) !== "read_runbook",
  );
  const failed = (rows: EventRow[]) => !!rows.at(-1)?.data.error;
  const collecting = stage("collect");
  add(
    "collect",
    events.filter((e) => e.data.stage === "collect" || evidence.includes(e)),
    complete("collect") || (legacy && !!tools.length),
    !!collecting.length,
    failed(collecting) || (failed(evidence) && status === "escalated"),
  );
  add(
    "book",
    book,
    book.at(-1)?.data.outcome === "ok" || (legacy && !!book.length),
    !!book.length,
    failed(book) && status === "escalated",
  );

  const diagnosis = events.find((e) => e.kind === "model_diagnosis");
  if (r.config.model || diagnosis) {
    if (r.config.memory || (legacy && diagnosis?.data.retrieved?.length))
      add(
        "memory",
        events.filter(
          (e) =>
            e.data.stage === "memory" ||
            e.kind === "memory_results" ||
            (legacy && e === diagnosis),
        ),
        complete("memory") || (legacy && !!diagnosis),
        !!stage("memory").length,
        failed(stage("memory")),
      );
    // Open circuits have a completion event without a model_started event.
    const attempts = new Set<string>(
      events
        .filter((e) =>
          ["model_started", "model_completed", "model_attempt"].includes(
            e.kind,
          ),
        )
        .map((e) => e.data.stage),
    );
    if (!attempts.size && !finished) attempts.add("primary");
    for (const key of attempts) {
      const rows = stage(key);
      const done = rows.findLast(
        (e) => e.kind === "model_completed" || e.kind === "model_attempt",
      );
      add(
        "diagnose",
        rows,
        !!done,
        rows.some((e) => e.kind === "model_started"),
        !!done && done.data.outcome !== "ok",
        key === "primary"
          ? "AI diagnosis"
          : key === "repair"
            ? "Schema repair"
            : "Fallback model",
      );
    }
  }
  const proposals = events.filter((e) => e.kind === "awaiting_approval");
  const decisions = events.filter((e) => e.kind === "decision");
  const checks = events.filter((e) => e.kind === "prerequisites_checked");
  const actions = events.filter((e) => writes.includes(e.kind));
  const validated =
    !!proposals.length || events.some((e) => e.kind === "read_runbook");
  if (!finished || validated)
    add(
      "propose",
      events.filter(
        (e) =>
          e.data.stage === "propose" ||
          ["diagnosis_error", "model_diagnosis", "awaiting_approval"].includes(
            e.kind,
          ),
      ),
      complete("propose") || (legacy && validated),
      !!stage("propose").length,
      events.some((e) => e.kind === "diagnosis_error") ||
        (status === "escalated" && !decisions.length),
    );
  if (!finished || decisions.length || proposals.length) {
    add(
      "approval",
      decisions,
      decisions.length > 0 && status !== "awaiting_approval",
      false,
      status === "rejected",
    );
    if (status === "awaiting_approval") result.at(-1)!.state = "pending";
    if (status !== "rejected") {
      const lastCheck = checks.at(-1);
      const rechecked =
        lastCheck && lastCheck.id > (proposals.at(-1)?.id ?? -1);
      const blocked = rechecked && !lastCheck.data.passed;
      add(
        "recheck",
        checks,
        !!rechecked && !blocked,
        status === "executing" && !rechecked,
        blocked || (finished && !actions.length && !rechecked),
        "Recheck prerequisites",
      );
      if (!blocked && (!finished || actions.length)) {
        add(
          "execute",
          events.filter(
            (e) => e.data.stage === "execute" || writes.includes(e.kind),
          ),
          !!actions.length,
          status === "executing" && !!rechecked,
        );
        const verified = events.filter(
          (e) => e.data.stage === "verify" || e.kind === "verify",
        );
        add(
          "verify",
          verified,
          complete("verify") || (finished && !!verified.length),
          status === "verifying",
          status === "escalated" && !!actions.length,
        );
      }
    }
  }
  add(
    "end",
    events.filter((e) => terminal(e.kind)),
    finished,
    false,
    ["rejected", "escalated"].includes(status),
    finished ? human(status) : "Complete",
  );
  return result;
}
function FitCanvas() {
  const size = useStore((s) => s.width + ":" + s.height);
  const { fitView } = useReactFlow();
  useEffect(() => {
    const frame = requestAnimationFrame(() => void fitView({ padding: 0.07 }));
    return () => cancelAnimationFrame(frame);
  }, [size, fitView]);
  return null;
}
function Flow({
  r,
  events,
  status,
}: {
  r: Detail;
  events: EventRow[];
  status: string;
}) {
  const [selected, select] = useState<string | null>(null);
  const steps = useMemo(() => stages(r, events, status), [events, r, status]);
  const stepId = (step: Step) =>
    step.name === "diagnose"
      ? "model-" + (step.rows[0]?.data.stage || "primary")
      : step.name;
  const selectedIndex = steps.findIndex((s) => stepId(s) === selected);
  const index =
    selectedIndex >= 0
      ? selectedIndex
      : Math.max(
          0,
          steps.findLastIndex((s) => s.state !== "waiting"),
        );
  const step = steps[index],
    latest =
      step.rows.findLast((e) => e.data.duration_ms != null) || step.rows.at(-1);
  const attempt = step.name === "diagnose" ? latest?.data.stage : undefined;
  const inspector =
    "/inspector/" + r.run_id + (attempt ? "?attempt=" + attempt : "");
  const nodes = steps.map((s, i) => ({
    id: stepId(s),
    ...stepSize,
    handles: stepHandles,
    position: { x: 0, y: (stepSize.height + 20) * i },
    type: "step",
    data: { ...s, active: index === i },
    ariaLabel: s.label + " " + s.state,
  }));
  const edges = nodes.slice(1).map(({ id, data }, i) => ({
    id: "e" + id,
    source: nodes[i].id,
    target: id,
    animated: data.state === "running",
    markerEnd: { type: MarkerType.ArrowClosed },
    style: {
      stroke: data.state === "waiting" ? "#94a2bb" : "#5279ec",
      strokeWidth: 1.6,
    },
  }));
  return (
    <section className="panel flow">
      <div className="graph">
        <ReactFlow
          key={steps.length}
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.07 }}
          maxZoom={1.4}
          minZoom={0.35}
          panOnDrag
          nodesDraggable={false}
          nodesConnectable={false}
          autoPanOnNodeFocus={false}
          zoomOnScroll={false}
          onNodeClick={(_, n) => select(n.id)}
          onKeyDown={(e) => {
            if (e.key !== "Enter" && e.key !== " ") return;
            const id = (e.target as HTMLElement).closest<HTMLElement>(
              ".react-flow__node",
            )?.dataset.id;
            if (id) select(id);
          }}
        >
          <FitCanvas />
          <Background gap={17} color="var(--line)" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
      <div className="stepInfo">
        <div className="between">
          <p>Step details</p>
          {selected !== null && (
            <button className="link" onClick={() => select(null)}>
              Follow latest
            </button>
          )}
        </div>
        <h2 className="mt-4 mb-2">{step.label}</h2>
        <Badge status={step.state} />
        <Facts
          data={{
            Mode:
              (step.name === "diagnose" ? latest?.data.model : null) ||
              r.config.model ||
              "Deterministic",
            ...(latest?.data.duration_ms != null
              ? { Duration: duration(latest.data.duration_ms) }
              : {}),
            ...(latest?.data.input_tokens
              ? { "Input tokens": latest.data.input_tokens }
              : {}),
            "Read attempt limit":
              (r.config.retry_reads ?? r.config.healing)
                ? (r.config.read_attempts ?? 3)
                : 1,
            "Model recovery": !r.config.model
              ? "—"
              : r.config.healing
                ? "Enabled"
                : "Disabled",
            Memory: r.config.memory ? "Enabled" : "Disabled",
          }}
        />
        <div className="row my-4">
          {!!r.config.model && (
            <>
              <Link to={inspector}>AI inspector</Link>
              {step.name === "diagnose" && r.config.capture && operator() && (
                <Link
                  to={inspector + (attempt ? "&" : "?") + "tab=Raw+response"}
                >
                  Raw response
                </Link>
              )}
            </>
          )}
          <Link to={"/memory/" + r.run_id}>Memory</Link>
          <Link to={"/traces/" + r.run_id}>Trace</Link>
        </div>
        {step.rows.map((e) => (
          <EventLine key={e.id} event={e} />
        ))}
        <details>
          <summary>Simulation configuration</summary>
          <Raw value={r.config} />
        </details>
      </div>
    </section>
  );
}
const eventTime = new Intl.DateTimeFormat("en-GB", {
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  fractionalSecondDigits: 3,
});
function EventLine({ event: e }: { event: EventRow }) {
  const d = e.data;
  return (
    <details className="eventLine">
      <summary>
        <code title={e.at}>{eventTime.format(new Date(e.at))}</code>{" "}
        {d.tool !== e.kind && (d.tool || d.stage || "")} {human(e.kind)}{" "}
        {d.attempt ? "#" + d.attempt : ""}{" "}
        <span
          className={
            d.error || (d.outcome && d.outcome !== "ok") ? "failed" : "resolved"
          }
        >
          {d.outcome}
        </span>{" "}
        {d.duration_ms != null && <small>{duration(d.duration_ms)}</small>}
      </summary>
      <Raw value={d} />
    </details>
  );
}
function Console({ events, mode }: { events: EventRow[]; mode: string }) {
  const [tab, set] = useState(mode === "tools" ? "Tool calls" : "Event log"),
    [full, expand] = useState(false),
    [follow, followLatest] = useState(true);
  const log = useRef<HTMLDivElement>(null);
  const hasAttempts = events.some((e) => e.kind === "tool_completed");
  const filtered = events.filter(
    (e) =>
      tab === "Event log" ||
      (tab === "Tool calls"
        ? e.kind.startsWith("tool_") ||
          writes.includes(e.kind) ||
          (reads.includes(e.kind) && !hasAttempts)
        : tab === "LLM calls"
          ? e.kind.startsWith("model_") ||
            [
              "inference_timings",
              "prompt_context",
              "schema_validated",
            ].includes(e.kind)
          : tab === "Checkpoints"
            ? /checkpoint|worker/.test(e.kind)
            : e.data.error ||
              (e.data.outcome && e.data.outcome !== "ok") ||
              e.kind === "escalated" ||
              e.kind === "diagnosis_error" ||
              e.kind === "prerequisites_changed" ||
              e.kind === "worker_interrupted"),
  );
  useEffect(() => {
    if (log.current && follow) log.current.scrollTop = log.current.scrollHeight;
  }, [follow, tab, full, filtered.at(-1)?.id]);
  return (
    <section className="panel">
      <div className="between">
        <h2>Execution console</h2>
        <label className="ml-auto">
          <input
            type="checkbox"
            checked={follow}
            onChange={(e) => followLatest(e.target.checked)}
          />
          Follow latest
        </label>
        <button
          className="icon"
          aria-label="Toggle console height"
          onClick={() => expand(!full)}
        >
          {full ? <Minimize2 /> : <Maximize2 />}
        </button>
      </div>
      <Tabs
        items={[
          "Event log",
          "Tool calls",
          "LLM calls",
          "Errors",
          "Checkpoints",
        ]}
        value={tab}
        set={set}
      />
      <div
        className="scroll"
        ref={log}
        style={{ maxHeight: full ? "80vh" : 300 }}
        onScroll={(e) => {
          const el = e.currentTarget;
          if (el.scrollTop + el.clientHeight < el.scrollHeight - 8)
            followLatest(false);
        }}
      >
        {!filtered.length ? (
          <State empty="No matching events yet." />
        ) : (
          filtered.map((e) => <EventLine key={e.id} event={e} />)
        )}
      </div>
    </section>
  );
}
function Review({ r, events }: { r: Detail; events: EventRow[] }) {
  const [busy, set] = useState(false),
    [error, notify] = useState(""),
    p = r.proposal;
  const final = useData<{ summary: string; evidence: unknown[] }>(
    "/runs/" + r.run_id + "/report",
    false,
    terminal(r.status),
  );
  const c = useCatalog().data?.find((x) => x.scenario_id === r.scenario_id);
  const batch = r.snapshot.settlement;
  async function decide(decision: string) {
    if (!p || busy) return;
    set(true);
    try {
      await api("/runs/" + r.run_id + "/decisions", {
        proposal_id: p.id,
        hash: p.hash,
        decision,
      });
      await cache.invalidateQueries();
    } catch (err) {
      notify((err as Error).message);
      set(false);
    }
  }
  const pending = r.status === "awaiting_approval";
  return (
    <section className="panel">
      <div className="between">
        <h2>
          {pending
            ? "Review recovery"
            : r.status === "resolved"
              ? "Settlement verified"
              : human(r.status)}
        </h2>
        <Badge status={r.status} />
      </div>
      <p className="mt-2">{r.summary}</p>
      <div className="two mt-4">
        <div>
          {batch && (
            <>
              <h2>
                {batch.settled.toLocaleString("en-US")} /{" "}
                {batch.total.toLocaleString("en-US")} trades settled
              </h2>
              <progress
                className="w-full"
                value={batch.settled}
                max={batch.total}
              />
            </>
          )}
          <Facts
            data={{
              "Initial settlement":
                r.initial_settlement ?? c?.settlement.settled,
              "Job status": r.snapshot.job?.status,
              "Execution receipts": r.receipts.length,
              "Recovery action": p?.tool || "None",
            }}
          />
          {r.receipts.map((receipt) => (
            <details key={receipt.proposal_id}>
              <summary>
                Execution receipt • {when(receipt.committed_at)}
              </summary>
              <Raw
                value={{
                  ...receipt,
                  action_json: JSON.parse(receipt.action_json),
                  result_json: JSON.parse(receipt.result_json),
                }}
              />
            </details>
          ))}
          {r.decisions.map((d) => (
            <details key={d.proposal_id}>
              <summary>
                {d.decision === "approve" ? "Approved" : "Rejected"} by{" "}
                {d.operator} • {when(d.decided_at)}
              </summary>
              <Raw value={d} />
            </details>
          ))}
        </div>
        <div>
          {p && (
            <>
              <h3>
                {p.runbook_id} • {p.tool} • Revision {p.revision}
              </h3>
              <Raw value={p.args} />
              <details open={pending}>
                <summary>Checked prerequisites</summary>
                {p.preconditions.map((x) => (
                  <p key={x}>{x}</p>
                ))}
              </details>
              <details>
                <summary>Evidence and proposal hash</summary>
                <Raw value={p} />
                {events
                  .filter((e) => e.kind === "tool_completed")
                  .map((e) => (
                    <EventLine event={e} key={e.id} />
                  ))}
              </details>
            </>
          )}
          {error && <p role="alert">{error}</p>}
          {pending &&
            (operator() ? (
              <div className="row">
                <Button disabled={busy} onClick={() => decide("approve")}>
                  <Check />
                  Approve recovery
                </Button>
                <Button
                  disabled={busy}
                  variant="outline"
                  onClick={() => decide("reject")}
                >
                  Reject
                </Button>
              </div>
            ) : (
              <p>An operator must decide this proposal.</p>
            ))}
          {terminal(r.status) && (
            <>
              <details>
                <summary>View report</summary>
                {final.data ? (
                  <Raw value={final.data} />
                ) : (
                  <State error={final.error} />
                )}
              </details>
              <div className="row">
                <Link to={"/traces/" + r.run_id}>View trace</Link>
                {operator() && (
                  <Button
                    variant="outline"
                    onClick={() => launch(r.scenario_id)}
                  >
                    <RefreshCw />
                    Run again
                  </Button>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
function Trace({ r, events }: { r: Detail; events: EventRow[] }) {
  const url = useModels().data?.phoenix?.replace("{trace_id}", r.trace_id);
  const calls = events.filter((e) => e.data.duration_ms != null);
  const timings = events.filter((e) => e.kind === "inference_timings");
  const end = Math.max(
    ...calls.map((e) => Date.parse(e.at)),
    Date.parse(r.created_at) + 1,
  );
  const start = Math.min(
    ...calls.map((e) => Date.parse(e.at) - e.data.duration_ms),
    end - 1,
  );
  return (
    <section className="panel">
      <div className="between">
        <h2>Execution waterfall</h2>
        {url && /^https?:\/\//.test(url) && (
          <a href={url} target="_blank" rel="noreferrer" className="row">
            Phoenix
            <ArrowUpRight />
          </a>
        )}
      </div>
      <p>
        Trace <code>{r.trace_id}</code>
      </p>
      {r.config.model && (
        <div className="row mt-3">
          {calls
            .filter((e) => e.kind === "model_completed")
            .map((e) => (
              <span key={e.id} className="tile">
                {e.data.stage} • {e.data.model} • {duration(e.data.duration_ms)}
              </span>
            ))}
        </div>
      )}
      {timings.map((e) => (
        <div className="row my-3" key={e.id}>
          <b>{human(e.data.stage)} inference</b>
          {Object.entries(e.data.timing_ms as Record<string, number>).map(
            ([key, value]) => (
              <small key={key}>
                {human(key)} {duration(value)}
              </small>
            ),
          )}
        </div>
      ))}
      {calls.map((e) => (
        <details key={e.id}>
          <summary className="waterfall">
            <span>
              {e.data.tool || e.data.stage}{" "}
              {e.data.attempt ? "#" + e.data.attempt : ""}
            </span>
            <span>
              <i
                style={{
                  marginLeft:
                    Math.max(
                      0,
                      (100 * (Date.parse(e.at) - e.data.duration_ms - start)) /
                        (end - start),
                    ) + "%",
                  width: (100 * e.data.duration_ms) / (end - start) + "%",
                }}
              />
            </span>
            <code>{duration(e.data.duration_ms)}</code>
          </summary>
          {e.data.span_id && (
            <p>
              Span <code>{e.data.span_id}</code>
            </p>
          )}
          <Raw value={e.data} />
        </details>
      ))}
    </section>
  );
}
function Workspace({ rid, mode }: { rid: string; mode: string }) {
  const q = useData<Detail>("/runs/" + rid, 5000),
    r = q.data;
  const { events, status } = useEvents(rid, q.refetch);
  const [position, seek] = useState<number | null>(null),
    [playing, play] = useState(false),
    [now, tick] = useState(Date.now());
  const visible = useMemo(
    () => (position === null ? events : events.slice(0, position)),
    [position, events],
  );
  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(() => seek((p) => (p || 0) + 1), 400);
    return () => clearInterval(timer);
  }, [playing]);
  useEffect(() => {
    if (position != null && position >= events.length) {
      play(false);
      seek(null);
    }
  }, [position, events]);
  useEffect(() => {
    if (!r || terminal(r.status)) return;
    const timer = setInterval(() => tick(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [r?.status]);
  if (!r) return <State error={q.error} retry={q.refetch} />;
  const replay = position !== null;
  const state = replay ? replayStatus(visible) : r.status;
  return (
    <div className="stack">
      <div className="between">
        <div className="row">
          <h2>{r.scenario_id}</h2>
          <Badge status={state} />
          <code>
            {duration(
              Math.max(
                0,
                (replay
                  ? Date.parse(visible.at(-1)?.at || r.created_at)
                  : terminal(r.status)
                    ? Date.parse(r.updated_at)
                    : now) - Date.parse(r.created_at),
              ),
            )}
          </code>
          <small>{replay ? "Replay" : status}</small>
        </div>
        {terminal(r.status) && events.length > 0 && (
          <div className="row">
            <Button
              variant="outline"
              onClick={() => {
                if (!replay) seek(0);
                play(!playing);
              }}
            >
              {playing ? <Pause /> : <Play />}
              {playing ? "Pause" : "Replay"}
            </Button>
            <input
              aria-label="Replay position"
              type="range"
              max={events.length}
              value={position ?? events.length}
              onChange={(e) => {
                play(false);
                seek(+e.target.value);
              }}
            />
          </div>
        )}
      </div>
      {mode === "live" ? (
        <>
          {!replay && (r.proposal || terminal(r.status)) && (
            <Review key={r.proposal?.id} r={r} events={visible} />
          )}
          <Flow r={r} events={visible} status={state} />
        </>
      ) : (
        <Trace r={r} events={visible} />
      )}
      <Console mode={mode} events={visible} />
    </div>
  );
}
export default function Live({ mode }: { mode: string }) {
  const { rid } = useParams();
  return (
    <>
      <Heading
        title={
          mode === "live"
            ? "Live simulation"
            : mode === "traces"
              ? "Execution traces"
              : "Tool calls"
        }
        sub={rid ? undefined : "Choose a simulation to inspect its execution."}
      >
        <RunPicker mode={mode} rid={rid} />
      </Heading>
      {rid ? (
        <Workspace rid={rid} mode={mode} />
      ) : (
        <section className="panel">
          <div className="between mb-5">
            <h2>Simulations</h2>
            <NewRun />
          </div>
          <Runs view={mode} />
        </section>
      )}
    </>
  );
}
