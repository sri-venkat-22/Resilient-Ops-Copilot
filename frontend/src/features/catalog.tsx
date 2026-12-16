import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Legend,
} from "recharts";
import {
  Activity,
  CheckCircle2,
  Clock3,
  TriangleAlert,
  LayoutGrid,
  List,
  Play,
  ArrowUpRight,
  BookOpen,
  FileWarning,
} from "lucide-react";
import { useData, operator, launch } from "@/api/client";
import {
  Badge,
  Button,
  Facts,
  Heading,
  Modal,
  NewRun,
  Raw,
  State,
  Tabs,
  duration,
  when,
  human,
} from "@/components/shared";
export interface Scenario {
  scenario_id: string;
  title: string;
  job_id: string;
  job: { status: string };
  settlement: { settled: number; total: number };
  logs: { at: string; message: string }[];
  file_name: string;
  runbook_id: string;
}
type Book = { runbook_id: string; title: string; steps: string[] };
export interface Config {
  console?: boolean;
  model: string | null;
  memory: boolean;
  capture: boolean;
  fallback: string | null;
  fault_rate: number;
  healing: boolean;
  retry_reads?: boolean | null;
  seed: number;
  read_attempts: number;
  prompt_version: string;
  fault: string;
}
export interface Run {
  run_id: string;
  scenario_id: string;
  status: string;
  created_at: string;
  updated_at: string;
  config: Config;
}
type Stats = {
  scenarios: number;
  total: number;
  counts: Record<string, number>;
  resolution: number | null;
  ai: number | null;
  recovery: number | null;
  days: { day: string; runs: number; resolved: number; escalated: number }[];
};
export const useCatalog = () => useData<Scenario[]>("/scenarios");
export const percent = (v: number | null) =>
  v == null ? "—" : (100 * v).toFixed(1) + "%";
