import { useState } from "react";
import {
  Link,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, Play } from "lucide-react";
import { api, cache, operator, useData, useModels } from "@/api/client";
import {
  Badge,
  Button,
  Heading,
  Raw,
  State,
  download,
  duration,
  when,
} from "@/components/shared";
import { percent, useCatalog } from "./catalog";

const modes: Record<string, string> = {
  baseline: "Single configuration",
  source: "Deterministic vs live AI",
  models: "Qwen 3B vs 1.5B",
  memory: "Memory on vs off",
  prompt: "Prompt v1 vs v2",
  healing: "Self-healing on vs off",
  rate: "Clean vs injected faults",
  matrix: "Five-batch matrix",
};
interface Case {
  variant: string;
  model?: string | null;
  prompt?: string;
  healing?: boolean;
  read_limit?: number;
  memory?: boolean;
  rate?: number;
  tools?: { outcome: string }[];
  scenario_id: string;
  status: string;
  passed: boolean;
  correct_outcome: boolean;
  correct_diagnosis: boolean;
  correct_resolution: boolean;
  correct_escalation: boolean;
  correct_recommendation: boolean;
  latency_ms: number;
  tokens: number;
  input_tokens?: number;
  input_budget?: number;
  model_attempts: number;
  valid: number;
  retries: number;
  retry_successes: number;
  fallback: boolean;
  blocked: boolean;
  retrieved: number;
  included: number;
  receipts: number;
  duplicates: number;
  integrity: boolean;
  run_id: string;
  summary: string;
}
interface Job {
  id: string;
  status: string;
  config: {
    mode: string;
    scenario_id?: string;
    model?: string;
    matrix_reads?: string;
  };
  created_at: string;
  done: number;
  total: number;
  results: Case[];
  error?: string;
}
function matrixLabel(job: Job) {
  return job.config.matrix_reads === "bounded"
    ? "Read retries in all batches"
    : "Original control · single reads in B and D";
}
export function summarize(cases: Case[]) {
  return [...new Set(cases.map((r) => r.variant))].map((variant) => {
    const group = cases.filter((r) => r.variant === variant),
      times = group.map((r) => r.latency_ms).sort((a, b) => a - b);
    const total = (key: keyof Case) =>
      group.reduce((n, c) => n + Number(c[key] ?? 0), 0);
    const fraction = (k: keyof Case) => percent(total(k) / group.length);
    const settings = group[0];
    const reads = group.flatMap((c) => c.tools ?? []);
    return {
      variant,
      accuracy: Math.round((total("passed") * 100) / group.length),
      metrics: {
        Model: settings.model ?? "Deterministic",
        Prompt: settings.model ? settings.prompt : "—",
        "Read attempt limit": settings.read_limit ?? (settings.healing ? 6 : 1),
        "Model recovery": !settings.model
          ? "—"
          : settings.healing
            ? "On"
            : "Off",
        Memory: !settings.model ? "—" : settings.memory ? "On" : "Off",
        "Configured fault rate": percent(settings.rate ?? null),
        "Failed read attempts": reads.length
          ? percent(
              reads.filter((r) => r.outcome !== "ok").length / reads.length,
            )
          : "—",
        "Correct runs": total("passed") + " / " + group.length,
        "Validated diagnosis": fraction("correct_diagnosis"),
        "Correct resolutions": total("correct_resolution"),
        "Correct escalations": total("correct_escalation"),
        "Correct recommendation": fraction("correct_recommendation"),
        "Correct outcome": fraction("correct_outcome"),
        "Average latency": duration(total("latency_ms") / group.length),
        P50: duration(times[Math.ceil(group.length * 0.5) - 1]),
        P95: duration(times[Math.ceil(group.length * 0.95) - 1]),
        Tokens: total("tokens"),
        "Context utilization": total("input_budget")
          ? percent(total("input_tokens") / total("input_budget"))
          : "—",
        "Valid responses": total("valid") + " / " + total("model_attempts"),
        "Schema validity": total("model_attempts")
          ? percent(total("valid") / total("model_attempts"))
          : "—",
        "Successful retries":
          total("retry_successes") + " / " + total("retries"),
        "Fallback runs": total("fallback"),
        "Invalid actions blocked": total("blocked"),
        "Included / retrieved": total("included") + " / " + total("retrieved"),
        Receipts: total("receipts"),
        "Duplicate actions": total("duplicates"),
        "Receipt integrity": fraction("integrity"),
      },
    };
  });
}
export function csv(rows: Case[]) {
  const fields = [
    ...new Set(rows.flatMap((r) => Object.keys(r))),
  ] as (keyof Case)[];
  return [
    fields.join(","),
    ...rows.map((r) =>
      fields
        .map((k) => {
          const s =
            typeof r[k] === "object"
              ? JSON.stringify(r[k])
              : String(r[k] ?? "");
          return (
            '"' +
            (/^\s*[=+@-]/.test(s) && typeof r[k] === "string" ? "'" : "") +
            s.replaceAll('"', '""') +
            '"'
          );
        })
        .join(","),
    ),
  ].join("\r\n");
}
function Results({ id }: { id: string }) {
  const q = useData<Job>("/evaluations/" + id, 2000),
    job = q.data;
  if (!job) return <State error={q.error} retry={q.refetch} />;
  const groups = summarize(job.results);
  return (
    <div className="stack">
      <section className="panel">
        <div className="between">
          <h2>
            {modes[job.config.mode]} •{" "}
            {job.config.scenario_id || "All scenarios"}
          </h2>
          <Badge status={job.status} />
        </div>
        <div className="between mt-3">
          <div>
            <p>
              {job.done} of {job.total} cases • {when(job.created_at)}
            </p>
            {job.config.mode === "matrix" && <p>{matrixLabel(job)}</p>}
          </div>
          <div className="row">
            {["JSON", "CSV"].map((f) => (
              <Button
                variant="outline"
                key={f}
                disabled={!job.done}
                onClick={() =>
                  download(
                    "evaluation-" + id + "." + f.toLowerCase(),
                    f === "JSON"
                      ? JSON.stringify(job, null, 2)
                      : csv(job.results),
                  )
                }
              >
                <Download />
                {job.done === job.total ? "Export " : "Export partial "}
                {f}
              </Button>
            ))}
          </div>
        </div>
        <progress
          aria-label="Benchmark progress"
          className="w-full mt-4"
          value={job.done}
          max={job.total}
        />
        {job.error && <p role="alert">{job.error}</p>}
      </section>
      {groups.length > 0 && (
        <>
          <section className="panel">
            <div className="between">
              <h2>Grader pass rate</h2>
              <strong>
                {job.results.filter((r) => r.passed).length} / {job.done} passed
              </strong>
            </div>
            <ResponsiveContainer width="100%" height={180}>
              <BarChart data={groups} layout="vertical">
                <CartesianGrid horizontal={false} stroke="var(--line)" />
                <XAxis type="number" domain={[0, 100]} unit="%" />
                <YAxis
                  dataKey="variant"
                  type="category"
                  width={115}
                  tick={{ fontSize: 12 }}
                />
                <Tooltip contentStyle={{ background: "var(--card)" }} />
                <Bar
                  dataKey="accuracy"
                  unit="%"
                  fill="#4265ec"
                  radius={4}
                  maxBarSize={26}
                />
              </BarChart>
            </ResponsiveContainer>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    <th>Metric</th>
                    {groups.map((g) => (
                      <th key={g.variant}>{g.variant}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {(
                    Object.keys(
                      groups[0].metrics,
                    ) as (keyof (typeof groups)[0]["metrics"])[]
                  ).map((k) => (
                    <tr key={k}>
                      <td>{k}</td>
                      {groups.map((g) => (
                        <td key={g.variant}>{g.metrics[k]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <section className="panel">
            <h2>Scenario results</h2>
            {job.results.map((r) => (
              <details key={r.run_id}>
                <summary>
                  {r.scenario_id}　{r.variant}　
                  <Badge status={r.passed ? "passed" : "failed"} />　
                  {duration(r.latency_ms)}
                </summary>
                <p>{r.summary}</p>
                <Raw value={r} />
              </details>
            ))}
          </section>
        </>
      )}
    </div>
  );
}
export default function Bench({ compare }: { compare: boolean }) {
  const { job } = useParams(),
    [params] = useSearchParams(),
    navigate = useNavigate();
  const modelQuery = useModels(),
    models = modelQuery.data,
    scenarios = useCatalog(),
    history = useData<Job[]>("/evaluations", 4000);
  const [mode, setMode] = useState(
      compare
        ? "models"
        : Object.hasOwn(modes, params.get("mode") || "")
          ? params.get("mode")!
          : "baseline",
    ),
    [model, setModel] = useState(""),
    [scenario, setScenario] = useState("SC-01"),
    [matrixReads, setMatrixReads] = useState("bounded"),
    [rate, setRate] = useState(30),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const required = ["models", "source", "matrix", "memory", "prompt"].includes(
    mode,
  );
  const selected = required ? model || models?.available[0] : model;
  const unavailable =
    (required || !!selected) &&
    (!models?.memory || models.available.length !== 2);
  const path = compare ? "/comparison" : "/evaluations";
  return (
    <>
      <Heading
        title={compare ? "Model comparison" : "Evaluations"}
        sub="Benchmark the agent in isolated simulations with automatic test approvals."
      >
        {job && (
          <Link to={path}>
            Back to {compare ? "model comparison" : "evaluations"}
          </Link>
        )}
      </Heading>
      {job ? (
        <Results id={job} />
      ) : (
        <div className="two items-start">
          {operator() && (
            <section className="panel stack">
              <h2>New benchmark</h2>
              <label>
                Evaluation mode
                <select value={mode} onChange={(e) => setMode(e.target.value)}>
                  {Object.entries(modes).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Scope
                <select
                  disabled={mode === "matrix"}
                  value={mode === "matrix" ? "" : scenario}
                  onChange={(e) => setScenario(e.target.value)}
                >
                  <option value="">All 20 scenarios</option>
                  {scenarios.data?.map((s) => (
                    <option key={s.scenario_id} value={s.scenario_id}>
                      {s.scenario_id} • {s.title}
                    </option>
                  ))}
                </select>
              </label>
              {mode !== "models" && (
                <label>
                  Primary model
                  <select
                    value={selected || ""}
                    onChange={(e) => setModel(e.target.value)}
                  >
                    {!required && <option value="">Deterministic</option>}
                    {models?.available.map((m) => (
                      <option key={m}>{m}</option>
                    ))}
                  </select>
                </label>
              )}
              {mode === "rate" && (
                <label>
                  Fault rate • {rate}%
                  <input
                    type="range"
                    value={rate}
                    min={1}
                    max={100}
                    onChange={(e) => setRate(+e.target.value)}
                  />
                </label>
              )}
              {mode === "memory" && (
                <p>
                  Both groups start with one deterministic run of the same
                  scenario. Only verified results qualify for retrieval.
                </p>
              )}
              {mode === "matrix" && (
                <>
                  <label>
                    Read policy
                    <select
                      value={matrixReads}
                      onChange={(e) => setMatrixReads(e.target.value)}
                    >
                      <option value="bounded">
                        Retry transient reads in all batches
                      </option>
                      <option value="linked">
                        Original control · one attempt in B and D
                      </option>
                    </select>
                  </label>
                  <p>
                    100 cases with seed 42. C and D inject 30% read faults. B
                    and D disable model recovery.{" "}
                    {matrixReads === "bounded"
                      ? "All batches allow up to six attempts per read."
                      : "B and D also disable read retries."}
                  </p>
                </>
              )}
              {modelQuery.error ? (
                <State error={modelQuery.error} retry={modelQuery.refetch} />
              ) : (
                unavailable &&
                models && (
                  <p>
                    Install both Qwen models and MiniLM in Ollama to run this
                    comparison.
                  </p>
                )
              )}
              {error && <p role="alert">{error}</p>}
              <Button
                disabled={busy || unavailable || !models || modelQuery.isError}
                onClick={async () => {
                  setBusy(true);
                  try {
                    const { id } = await api<{ id: string }>("/evaluations", {
                      mode,
                      ...(mode === "matrix" && { matrix_reads: matrixReads }),
                      model: selected || null,
                      scenario_id: mode === "matrix" ? null : scenario || null,
                      rate: rate / 100,
                    });
                    void cache.invalidateQueries({
                      queryKey: ["/evaluations"],
                    });
                    navigate(path + "/" + id);
                  } catch (e) {
                    setError((e as Error).message);
                  } finally {
                    setBusy(false);
                  }
                }}
              >
                <Play />
                Start evaluation
              </Button>
            </section>
          )}
          <section className="panel">
            <h2>Evaluation history</h2>
            {!history.data?.length ? (
              <State
                error={history.error}
                empty={history.data ? "No evaluations yet." : undefined}
              />
            ) : (
              history.data.map((j) => (
                <div className="between my-5" key={j.id}>
                  <div>
                    <Link to={path + "/" + j.id}>
                      {modes[j.config.mode]} • {j.config.scenario_id || "All"}
                    </Link>
                    <p>
                      {when(j.created_at)} • {j.done}/{j.total}
                    </p>
                    {j.config.mode === "matrix" && <p>{matrixLabel(j)}</p>}
                  </div>
                  <Badge status={j.status} />
                </div>
              ))
            )}
          </section>
        </div>
      )}
    </>
  );
}
