# Resilient Ops Copilot — architecture and five-week build plan

The [ten-phase browser console checklist](docs/evaluation/console-verification.md) covers the subsequent frontend work, live evaluation and deployment checks. The original architecture plan follows.

Build one simulated settlement incident from alert to verified recovery, then use the same workflow for the other 19 cases. The eight phases below describe the design. **Phase 6 is the actual build order**. Start with its first row.

[Assignment brief](<Track 1 Agentic Harness Engineering.docx>)

## Phase 1 — Discovery, scope and requirements

At 02:07, a synthetic overnight job fails with 1,240 trades unsettled. The copilot reads logs, finds the missing input file, recalls a similar incident, and consults RB-07. Once the file arrives, it proposes a specific rerun. A human reviews the evidence. After approval, the copilot performs the action once, verifies settlement, and records the outcome. A permanent failure or a rejected proposal must end safely with an explanation.

| Required for the submitted MVP | Acceptance evidence |
|---|---|
| Synthetic test bed with at least 6 tools, at least 8 runbooks and 20 scenarios with private answer keys | Run every case end to end. Grade against final mock state and the expected action. |
| Typed workflow, SQLite checkpoints, incident memory, token-limited context, versioned prompts | Restart a run, retrieve a relevant past incident and compare prompt v1/v2 on all 20 cases. |
| Human approval before every operational write and a complete trace for every run | Join each committed change to its approved proposal and each run to its trace. Target 100% for both. |
| Recover from unreliable tools and invalid model output | Resolve at least 17/20 with 30% tool faults. Improve by at least six resolutions against healing off at the same fault rate. |
| Safe restart | Pass five distinct process-kill tests with no repeated side effects. |

**Operating targets chosen for this design.** One laptop, synthetic data, one worker, 20 queued incidents and five viewers. Target p95 under 500 ms for local reads and approval acknowledgment. Measure model latency and human waiting time separately. Keep state across process and machine restarts. Only authenticated operators may change the simulated environment. Checkpointing, audit recording and report storage are internal bookkeeping.

**Scope boundary.** The MVP includes a CLI, a small incident and approval page, and the tracing dashboard. Defer live banking integrations, autonomous approvals, multi-tenancy, SSO, distributed workers and a separate frontend application. The main technical risks are duplicate execution after a crash, stale approvals, leakage of grading keys into retrieval, and poor structured output on laptop-sized models. Phases 3, 4 and 7 give each risk an explicit control or test.

## Phase 2 — High-level system architecture

Use one Python package. Start it from a CLI in week 1. Add a web process and a single worker using the same application services once the incident works end to end. SQLite holds the durable queue, so an approval can remain pending overnight with no worker occupied.

~~~text
Browser -> FastAPI + Jinja2 --+
CLI / evaluation client ------+-> run and decision services -> app.db
                                                              ^
Single worker -> LangGraph -> read evidence / propose / act ---+
                   |      |           |                 (mock state + receipt)
                   |      |           +-> LiteLLM -> Ollama primary / fallback
                   |      +-> SQLite reports -> ChromaDB similarity index
                   +-> checkpoints.db
API and worker -> structured events + OpenTelemetry -> Phoenix dashboard
Private grader -> observed outcome + independent answer key -> results
~~~

| Layer | Decision and reason |
|---|---|
| Language and workflow | Python 3.11, uv, Pydantic, LangGraph and its SQLite checkpointer. The graph defines allowed transitions and survives pauses. |
| Frontend and backend | FastAPI, Jinja2, HTML forms and a timeline refresh button. One origin and one build. |
| Model | LiteLLM with Ollama on the host. Initially benchmark qwen2.5:3b and qwen2.5:1.5b on three cases. Freeze model digests after validation. Two local models provide model fallback, while a host outage exercises escalation. |
| Storage and caching | SQLite for state, receipts, reports and audit events. ChromaDB for similarity search. Cache immutable runbooks and prompts in memory by content hash. |
| Identity | Local operator and auditor accounts, Argon2id password hashes, server-side sessions. CLI operators authenticate too. |
| Hosting and traces | Local Docker Compose, persistent volumes, OpenTelemetry and Arize Phoenix. One private VM can host a shared demo. |

