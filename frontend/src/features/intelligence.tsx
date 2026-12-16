import { useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { Copy, Download } from "lucide-react";
import { Light as Highlight } from "react-syntax-highlighter";
import json from "react-syntax-highlighter/dist/esm/languages/hljs/json";
import { atomOneDark } from "react-syntax-highlighter/dist/esm/styles/hljs";
import { operator, useData } from "@/api/client";
import {
  Badge,
  Button,
  Facts,
  Heading,
  Raw,
  State,
  Tabs,
  download,
  duration,
  terminal,
} from "@/components/shared";
import { RunPicker, type Detail, type EventRow } from "./run";
Highlight.registerLanguage("json", json);
interface Exchange {
  stage: string;
  trace_id: string;
  payload: Record<string, any>;
}
interface Prior {
  run_id: string;
  runbook_id: string;
  scenario_id: string;
  summary: string;
  similarity?: number;
  eligible?: boolean;
}
function parse(value: unknown) {
  try {
    return typeof value === "string" ? JSON.parse(value) : value;
  } catch {
    return value;
  }
}
export function Viewer({ value, title }: { value: unknown; title: string }) {
  const [raw, toggle] = useState(false),
    [copied, set] = useState("");
  if (value == null)
    return <State empty="This attempt has no recorded data for this field." />;
  const exact = typeof value === "string" ? value : JSON.stringify(value);
  const parsed = parse(value),
    structured = parsed != null && typeof parsed === "object";
  const text = structured && !raw ? JSON.stringify(parsed, null, 2) : exact;
  return (
    <div>
      <div className="between my-3">
        <Button
          variant="outline"
          disabled={!structured}
          onClick={() => toggle(!raw)}
        >
          {raw ? "Format JSON" : "Show raw"}
        </Button>
        <div className="row">
          <Button
            variant="ghost"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(text);
                set("Copied");
              } catch {
                set("Select text to copy");
              }
              setTimeout(() => set(""), 2000);
            }}
          >
            <Copy />
            {copied || "Copy"}
          </Button>
          <Button
            variant="outline"
            onClick={() =>
              download(title + (structured ? ".json" : ".txt"), exact)
            }
          >
            <Download />
            Download
          </Button>
        </div>
      </div>
      {structured && !raw ? (
        <Highlight
          language="json"
          style={atomOneDark}
          customStyle={{ padding: 20, borderRadius: 10, maxHeight: "60vh" }}
          wrapLongLines
        >
          {text}
        </Highlight>
      ) : (
        <pre>{text}</pre>
      )}
    </div>
  );
}
function Inspector({ rid, r }: { rid: string; r: Detail }) {
  const [params, set] = useSearchParams();
  const q = useData<Exchange[]>(
    "/runs/" + rid + "/llm-exchanges",
    terminal(r.status) || r.status === "awaiting_approval" ? 60000 : 2500,
    operator() && !!r.config.capture,
  );
  const { refetch } = q;
  useEffect(() => {
    if (
      operator() &&
      r.config.capture &&
      (terminal(r.status) || r.status === "awaiting_approval")
    )
      void refetch();
  }, [refetch, r.status, r.config.capture]);
  if (!operator())
    return <State empty="Only operators can read raw model exchanges." />;
  if (!r.config.capture)
    return (
      <State empty="Start a live simulation with capture enabled to inspect the exchange." />
    );
  if (!q.data || q.error) return <State error={q.error} retry={q.refetch} />;
  const index = Math.max(
    0,
    q.data.findIndex((x) => x.stage === params.get("attempt")),
  );
  const item = q.data[index];
  if (!item)
    return (
      <State empty="No exchange available. Inference may be pending or capture retention may have expired." />
    );
  const p = item.payload,
    body = parse(p.response_json);
  const fields: Record<string, unknown> = {
    "System prompt": p.system_prompt,
    "User prompt": p.user_prompt,
    "Retrieved memory": p.memory,
    "Request JSON": p.request_json,
    "Response schema": p.schema,
    "Raw response": p.raw_response,
    "Response JSON": p.response_json,
    "Parsed findings": p.parsed_findings,
    Validation: {
      attempt: p.validation_status,
      error: p.error_message,
      simulated: p.injected,
      runbook_validation: p.runbook_validation,
      review: r.summary,
      checks: r.proposal?.preconditions,
      evidence: r.proposal?.evidence_ids,
    },
    Performance: {
      latency_ms: p.latency_ms,
      prompt_tokens: p.input_tokens,
      output_tokens: p.output_tokens,
      budget: p.input_limit,
      preflight_bound: p.preflight_bound,
      ollama_ns: Object.fromEntries(
        Object.entries(body || {}).filter(([key]) => key.endsWith("_duration")),
      ),
    },
  };
  const query = params.get("tab") || "";
  const tab = Object.hasOwn(fields, query) ? query : "System prompt";
  return (
    <section className="panel inspector">
      <div className="between">
        <select
          aria-label="Model attempt"
          value={index}
          onChange={(e) =>
            set({ tab, attempt: q.data![+e.target.value].stage })
          }
        >
          {q.data.map((x, i) => (
            <option key={x.stage} value={i}>
              Attempt {i + 1} • {x.stage} • {x.payload.model}
            </option>
          ))}
        </select>
        <Badge
          status={
            p.runbook_validation?.passed === false
              ? "rejected"
              : p.validation_status || "running"
          }
        />
      </div>
      {p.injected && (
        <p className="my-3">
          This attempt failed through a synthetic fault before the HTTP request.
        </p>
      )}
      <div className="two my-4">
        <div>
          <Facts
            data={{
              "Token budget":
                (p.input_tokens ?? "—") + " / " + (p.input_limit ?? "—"),
              "Output tokens": p.output_tokens,
              Latency: p.latency_ms != null ? duration(p.latency_ms) : null,
            }}
          />
          <progress
            className="w-full"
            value={p.input_tokens || 0}
            max={p.input_limit || 1}
          />
        </div>
        <Facts
          data={{
            "Prompt version": p.prompt_version,
            "SHA-256": <code>{p.prompt_hash}</code>,
            Trace: <code>{item.trace_id}</code>,
          }}
        />
      </div>
      {p.error_message && <p role="alert">{p.error_message}</p>}
      <Tabs
        items={Object.keys(fields)}
        value={tab}
        set={(v) => set({ tab: v, attempt: item.stage })}
      />
      <Viewer
        key={tab + index}
        value={fields[tab]}
        title={rid + "-" + item.stage + "-" + tab}
      />
    </section>
  );
}
function PriorCard({
  prior: p,
  label,
  link = true,
}: {
  prior: Prior;
  label: string;
  link?: boolean;
}) {
  return (
    <section className="panel">
      <div className="between">
        <h3>
          {p.scenario_id} • {p.runbook_id}
        </h3>
        <b>{label}</b>
      </div>
      <p className="my-3">{p.summary}</p>
      <div className="between">
        {link ? (
          <Link to={"/live/" + p.run_id}>
            <code>{p.run_id.slice(0, 8)}</code>
          </Link>
        ) : (
          <small>Seed incident</small>
        )}
        {p.similarity != null && (
          <span>Similarity {p.similarity.toFixed(3)}</span>
        )}
      </div>
    </section>
  );
}
function Memory({ rid, r }: { rid?: string; r?: Detail }) {
  const q = useData<{
    collection: string;
    embedding: string;
    verified: Prior[];
    seeds: Prior[];
  }>("/memory", 5000);
  const events = useData<EventRow[]>(
    "/runs/" + rid + "/memory",
    r && !terminal(r.status) ? 3000 : false,
    !!rid,
  );
  if (!q.data) return <State error={q.error} />;
  const d = q.data,
    diagnosis = events.data?.findLast(
      (e) => e.kind === "model_diagnosis",
    )?.data,
    matches: Prior[] =
      events.data?.findLast((e) => e.kind === "memory_results")?.data.matches ||
      diagnosis?.retrieved ||
      [];
  const context =
    events.data?.findLast((e) => e.kind === "prompt_context")?.data ||
    (diagnosis && {
      included: diagnosis.retrieved.map((p: Prior) => p.run_id),
    });
  return (
    <div className="stack">
      <section className="panel">
        <h2>Verified incident index</h2>
        <Facts
          data={{
            "ChromaDB collection": d.collection,
            "Ollama embedding": d.embedding,
            "Eligible reports": d.verified.length,
            "Seed incidents": d.seeds.length,
            "Similarity threshold": "> 0.35 • top 3 in the same runbook",
          }}
        />
        <Link className="block mt-4" to="/evaluations?mode=memory">
          Compare memory on and off
        </Link>
      </section>
      {r && (
        <>
          <div className="between">
            <h2>{r.scenario_id} • Retrieved context</h2>
            <Badge
              status={
                d.verified.some((p) => p.run_id === rid)
                  ? "eligible"
                  : terminal(r.status)
                    ? "ineligible"
                    : "pending_verification"
              }
            />
          </div>
          {context && (
            <p>
              {context.included.length} of {matches.length} matches included in
              the final prompt.
            </p>
          )}
          <div className="two">
            {matches.map((p) => (
              <PriorCard
                key={p.run_id}
                prior={p}
                link={!d.seeds.some((s) => s.run_id === p.run_id)}
                label={
                  p.eligible === false
                    ? "Below threshold"
                    : !context
                      ? "Pending"
                      : context.included.includes(p.run_id)
                        ? "Included"
                        : "Over budget"
                }
              />
            ))}
          </div>
          {!matches.length && (
            <State
              error={events.error}
              empty={
                events.data
                  ? r.config.memory || diagnosis
                    ? "No matching history recorded."
                    : "Memory was disabled for this simulation."
                  : undefined
              }
              retry={events.refetch}
            />
          )}
          <details>
            <summary>Final prompt context</summary>
            <Raw
              value={matches.filter((p) =>
                context?.included.includes(p.run_id),
              )}
            />
          </details>
        </>
      )}
      <h2>Eligible memories</h2>
      <div className="two">
        {d.verified.map((p) => (
          <PriorCard
            key={p.run_id}
            prior={p}
            label={p.run_id === rid ? "Newly verified" : "Verified"}
          />
        ))}
        {d.seeds.map((p) => (
          <PriorCard key={p.run_id} prior={p} label="Seed" link={false} />
        ))}
      </div>
    </div>
  );
}
export default function Intelligence({ mode }: { mode: string }) {
  const { rid } = useParams(),
    r = useData<Detail>("/runs/" + rid, 5000, !!rid),
    q = useData<
      Array<{
        version: string;
        system: string;
        repair: string;
        ledger_reconciliation: string;
        hash: string;
      }>
    >("/prompts", false, mode === "prompts");
  if (mode === "prompts")
    return (
      <>
        <Heading
          title="Prompt explorer"
          sub="System instructions, repair guidance and ledger reconciliation rules."
        />
        <div className="two">
          {q.data?.map((p) => (
            <section key={p.version} className="panel">
              <h2>{p.version}</h2>
              <code>{p.hash}</code>
              <Viewer title={p.version} value={p.system} />
              <details>
                <summary>Repair and ledger instructions</summary>
                <Raw value={[p.repair, p.ledger_reconciliation]} />
              </details>
            </section>
          )) || <State error={q.error} />}
        </div>
      </>
    );
  return (
    <>
      <Heading
        title={mode === "memory" ? "Agent memory" : "AI inspector"}
        sub={
          rid
            ? r.data?.scenario_id
            : "Select a simulation to inspect its context."
        }
      >
        <RunPicker mode={mode} rid={rid} />
      </Heading>
      {rid && (
        <Link className="inline-block mb-4" to={"/live/" + rid}>
          Return to simulation
        </Link>
      )}
      {rid && !r.data ? (
        <State error={r.error} />
      ) : mode === "memory" ? (
        <Memory rid={rid} r={r.data} />
      ) : rid && r.data ? (
        <Inspector rid={rid} r={r.data} />
      ) : (
        <State empty="Select a live AI run with exchange capture enabled." />
      )}
    </>
  );
}