export function Dashboard() {
  const q = useData<Stats>("/dashboard/stats", 5000),
    d = q.data;
  const [period, setPeriod] = useState(7);
  if (!d) return <State error={q.error} retry={q.refetch} />;
  const series = Array.from({ length: period }, (_, i) => {
    const day = new Date(Date.now() - (period - i - 1) * 86400000)
      .toISOString()
      .slice(0, 10);
    return {
      ...(d.days.find((x) => x.day === day) || {
        runs: 0,
        resolved: 0,
        escalated: 0,
      }),
      day: day.slice(5),
    };
  });
  return (
    <>
      <Heading
        title="Dashboard"
        sub="Monitor settlement simulations and recovery outcomes."
      >
        <NewRun />
      </Heading>
      <div className="stack">
        <div className="stats">
          {(
            [
              ["Total simulations", d.total, Activity, "history", ""],
              [
                "Resolved",
                d.counts.resolved,
                CheckCircle2,
                "history?status=resolved",
                "resolved",
              ],
              [
                "Pending approvals",
                d.counts.awaiting_approval,
                Clock3,
                "approvals",
                "pending",
              ],
              [
                "Escalated",
                d.counts.escalated,
                TriangleAlert,
                "history?status=escalated",
                "failed",
              ],
            ] as const
          ).map(([label, value, Icon, path, color]) => (
            <section className="panel" key={label}>
              <div className="between">
                <p>{label}</p>
                <span
                  className={"tile " + color}
                  style={{
                    background:
                      "color-mix(in srgb,currentColor 9%,transparent)",
                  }}
                >
                  <Icon />
                </span>
              </div>
              <div className="between">
                <strong>{value || 0}</strong>
                <Link aria-label={"View " + label} to={"/" + path}>
                  <ArrowUpRight />
                </Link>
              </div>
            </section>
          ))}
        </div>
        <div className="two performance">
          <section className="panel">
            <div className="between mb-5">
              <h2>Simulation activity</h2>
              <select
                aria-label="Time period"
                value={period}
                onChange={(e) => setPeriod(+e.target.value)}
              >
                {[7, 14, 30].map((n) => (
                  <option key={n} value={n}>
                    Last {n} days
                  </option>
                ))}
              </select>
            </div>
            {series.some((s) => s.runs) ? (
              <ResponsiveContainer width="100%" height={190}>
                <AreaChart data={series}>
                  <CartesianGrid
                    vertical={false}
                    stroke="var(--line)"
                    strokeDasharray="3 4"
                  />
                  <XAxis
                    dataKey="day"
                    tick={{ fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis
                    width={25}
                    allowDecimals={false}
                    tick={{ fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Legend
                    iconType="circle"
                    iconSize={8}
                    wrapperStyle={{ fontSize: 12 }}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "var(--card)",
                      borderColor: "var(--line)",
                    }}
                  />
                  {["runs", "resolved", "escalated"].map((key, i) => (
                    <Area
                      key={key}
                      dataKey={key}
                      name={human(key)}
                      stroke={["#4468ee", "#0bb08c", "#e46761"][i]}
                      fill={["#4468ee", "#0bb08c", "#e46761"][i]}
                      fillOpacity={0.08}
                      strokeWidth={2}
                      type="monotone"
                      isAnimationActive={false}
                    />
                  ))}
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="intro">
                <span className="tile">
                  <FileWarning />
                </span>
                <h2>Missing exchange file</h2>
                <p>
                  SC-01 starts with 1,240 pending trades. Trace the missing
                  input and review the proposed recovery.
                </p>
                <Link to="/scenarios?inspect=SC-01">Inspect SC-01</Link>
              </div>
            )}
          </section>
          <section className="panel">
            <h2>Agent performance</h2>
            <Facts
              data={{
                "AI success rate": percent(d.ai),
                "Recovery success rate": percent(d.recovery),
                "Average resolution":
                  d.resolution == null ? "—" : duration(d.resolution),
                "Available scenarios": (
                  <Link to="/scenarios">{d.scenarios} scenarios</Link>
                ),
              }}
            />
            <small className="block mt-3">
              All runs • Rates appear after an attempt.
            </small>
          </section>
        </div>
        <section className="panel">
          <div className="between mb-4">
            <h2>Recent simulations</h2>
            <Link to="/history">View all runs</Link>
          </div>
          <Runs limit={6} />
        </section>
      </div>
    </>
  );
}
export function Runs({
  scenario = "",
  limit = 20,
  status = "",
  queue = false,
  view = "live",
}: {
  scenario?: string;
  limit?: number;
  status?: string;
  queue?: boolean;
  view?: string;
}) {
  const [offset, set] = useState(0);
  const q = useData<Run[]>(
    "/runs?limit=" +
      (limit + 1) +
      "&offset=" +
      offset +
      (scenario ? "&scenario_id=" + scenario : "") +
      (status ? "&status=" + status : "") +
      (queue ? "&active=true" : ""),
    4000,
  );
  const catalog = useCatalog();
  if (!q.data) return <State error={q.error} retry={q.refetch} />;
  return (
    <>
      {!q.data.length ? (
        <State
          empty={
            status === "awaiting_approval"
              ? "No proposals need review."
              : "No simulations to show."
          }
        />
      ) : (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Scenario</th>
                <th>Run ID</th>
                <th>Mode</th>
                <th>Status</th>
                <th>Started</th>
              </tr>
            </thead>
            <tbody>
              {q.data.slice(0, limit).map((r) => (
                <tr key={r.run_id}>
                  <td>
                    <Link to={"/" + view + "/" + r.run_id}>
                      {r.scenario_id} ·{" "}
                      {
                        catalog.data?.find(
                          (c) => c.scenario_id === r.scenario_id,
                        )?.title
                      }
                    </Link>
                  </td>
                  <td>
                    <code>{r.run_id.slice(0, 8)}</code>
                  </td>
                  <td>{r.config.model || "Deterministic"}</td>
                  <td>
                    <Badge status={r.status} />
                  </td>
                  <td>{when(r.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {limit >= 20 && (offset > 0 || q.data.length > limit) && (
        <div className="between mt-3">
          <Button
            variant="outline"
            disabled={!offset}
            onClick={() => set(offset - limit)}
          >
            Previous
          </Button>
          <Button
            variant="outline"
            disabled={q.data.length <= limit}
            onClick={() => set(offset + limit)}
          >
            Next
          </Button>
        </div>
      )}
    </>
  );
}
export function HistoryPage({ mode }: { mode: string }) {
  const [status, set] = useState(
    mode === "approvals"
      ? "awaiting_approval"
      : new URLSearchParams(location.hash.split("?")[1]).get("status") || "",
  );
  return (
    <>
      <Heading
        title={
          mode === "approvals"
            ? "Pending approvals"
            : mode === "queue"
              ? "Incident queue"
              : "Run history"
        }
        sub={
          mode === "queue"
            ? "Active incidents and unresolved escalations."
            : undefined
        }
      >
        <NewRun />
      </Heading>
      <section className="panel">
        {mode === "history" && (
          <select
            className="mb-4"
            aria-label="Run status"
            value={status}
            onChange={(e) => set(e.target.value)}
          >
            <option value="">All statuses</option>
            {[
              "queued",
              "investigating",
              "awaiting_approval",
              "executing",
              "verifying",
              "resolved",
              "rejected",
              "escalated",
            ].map((s) => (
              <option key={s} value={s}>
                {human(s)}
              </option>
            ))}
          </select>
        )}
        <Runs key={status} status={status} queue={mode === "queue"} />
      </section>
    </>
  );
}
function Steps({ book }: { book: Book }) {
  return (
    <div>
      <h3>
        {book.runbook_id} · {book.title}
      </h3>
      <ol className="list-decimal pl-5 mt-3 space-y-3">
        {book.steps.map((s) => (
          <li key={s}>{s}</li>
        ))}
      </ol>
    </div>
  );
}
export function Books() {
  const q = useData<Book[]>("/runbooks");
  return (
    <>
      <Heading
        title="Runbooks"
        sub="Investigate settlement failures using the agent’s operating procedures."
      />
      <div className="two">
        {q.data?.map((b) => (
          <section className="panel" key={b.runbook_id}>
            <BookOpen className="mb-4" />
            <Steps book={b} />
            <Link className="block mt-5" to={"/scenarios?book=" + b.runbook_id}>
              View scenarios
            </Link>
          </section>
        )) || <State error={q.error} />}
      </div>
    </>
  );
}
export function Catalog() {
  const q = useCatalog(),
    books = useData<Book[]>("/runbooks");
  const params = new URLSearchParams(location.hash.split("?")[1]);
  const [query, search] = useState(""),
    [table, change] = useState(false),
    [filter, set] = useState(params.get("book") || ""),
    [id, inspect] = useState(params.get("inspect") || ""),
    [tab, select] = useState("Overview");
  if (!q.data || !books.data) return <State error={q.error || books.error} />;
  const items = q.data.filter(
    (c) =>
      (!filter || c.runbook_id === filter) &&
      [c.scenario_id, c.title, c.job_id, c.file_name, c.runbook_id]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const current = q.data.find((c) => c.scenario_id === id);
  const open = (s: string) => {
    inspect(s);
    select("Overview");
  };
  const simulate = (c: Scenario) =>
    operator() && (
      <Button
        variant="outline"
        onClick={() => {
          inspect("");
          launch(c.scenario_id);
        }}
      >
        <Play />
        Simulate
      </Button>
    );
  return (
    <>
      <Heading
        title="Scenario catalog"
        sub={
          q.data.length +
          " settlement incidents across " +
          books.data.length +
          " runbooks"
        }
      />
      <div className="between mb-5">
        <div className="row max-w-full min-w-0">
          <input
            type="search"
            placeholder="Search scenarios or jobs"
            aria-label="Search scenarios"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
          <select
            aria-label="Runbook"
            className="bookFilter"
            value={filter}
            onChange={(e) => set(e.target.value)}
          >
            <option value="">All runbooks</option>
            {books.data.map((b) => (
              <option key={b.runbook_id} value={b.runbook_id}>
                {b.runbook_id} • {b.title}
              </option>
            ))}
          </select>
        </div>
        <div className="segment">
          <button
            aria-label="Card view"
            className={"icon " + (!table ? "selected" : "")}
            onClick={() => change(false)}
          >
            <LayoutGrid />
          </button>
          <button
            aria-label="Table view"
            className={"icon " + (table ? "selected" : "")}
            onClick={() => change(true)}
          >
            <List />
          </button>
        </div>
      </div>
      {!items.length && (
        <State empty="No matches. Try a different job or runbook." />
      )}
      {table ? (
        <div className="panel scroll">
          <table>
            <thead>
              <tr>
                {["Scenario", "Job", "Runbook", "Status", "Settled", ""].map(
                  (x) => (
                    <th key={x}>{x}</th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.scenario_id}>
                  <td>
                    <button
                      className="link"
                      onClick={() => open(c.scenario_id)}
                    >
                      {c.scenario_id} · {c.title}
                    </button>
                  </td>
                  <td>{c.job_id}</td>
                  <td>{c.runbook_id}</td>
                  <td>
                    <Badge status={c.job.status} />
                  </td>
                  <td>
                    {c.settlement.settled} / {c.settlement.total}
                  </td>
                  <td>{simulate(c)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        [...new Set(items.map((c) => c.runbook_id))].map((b) => (
          <section key={b} className="mb-7">
            <h3 className="mb-3 row">
              <BookOpen />
              {b} · {books.data?.find((x) => x.runbook_id === b)?.title}
            </h3>
            <div className="cards">
              {items
                .filter((c) => c.runbook_id === b)
                .map((c) => (
                  <div className="panel" key={c.scenario_id}>
                    <button
                      className="text-left w-full"
                      onClick={() => open(c.scenario_id)}
                    >
                      <div className="between">
                        <code>{c.scenario_id}</code>
                        <Badge status={c.job.status} />
                      </div>
                      <h2 className="mt-4">{c.title}</h2>
                      <p>{c.job_id}</p>
                    </button>
                    <div className="between mt-5">
                      <button
                        className="link"
                        onClick={() => open(c.scenario_id)}
                      >
                        Inspect
                      </button>
                      {simulate(c)}
                    </div>
                  </div>
                ))}
            </div>
          </section>
        ))
      )}
      {current && (
        <Modal
          drawer
          title={current.scenario_id + " / " + current.title}
          close={() => inspect("")}
        >
          <div className="stack">
            <div className="between">
              <Badge status={current.job.status} />
              {simulate(current)}
            </div>
            <Facts
              data={{
                Job: current.job_id,
                Runbook: current.runbook_id,
                "Trades settled":
                  current.settlement.settled +
                  " / " +
                  current.settlement.total.toLocaleString("en-US"),
                "Input file": current.file_name,
              }}
            />
            <Tabs
              items={[
                "Overview",
                "Initial state",
                "Logs",
                "Runbook",
                "History",
              ]}
              value={tab}
              set={select}
            />
            {tab === "Overview" ? (
              <p>{current.logs.at(-1)?.message}</p>
            ) : tab === "Initial state" ? (
              <Raw value={current} />
            ) : tab === "Logs" ? (
              current.logs.map((l) => (
                <div key={l.message}>
                  <code>{l.at}</code>
                  <p>{l.message}</p>
                </div>
              ))
            ) : tab === "History" ? (
              <Runs scenario={id} />
            ) : (
              <Steps
                book={books.data.find(
                  (b) => b.runbook_id === current.runbook_id,
                )!}
              />
            )}
          </div>
        </Modal>
      )}
    </>
  );
}
