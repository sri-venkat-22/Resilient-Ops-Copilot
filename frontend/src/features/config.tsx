import { useRef, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { Play, FlaskConical } from "lucide-react";
import {
  api,
  cache,
  launch,
  operator,
  useData,
  useModels,
  useUI,
  type Models,
} from "@/api/client";
import {
  Badge,
  Button,
  Facts,
  Heading,
  Modal,
  State,
} from "@/components/shared";
import { useCatalog, type Config, type Scenario } from "./catalog";
export const faults: Record<string, string> = {
  none: "No targeted fault",
  timeout: "Tool timeout",
  temporary: "Temporary tool failure",
  malformed: "Malformed response",
  unavailable: "Primary unavailable",
  missing: "Missing input file",
  changed: "Changed prerequisites",
  interrupt: "Worker interruption",
  incomplete: "Incomplete settlement",
};
export const alternative = (model: string) =>
  model === "qwen2.5:3b" ? "qwen2.5:1.5b" : "qwen2.5:3b";
const validAttempts = (n: number) => Number.isInteger(n) && n >= 1 && n <= 6;
export function defaults(models: Models): Config {
  const primary = models.available[0] || null;
  const base = {
    model: primary,
    fallback: primary ? alternative(primary) : null,
    healing: !primary || models.available.length === 2,
    retry_reads: null,
    read_attempts: 6,
    seed: 0,
    fault_rate: 0,
    memory: models.memory,
    capture: false,
    prompt_version: "v1",
    fault: "none",
  };
  try {
    const saved = JSON.parse(localStorage.getItem("opsDefaults") || "null");
    if (
      !saved ||
      !(saved.model === null || models.available.includes(saved.model)) ||
      !Object.hasOwn(faults, saved.fault) ||
      !["v1", "v2"].includes(saved.prompt_version) ||
      typeof saved.healing !== "boolean" ||
      (saved.retry_reads != null && typeof saved.retry_reads !== "boolean") ||
      typeof saved.memory !== "boolean" ||
      !Number.isSafeInteger(saved.seed) ||
      !validAttempts(saved.read_attempts) ||
      !Number.isFinite(saved.fault_rate) ||
      saved.fault_rate < 0 ||
      saved.fault_rate > 1
    )
      return base;
    return {
      model: saved.model,
      fallback: saved.model ? alternative(saved.model) : null,
      capture: false,
      seed: saved.seed,
      memory: saved.memory,
      fault_rate: saved.fault_rate,
      healing: saved.healing,
      retry_reads: saved.retry_reads ?? null,
      read_attempts: saved.read_attempts,
      prompt_version: saved.prompt_version,
      fault:
        !saved.model && ["unavailable", "malformed"].includes(saved.fault)
          ? "none"
          : saved.fault,
    };
  } catch {
    return base;
  }
}
export function Configure({ id }: { id: string }) {
  const q = useModels(),
    s = useCatalog();
  return (
    <Modal
      title="Configure simulation"
      close={() => useUI.setState({ launch: "" })}
    >
      {q.data && s.data ? (
        <Form models={q.data} scenarios={s.data} id={id} />
      ) : (
        <State error={q.error || s.error} />
      )}
    </Modal>
  );
}
function Form({
  models,
  scenarios,
  id,
}: {
  models: Models;
  scenarios: Scenario[];
  id?: string;
}) {
  const [scenario, setId] = useState(id),
    [c, set] = useState(() => defaults(models)),
    [busy, wait] = useState(false),
    [message, notify] = useState(""),
    navigate = useNavigate();
  const key = useRef(crypto.randomUUID()),
    lock = useRef(false);
  const update = (value: Partial<Config>) => {
    key.current = crypto.randomUUID();
    notify("");
    const next = { ...c, ...value };
    if (
      !(next.retry_reads ?? next.healing) &&
      !validAttempts(next.read_attempts)
    )
      next.read_attempts = 6;
    set(next);
  };
  const live = !!c.model;
  const retryReads = c.retry_reads ?? c.healing;
  const error =
    live && !models.available.includes(c.model!)
      ? "The selected model is no longer available. Choose another execution mode."
      : live && c.healing && !models.available.includes(c.fallback || "")
        ? "Install the fallback model or turn off self-healing."
        : live && c.memory && !models.memory
          ? "Install all-minilm or disable agent memory."
          : !Number.isSafeInteger(c.seed)
            ? "Enter a seed between −9007199254740991 and 9007199254740991."
            : !validAttempts(c.read_attempts)
              ? "Choose between 1 and 6 read attempts."
              : "";
  return (
    <form
      className="stack"
      onSubmit={async (e) => {
        e.preventDefault();
        if (lock.current || error || (id && !models.worker)) return;
        const settings = {
          ...c,
          memory: live && c.memory,
          capture: live && c.capture,
          fallback: live ? c.fallback : null,
        };
        if (!id) {
          try {
            localStorage.opsDefaults = JSON.stringify({
              ...settings,
              capture: false,
            });
            notify("Defaults saved on this device.");
          } catch {
            notify("Storage is unavailable. Allow site data to save defaults.");
          }
          return;
        }
        wait(true);
        lock.current = true;
        notify("");
        try {
          const result = await api<{ run_id: string }>(
            "/runs",
            { ...settings, scenario_id: scenario },
            key.current,
          );
          void cache.invalidateQueries();
          useUI.setState({ launch: "" });
          navigate("/live/" + result.run_id);
        } catch (err) {
          notify((err as Error).message);
          wait(false);
          lock.current = false;
        }
      }}
    >
      <fieldset className="stack min-w-0" disabled={busy}>
        {id && (
          <label>
            Scenario
            <select
              value={scenario}
              onChange={(e) => {
                setId(e.target.value);
                update({});
              }}
            >
              {scenarios.map((s) => (
                <option key={s.scenario_id} value={s.scenario_id}>
                  {s.scenario_id} • {s.title}
                </option>
              ))}
            </select>
          </label>
        )}
        <div className="two">
          <label>
            Execution mode
            <select
              value={c.model || ""}
              onChange={(e) =>
                update({
                  model: e.target.value || null,
                  fallback: e.target.value ? alternative(e.target.value) : null,
                  fault:
                    !e.target.value &&
                    ["malformed", "unavailable"].includes(c.fault)
                      ? "none"
                      : c.fault,
                })
              }
            >
              <option value="">Deterministic</option>
              {c.model && !models.available.includes(c.model) && (
                <option value={c.model} disabled>
                  {c.model} (offline)
                </option>
              )}
              {models.available.map((m) => (
                <option key={m} value={m}>
                  Live AI • {m}
                </option>
              ))}
            </select>
          </label>
          <label>
            Fallback model
            <select
              disabled={!live || !c.healing}
              value={live && c.healing ? c.fallback || "" : ""}
              onChange={(e) =>
                update({
                  fallback: e.target.value,
                  model: alternative(e.target.value),
                })
              }
            >
              {live && c.healing ? (
                [c.model!, c.fallback!].map((m) => (
                  <option
                    key={m}
                    value={m}
                    disabled={!models.available.includes(m)}
                  >
                    {m}
                    {models.available.includes(m) ? "" : " (offline)"}
                  </option>
                ))
              ) : (
                <option value="">None</option>
              )}
            </select>
          </label>
          <label>
            Prompt version
            <select
              disabled={!live}
              value={c.prompt_version}
              onChange={(e) => update({ prompt_version: e.target.value })}
            >
              <option>v1</option>
              <option>v2</option>
            </select>
          </label>
          <label>
            Targeted fault
            <select
              value={c.fault}
              onChange={(e) => update({ fault: e.target.value })}
            >
              {Object.entries(faults).map(([k, v]) => (
                <option
                  key={k}
                  value={k}
                  disabled={!live && ["malformed", "unavailable"].includes(k)}
                >
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            Read retries
            <select
              value={
                c.retry_reads == null ? "auto" : c.retry_reads ? "on" : "off"
              }
              onChange={(e) =>
                update({
                  retry_reads:
                    e.target.value === "auto" ? null : e.target.value === "on",
                })
              }
            >
              <option value="auto">Follow self-healing</option>
              <option value="on">Retry transient reads</option>
              <option value="off">One attempt only</option>
            </select>
          </label>
          <label>
            Maximum read attempts
            <input
              type="number"
              disabled={!retryReads}
              min={1}
              max={6}
              required
              value={retryReads ? c.read_attempts || "" : 1}
              onChange={(e) => update({ read_attempts: +e.target.value })}
            />
          </label>
          <label>
            Random seed
            <input
              type="number"
              required
              value={c.seed}
              onChange={(e) => update({ seed: +e.target.value })}
            />
          </label>
        </div>
        <label>
          Random tool faults • {Math.round(c.fault_rate * 100)}%
          <input
            type="range"
            min={0}
            max={100}
            value={Math.round(c.fault_rate * 100)}
            onChange={(e) => update({ fault_rate: +e.target.value / 100 })}
          />
        </label>
        <div className="row">
          {(["healing", "memory", "capture"] as const).map((k, i) =>
            !id && k === "capture" ? null : (
              <label key={k}>
                <input
                  type="checkbox"
                  checked={(live || !i) && c[k]}
                  disabled={i > 0 && !live}
                  onChange={(e) => update({ [k]: e.target.checked })}
                />
                {["Self-healing", "Agent memory", "Capture LLM exchange"][i]}
              </label>
            ),
          )}
        </div>
      </fieldset>
      {live && c.capture && (
        <small>
          Operators can inspect full prompts and responses for{" "}
          {models.retention_days} days.
        </small>
      )}
      {!models.available.length && (
        <p>
          No supported Ollama models online. Deterministic simulations are
          available.
        </p>
      )}
      {(error || message) && (
        <div role={message.startsWith("Defaults") ? "status" : "alert"}>
          {error || message}
        </div>
      )}
      <Button disabled={busy || !!error || (!!id && !models.worker)}>
        {id ? (
          <>
            <Play />
            {!models.worker
              ? "Worker offline"
              : busy
                ? "Starting…"
                : "Start simulation"}
          </>
        ) : (
          "Save defaults"
        )}
      </Button>
    </form>
  );
}
export function SettingsPage({ faults = false }: { faults?: boolean }) {
  const q = useModels(),
    m = q.data,
    s = useCatalog();
  if (!m || !s.data)
    return <State error={q.error || s.error} retry={q.refetch} />;
  return (
    <>
      <Heading
        title={faults ? "Fault injection" : "Settings"}
        sub={
          faults
            ? "Choose a targeted failure or set a seeded timeout rate in the simulation form."
            : "Service health and local simulation defaults."
        }
      >
        {operator() && (
          <Button onClick={() => launch()}>
            <FlaskConical />
            Configure simulation
          </Button>
        )}
      </Heading>
      <div className="two items-start">
        {faults ? (
          <section className="panel">
            <h2>Resilience tests</h2>
            <Facts
              data={{
                "Tool timeout": "Retry with backoff",
                "Temporary failure": "Retry a failed read",
                "Malformed response": "Repair the primary output",
                "Primary unavailable": "Switch to fallback",
                "Missing file": "Recheck the delivery",
                "Changed prerequisites": "Block the approved write",
                "Worker interruption": "Resume at diagnosis",
                "Incomplete settlement": "Fail verification",
              }}
            />
            <div className="row mt-5">
              <Link to="/evaluations?mode=healing">Compare self-healing</Link>
              <Link to="/evaluations?mode=rate">Compare fault rates</Link>
            </div>
          </section>
        ) : (
          <div className="stack">
            <section className="panel">
              <div className="between">
                <h2>System health</h2>
                <Button variant="outline" onClick={() => q.refetch()}>
                  Refresh
                </Button>
              </div>
              <Facts
                data={Object.fromEntries(
                  Object.entries({
                    API: !q.isError,
                    SQLite: m.database,
                    "Checkpoint worker": m.worker,
                    Ollama: m.online,
                    MiniLM: m.memory,
                  }).map(([k, v]) => [
                    k,
                    <Badge status={v ? "ok" : "failed"} />,
                  ]),
                )}
              />
              <small className="block mt-3">
                Last worker heartbeat •{" "}
                {m.heartbeat_seconds == null
                  ? "Unknown"
                  : m.heartbeat_seconds + " seconds ago"}
              </small>
            </section>
            <section className="panel">
              <h2>Ollama configuration</h2>
              <p className="my-3">
                The server uses OLLAMA_BASE_URL. Install models on that host,
                then refresh.
              </p>
              {m.installed.map((n) => (
                <pre className="mb-2" key={n}>
                  {n}
                </pre>
              ))}
              <small>Capture retention • {m.retention_days} days</small>
            </section>
          </div>
        )}
        {operator() && (
          <section className="panel">
            <h2 className="mb-4">Simulation defaults</h2>
            <Form models={m} scenarios={s.data} />
          </section>
        )}
      </div>
    </>
  );
}