**Trade-off.** One worker limits throughput but makes restart ownership and debugging simpler. All simulated mutations live in the same database as their receipts. This allows an atomic commit in the capstone. A future external tool would need its own idempotency and reconciliation contract.

## Phase 3 — Data modeling and database design

Use UTC timestamps and opaque IDs stored as TEXT. JSON columns below are validated TEXT. Enable foreign keys on every connection, WAL mode on local disk, a busy timeout, and short write transactions. PK means primary key, FK means foreign key. Versioned scenario fixtures, runbooks and prompts live in Git.

| Table | Columns and constraints |
|---|---|
| users | id TEXT PK, username TEXT UNIQUE, password_hash TEXT, role TEXT restricted to operator/auditor, active INTEGER |
| sessions | token_hash TEXT PK, user_id TEXT FK users, csrf_hash TEXT, expires_at TEXT |
| runs | id TEXT PK, scenario_id TEXT, fixture_version TEXT, creator_id TEXT FK users, request_key TEXT, request_hash TEXT, status TEXT, config_json TEXT, created_at TEXT, updated_at TEXT, UNIQUE(creator_id, request_key) |
| resources | run_id TEXT FK runs, resource_id TEXT, kind TEXT, state_json TEXT, version INTEGER, PK(run_id, resource_id). Represents jobs, files or dependencies in an isolated simulation. |
| proposals | id TEXT PK, run_id TEXT FK runs, revision INTEGER, tool TEXT, args_json TEXT, preconditions_json TEXT, evidence_json TEXT, runbook_id TEXT, plan_hash TEXT, UNIQUE(run_id, revision) |
| decisions | proposal_id TEXT PK FK proposals, actor_id TEXT FK users, decision TEXT restricted to approve/reject, plan_hash TEXT, decided_at TEXT |
| receipts | proposal_id TEXT PK FK proposals, result_json TEXT, committed_at TEXT |
| events | id INTEGER PK, run_id TEXT FK runs, event_key TEXT, kind TEXT, data_json TEXT, trace_id TEXT, at TEXT, UNIQUE(run_id, event_key) |
| reports | run_id TEXT PK FK runs, outcome TEXT, summary TEXT, evidence_json TEXT, created_at TEXT |

Indexes: runs(status, created_at) for scheduling, events(run_id, id) for timeline pagination, sessions(expires_at) for cleanup. LangGraph owns its schema in checkpoints.db. Use run_id as the persistent thread ID. Graph state contains current step, evidence references, diagnosis, proposal ID and verification result.

**State flow:** queued → investigating → awaiting approval → executing → verifying → resolved. Rejection ends as rejected. Exhausted recovery or failed verification ends as escalated. A changed plan creates a new revision and goes back for approval.

**Crash rule:** Give each logical proposal a stable ID across replay. In a single SQLite transaction, first check for an existing receipt. If found, return its result. Otherwise validate the current proposal, decision, hash and live prerequisites, then commit the resource mutation, receipt and audit event together. Never hold the transaction open during model calls or human review. If a process dies after commit, replay sees the receipt even if the resource has already changed. The checkpoint and application databases commit independently. On startup reconcile unfinished runs from their saved graph position, durable decisions, receipts and reports before scheduling new work.

**Memory:** Retrieve up to three verified prior summaries from Chroma. Start with a 3,000-token input budget and adjust to the measured model context limit. Reserve room for instructions, output, current evidence and runbook before adding history. Keep evidence IDs when trimming. Rebuild the index from SQLite reports and versioned seeds. Always read approvals and live job status from SQLite.

## Phase 4 — API and integration contracts

Base path: /api/v1. Both roles can read scenarios, runs, events and reports. Operators create runs and decide proposals. Expose operational tools only inside the worker.

| Method and path | Purpose |
|---|---|
| POST /sessions · DELETE /sessions/current | Authenticate or revoke a session |
| GET /scenarios · GET /runs | List available cases or recent runs |
| POST /runs | Validate config, create fixtures and enqueue atomically |
| GET /runs/{id} · GET /runs/{id}/events?after=42 | Inspect the current proposal and its timeline |
| POST /runs/{id}/decisions | Accept one decision for the current revision |
| GET /runs/{id}/report | Return the verified or escalated outcome |
| GET /health/live · GET /health/ready | Internal process and dependency checks |

**1. Start an incident.** POST /runs with an Idempotency-Key header.
~~~json
{"scenario_id":"SC-01","prompt_version":"v2","fault_rate":0.3,"healing":true,"seed":42}
~~~
202 response:
~~~json
{"run_id":"run_001","status":"queued"}
~~~

**2. Inspect the proposed action.** GET /runs/run_001 has no request body. Example 200 response (digest abbreviated):
~~~json
{"run_id":"run_001","status":"awaiting_approval","proposal":{"id":"p1","revision":1,"hash":"sha256:abcd…","tool":"rerun_job","args":{"job_id":"settlement-nightly"},"preconditions":["exchange file present"],"runbook_id":"RB-07","evidence_ids":["log-04","file-02"]}}
~~~

**3. Decide.** POST /runs/run_001/decisions. The server derives the actor from the session and expects the complete digest returned by the inspection endpoint.
~~~json
{"proposal_id":"p1","hash":"sha256:abcd…","decision":"approve"}
~~~
202 response:
~~~json
{"run_id":"run_001","proposal_id":"p1","decision":"approve","execution_status":"pending"}
~~~

Persist the decision and make the run eligible to resume in one transaction. Resume the same graph thread outside the request. An identical replay returns the existing result. A conflicting decision, stale revision or reused creation key with different inputs returns 409. Use 401 for missing sessions, 403 for insufficient role, 404 for unknown resources and 422 for invalid inputs. Validate the proposal belongs to the requested run. Use HttpOnly and SameSite cookies, CSRF protection for mutations and Secure cookies over HTTPS.

**Tool contract.** Each registered tool declares name, read/write classification, Pydantic input and output schemas, and timeout. A diagnosis must identify a runbook, cite observed evidence IDs, and propose a registered action or escalation. Validate all three before presenting the plan. Retrieved text and model responses cannot invoke the executor directly.

## Phase 5 — Project scaffolding and core setup

Create directories as their milestone starts. Braces below group sibling files or folders.

~~~text
FinTech/
  PROJECT_PLAN.md
  README.md
  pyproject.toml   uv.lock   .python-version   .env.example   .gitignore
  Dockerfile   compose.yaml   .github/workflows/ci.yml
  migrations/001_initial.sql
  src/copilot/
    cli.py   config.py   db.py
    operations/{fixtures.py,tools.py,executor.py}
    workflow/{state.py,graph.py,worker.py}
    harness/{approvals.py,memory.py,context.py,prompts.py,healing.py,tracing.py}
    model/{router.py,diagnosis.py}
    web/{app.py,auth.py,schemas.py,templates/,static/}
  data/{scenarios/,runbooks/,memory_seed/}
  prompts/{v1.yaml,v2.yaml}
  evaluation/{runner.py,grader.py,ground_truth/}
  tests/{unit/,integration/,e2e/,crash/}
  scripts/{backup.sh,restore.sh}
  docs/{design/,evaluation/,governance/,demo/}
~~~

1. Pin Python 3.11, declare dependencies and commit uv.lock. Configure Ruff, mypy and pytest in pyproject.toml. Ignore .env, local databases, model files and generated traces.
2. Define APP_DB_PATH, CHECKPOINT_DB_PATH, CHROMA_PATH, OLLAMA_BASE_URL, PRIMARY_MODEL, FALLBACK_MODEL, OTEL_EXPORTER_OTLP_ENDPOINT and COOKIE_SECURE in .env.example. Create local users interactively.
3. Implement CLI commands for migrate, seed, create-user, run, decide, worker and evaluate as their modules land. Document a clean checkout using uv sync --frozen. Make migrations and fixture seeding repeatable.
4. Build web and worker from the same image. Mount private grading keys only in the evaluator. Configure separate persistent storage for app data and Phoenix. Verify the worker container can reach host Ollama.
5. CI on pull requests runs formatting, lint, types, migrations, and pytest with a deterministic model stub. Run a real-model smoke test on the demo laptop before release. Publish or deploy only a tested, tagged image.

## Phase 6 — Iterative implementation roadmap

| When / owner | Modules to build in dependency order | Gate to move forward |
|---|---|---|
| Week 1, first session · Testing lead + Core A | Write SC-01 fixture, RB-07 and private expected outcome. Implement read tools and the grader predicate. | Grader rejects a job marked successful with only 1,239 settled trades. |
| Week 1 · Testing lead + Core A | Complete scenario catalog, ground truth, 8 runbooks and ≥6 tools. Connect typed graph intake → evidence → diagnosis → proposal → approval → mock execution → verify → report. Use a stub diagnosis for the first path. Emit run and node events from day one. Benchmark real model separately. | Design review shows one CLI incident end to end, its trace and the 20-case catalog. |
| Week 2 · Core A + B | Implement SQLite checkpoints, proposal revisions, atomic executor, recovery and human decisions. Connect LiteLLM, verified memory retrieval and context budget. Add the minimal web approval page over the same services. | Kill the worker immediately after the write commits. After restart, one receipt, one rerun and 1,240 settled trades remain. |
| Week 3 · Architect + core developers | Version YAML prompts. Add reproducible tool faults, retry, repair, fallback, breaker and escalation. Export traces to Phoenix. | Live mid-review at 30% faults demonstrates both successful recovery and escalation with evidence. |
| Week 4 · Testing & Telemetry Lead | Freeze configs. Run matrix, prompt comparison and crash suite. Inspect failed cases and export scenario-level outcomes. | Recompute all four success metrics from archived results. Record any missed target. |
| Week 5 · Documentation & Demo Lead | Finish README, inventory card, regulatory mapping, six-page report, screenshots and demo video. Rehearse install, restore and demo. | Tag v1.0 and deliver the 10-minute demo with Q&A. |

**First six tools:** get_job_status, read_logs, check_file, read_runbook, rerun_job and get_settlement_summary. Each scenario supplies only synthetic resources, evidence and deterministic environmental changes such as a file arriving on the second check. Add further tool types when a runbook needs them.

**Recovery defaults:** The v1.0 baseline allowed three attempts for transient reads. The Phase 6 rerun allows six, with back-off capped at two seconds and a maximum total back-off of 7.5 seconds per read. Existing runs retain their recorded policy. One schema repair for malformed output, then one fallback model attempt. Open the model circuit after three consecutive transient failures and allow a probe after 30 s. Bound total waiting time and escalate with evidence. Configure one retry owner per call to avoid multiplying library retries. With healing off, disable retries, repair, fallback and circuit recovery while preserving validation, approval, execution receipts and tracing.

## Phase 7 — Testing, security and quality assurance

| Test level | Critical paths |
|---|---|
| Unit | Tool schemas, unsupported actions, fault schedule, prompt loading, token trimming, breaker reset, retry budget and grader predicates. |
| Integration | Real temporary SQLite and Chroma storage. Concurrent approval, rejection, stale preconditions, receipt replay, invalid evidence, cross-run isolation and memory retrieval. |
| End to end | Submit, inspect, approve, verify and read report through the public interface. Also reject a proposal, exhaust tool retries and return invalid model output. |
| Crash suite | Kill during investigation, while waiting for approval, after approval before execution, after mutation commit before checkpoint, and after verification before report save. Resume each case to completion and inspect decisions, side effects and reports. |

**Efficient evaluation schedule.** Run the same 20 cases in each row. Reuse row A as the v2 half of the prompt comparison. Five batches give **100 executions** covering both experiments.

| Batch | Prompt | Target tool fault probability | Healing | Comparison |
|---|---|---:|---|---|
| A | v2 | 0% | On | Clean reference and prompt comparison |
| B | v2 | 0% | Off | Clean baseline |
| C | v2 | 30% | On | Resolution target |
| D | v2 | 30% | Off | Matched uplift baseline |
| E | v1 | 0% | On | Compare with A |

Freeze scenario versions, model digests, inference settings, seed, initial memory and grading rules. Start each run in an isolated world with the same seed memory. Key simulated faults by scenario, logical call and attempt. Record the actual failed-call fraction, which can differ from 30% in finite samples. Save manifest, observed state, approval identity, trace ID, retries, tokens and elapsed times per run. Grade from resources and receipts. Report uplift as (C resolutions − D resolutions) / 20 × 100 percentage points. Use a real operator for measured write approvals. Automated decision fixtures belong in CI. If prompts or policies change after measurement, rerun affected paired batches.

**Pre-launch checklist**

- [ ] Pydantic rejects unknown tools, unexpected fields, oversized logs and out-of-range configs.
- [ ] Parameterized SQL and escaped template output protect database and browser inputs.
- [ ] Login throttling, queue limits, per-run timeouts and bounded retries limit resource consumption.
- [ ] Role checks, CSRF tokens, expiring sessions and exact proposal digests protect decisions.
- [ ] Logs and traces exclude credentials, cookies and secrets. Grade keys cannot reach model context.
- [ ] Containers run unprivileged, dashboards and inference endpoints bind privately, and denied requests are tested.

## Phase 8 — Deployment, monitoring and launch

1. Freeze the release manifest. On a clean laptop or private single host, run migrations, seed fixtures, create accounts and start web, worker, Phoenix and local models. Use encrypted storage and a TLS reverse proxy on a shared host.
2. Smoke-test SC-01 using a real operator and model. Verify the report, trace, receipt and resulting mock state. Exercise a forced timeout and worker restart. Measure API p95 separately from inference latency and approval wait.
3. Emit structured logs with run ID, trace ID, node, tool, duration, attempt and error class. Record escalations with the last actionable error. Surface queue age, worker heartbeat, model failures, retry counts and missing traces. Flag heartbeat gaps over 60 seconds and any receipt without matching approval.
4. Back up daily and before migrations. Pause intake, stop the worker cleanly and take consistent SQLite backups of both databases. Save configuration and evaluation evidence, retain seven copies on separate storage, and rebuild Chroma from source records. Rehearse restoring a run paused for approval. Roll back schema and application image as a matched pair.
5. Submit the tagged Git repository, test bed, reproducible README, evaluation results, dashboard screenshots, crash-resume and fault-injection video, six-page final report and 10-minute live demo with Q&A. Include an AI-system inventory card and a mapping of approval logs, traces and incident reports to the brief’s RBI IT governance (2023), CERT-In incident reporting (2022), SEBI cyber resilience (2024) and RBI FREE-AI (2025) references. For each mapping, identify the relevant source provision, project control, evidence location and remaining gap.

The rubric awards 25 points for the working system, 25 for engineering depth, 20 for measured evidence, and 10 each for testing and telemetry, documentation and regulatory mapping, and the demo. Preserve evidence while building each milestone.

**Which phase or module would you like to generate code for first?** The smallest runnable starting point is SC-01, RB-07, the mock read tools and the settlement grader in Phase 6.
