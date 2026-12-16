# Resilient Ops Copilot

SC-01 simulates an overnight settlement failure with 1,240 pending trades. The CLI investigates the missing exchange file, observes its arrival, and saves an RB-07 rerun proposal for an operator. Each run has its own mock job and batch.

## Run the browser console

The simulation console shares the CLI's local SQLite database and LangGraph checkpoints. All actions affect synthetic settlement jobs. Use Python 3.11, uv, Node 22.14 or newer and npm.

```sh
uv sync --frozen
npm --prefix frontend ci
npm --prefix frontend run build
uv run copilot create-user night-operator
uv run copilot web
```

Create the account once. Open [Resilient Ops Copilot](http://127.0.0.1:8000/console/) and sign in. The [approval desk](http://127.0.0.1:8000/) still works. To create a read-only account, run `uv run copilot create-user reviewer --role auditor`. For an isolated database, export `APP_DB_PATH="$PWD/var/console/app.db"` before creating users and starting the server. On first open the application upgrades the incident database to schema 3. Back up existing databases and checkpoints together before upgrading.

For frontend development, keep FastAPI on port 8000. Run `npm --prefix frontend run dev` and use [the Vite console](http://127.0.0.1:5173/console/). The dev server proxies the API and event stream. Rebuild the bundle and restart FastAPI after the first production build. Keep the browser, cookies and API on one origin.

### Try a settlement recovery

1. Open **Scenario catalog**. Inspect SC-01, read the failure log and select **Simulate**. The initial view excludes future observations and grading keys.
2. Choose deterministic mode for an offline run. For Live AI, start Ollama and install `qwen2.5:3b`, `qwen2.5:1.5b` and `all-minilm` using `ollama pull`. Check **Settings** for model availability, worker heartbeat and database health. Change the server endpoint with `OLLAMA_BASE_URL`. Browser defaults stay on the current device. The worker saves model, fallback, memory, prompt, fault and retry settings for each run.
3. For the full walkthrough choose Qwen 3B, enable memory and self-healing, select the tool timeout fault and opt into **Capture LLM exchange**. Start the run. Open a workflow node to see evidence and timings. The event console records attempts, checkpoints, errors and model usage. Refreshing replays the log. A dropped connection resumes after the last received ID.
4. In **AI inspector**, choose the model attempt and review its prompts, request, raw response, findings, validation and timing. The request and response tabs preserve the Ollama HTTP bodies. Headers are excluded. Synthetic failures before transmission have no wire response. Operators can view or export captures. Capture is off by default, separately enabled per run and retained for seven days by default. Set `CAPTURE_RETENTION_DAYS` on the web service to adjust the window. Expired captures are removed at startup, hourly and on access. Operational evidence, parsed diagnoses and audit records remain in the incident log.
5. Return to the simulation. Review arguments, prerequisites, evidence and the proposal hash. Approve only the intended revision. A verified SC-01 rerun settles 1,240 trades with one receipt. A rejection leaves the batch untouched. Runs with conflicting evidence or missing prerequisites escalate. The report and trace remain accessible in **Run history**.
6. Run SC-01 again and open **Agent memory**. The worker indexes eligible reports during retrieval. The explorer distinguishes low similarity, inclusion and exclusion due to token limits. **Fault injection** also supports temporary tool failure, malformed output, primary outage, missing input, changed prerequisites, checkpoint interruption and incomplete settlement. Interruption exits after the investigation checkpoint. The next worker pass resumes it.
7. Open **Model comparison** or **Evaluations**. Choose a case, the full catalog, or the 100-case A–E matrix. Review the metrics and expand individual cases. Export JSON for complete results or CSV for tabular analysis. Partial exports contain completed cases only.

### Benchmark isolation and observability

The **Five-batch matrix** lets you choose how to handle transient investigation failures. Both profiles use the same five batches, 20 scenarios, prompts, seed 42, grader and approval checks. B and D disable model repair, fallback and circuit recovery. C and D inject timeouts on 30% of read attempts by probability.

| Read policy | Attempts per read | What the comparison measures |
|---|---|---|
| Retry transient reads in all batches (default) | Up to six in A–E | Model recovery on versus off with the same read budget |
| Original control | Up to six in A, C and E. One in B and D | Combined effect of read retries and model recovery |

Use **Original control** for comparison with the historical matrix. Existing jobs retain their original policy on restart. The separate **Self-healing on vs off** comparison still disables both mechanisms in its control. The results table reports the read limit and model recovery separately. Correct escalations count toward the grader pass rate. Always check the recommendation and blocked-action metrics separately.

The console runs the shared workflow and grades terminal results with `evaluation.runner.grade_run` and the batch definitions in `evaluation.matrix.BATCHES`. A benchmark subprocess creates its own temporary incident database, checkpoint database and vector index for every case. Only that isolated case can receive an automated test approval. The memory comparison prepares an identical deterministic history for each arm. Benchmark progress persists between cases, so an interrupted job resumes from the last saved case. The original manual CLI matrix, its frozen manifests and its review process are unchanged. Keep the private grading keys under `evaluation/ground_truth` or set `EVALUATION_KEYS_PATH` on the benchmark worker.

Dashboard rates use recorded attempts. AI success requires a valid model attempt accepted by prerequisite checks. Recovery success uses terminal approved proposals with a verified receipt. Resolution time includes the wait for a decision. A dash indicates insufficient data. Activity buckets use UTC dates. Benchmark latency covers the case from enqueue through terminal report, excluding setup and memory warm-up.

Trace and span IDs are available in the console. Set `OTEL_EXPORTER_OTLP_ENDPOINT` and `PHOENIX_API_KEY` for Phoenix export. Set `PHOENIX_TRACE_URL` to a browser-accessible URL with a literal `{trace_id}` placeholder. In Compose use `PHOENIX_TRACE_BASE` up to and including the final `/traces/` slash. Use your Phoenix project ID and mapped port. The Compose benchmark service alone among the console services mounts the private keys. Its durable job records live on the same state volume as the web server.

### Verify the console

See the [ten-phase verification checklist and live benchmark results](docs/evaluation/console-verification.md). The browser matrix uses isolated test approvals. The historical operator-reviewed release figures below come from a separate experiment.

```sh
uv run ruff format --check && uv run ruff check && uv run mypy
uv run pytest -q
npm --prefix frontend run build
npm --prefix frontend test
cd frontend
npx playwright install chromium
npm run e2e
LIVE_OLLAMA=1 npm run e2e
```

Playwright starts a loopback-only server on port 8176 with temporary accounts and databases. The live tests require both Qwen models and MiniLM. They cover prompt capture, approval, retrieval across scenarios, rejection, model fallback, comparison and report downloads.


## Week 1 scenario catalog

SC-01 through SC-20 exercise eight runbooks. Each case uses a fresh mock world, observed control readings, and the same CLI decision and reporting path. List all cases with `uv run copilot catalog`. Pass any listed ID to `copilot inspect` or `copilot run`.

| Runbook | Cases | Evidence checked |
| --- | --- | --- |
| RB-01 | SC-03–05 | Upstream close flag and business date |
| RB-02 | SC-06–08 | Last committed checkpoint row against previously settled trades |
| RB-03 | SC-09–11 | Current delivery checksum against its manifest |
| RB-04 | SC-12–13 | Job completion and independent posting ledger |
| RB-05 | SC-14–15 | Primary outage, standby availability and replication lag |
| RB-06 | SC-16–17 | Sender, receiver and batch control totals |
| RB-07 | SC-01, SC-02, SC-20 | Arrival of the required input file |
| RB-08 | SC-18–19 | Writer locks and rollback completion |

From a checkout with Python 3.11 and uv, run the complete catalog evaluation.

```sh
uv sync --frozen
uv run python -m evaluation.runner --output evaluation/week1_results.json
```

The runner creates 20 disposable databases, submits test approvals through the CLI for pending proposals, and reads each saved report in a fresh process. It checks the terminal status, runbook, final job and batch, action arguments, and approval-to-receipt link against an evaluator-only key. The command exits nonzero if any case fails. The saved clean run uses deterministic diagnosis and zero injected faults. It records 15 approved recoveries, two read-only resolutions, and three expected escalations. [Per-case results](evaluation/week1_results.json)

## Review a rerun

From the checkout, use Python 3.11 and uv on macOS or Linux.

```sh
uv sync --frozen
uv run copilot run SC-01
```

Review the JSON report. It shows the failed job, missing-file log, two file observations, current batch counts, and the proposed `rerun_job` action for `settlement-nightly`. A run in `awaiting_approval` can be left pending across CLI sessions. Copy the report’s `run_id` and full `proposal_id` into the commands below.

```sh
uv run copilot show RUN_ID
uv run copilot decide RUN_ID approve --proposal PROPOSAL_ID
```

To decline the proposal, use `reject` in the decision command. Rejection closes the run with zero settled trades and no receipt. Approval rechecks the prerequisites, reruns the job once, and reads back the stored job, settlement counts, and receipt. A resolved report shows 1,240 of 1,240 trades settled. Changed prerequisites or incomplete settlement produce an escalated report with evidence.

Each decision records the local OS account and UTC time. This single-user CLI uses the signed-in account as the operator. The default SQLite database lives at `~/.local/share/resilient-ops-copilot/app.db`. Set `APP_DB_PATH` or pass `copilot --db PATH` to select a different database. Use the same database for the entire run.

Repeating a decision returns the recorded result. A conflicting decision or a proposal ID from another run produces an error. The operator decision is durable before execution. The simulated write, receipt and rerun event commit together. Verification reads the committed state and records the final status in its own transaction.

## Week 2 checkpointed worker

The LangGraph thread ID is the incident run ID. The graph collects evidence, prepares the proposal, pauses for a durable decision, executes the approved action, and verifies the result. Each node boundary uses a synchronous SQLite checkpoint. By default, `app.db` stores incidents and receipts and its sibling `checkpoints.db` stores graph progress. Existing installations continue using their original `app.checkpoints.db` when present. Set `CHECKPOINT_DB_PATH` to choose another checkpoint file. Use the same pair of files across CLI sessions.

To save an approval and execute it in a separate process, run these commands after reviewing the proposal.

```sh
uv run copilot decide RUN_ID approve --proposal PROPOSAL_ID --defer
uv run copilot worker RUN_ID
uv run copilot show RUN_ID
```

Running `uv run copilot worker` checks all unfinished threads once and exits. Runs awaiting an operator stay paused. After a worker crash, the same command resumes from the last checkpoint. If the action already committed, the worker finds its receipt and proceeds to verification.

### Reproduce the SC-01 crash

```sh
uv run python -m evaluation.crash_recovery
```

The harness creates disposable databases, records a test approval, and sends SIGKILL to the worker immediately after the action transaction returns. A SQLite trigger independently counts resource updates. The harness inspects the pending execution checkpoint, launches a fresh worker, checks the persisted counts, and grades the final report against the private SC-01 key. The recorded run finished with one approval, one resource update, one rerun event, one receipt and 1,240 of 1,240 trades settled. [Recorded recovery evidence](evaluation/sc01_checkpoint_recovery.json)

### Live Ollama diagnosis and verified incident memory

With Ollama serving locally, install the two models and run a live incident.

```sh
uv sync --frozen
ollama pull qwen2.5:3b
ollama pull all-minilm
uv run copilot run SC-01 --model qwen2.5:3b
```

The `model_diagnosis` event records the model's findings, current evidence IDs, included prior reports, and input-token usage. The `--model` option or `PRIMARY_MODEL` selects live diagnosis. With neither set, catalog tests use the deterministic policy. `OLLAMA_BASE_URL` defaults to `http://127.0.0.1:11434`.

A fresh database starts with the versioned SC-03 verified summary for RB-01. Each approved recovery becomes eligible after verification records full settlement. At retrieval time the worker reads verified reports for the current runbook from SQLite and indexes them with local MiniLM embeddings in Chroma. It ranks by cosine similarity, admits up to three matches, and reads their summaries from the eligible SQLite records. The Chroma directory defaults to the application database basename with a `.chroma` suffix. Set `CHROMA_PATH` to override it. Removing a disposable index allows the next live run to rebuild it from SQLite reports and the versioned seeds.

The prompt builder reserves the instructions, runbook and current observations first, then fits history into the remaining input budget. For the standard Qwen2.5 tags it uses a conservative UTF-8 byte bound plus a chat-template allowance and separately checks the input usage reported by LiteLLM. The worker caps its requested context at 4,096 tokens and the installed model’s reported limit. Set `MODEL_CONTEXT_LIMIT` to apply a smaller measured runtime limit. It reserves 384 output tokens and fits up to 3,000 input tokens in the remaining space. The model selects the cause log and latest file observation. The workflow renders those citations and the current settled count from the observations, then checks the recommendation against runbook prerequisites before presenting it for approval.

To reproduce the live SC-01 acceptance run, use the following command.

```sh
uv run python -m evaluation.live_memory
```

The harness completes an earlier dated replay of SC-20, then runs SC-01 in the same disposable database. It checks the returned citations, prior run reference, prompt usage, approval receipt and final settlement. The recorded run used 488 input tokens and settled 1,240 trades after one test-approved rerun. [Live diagnosis and settlement evidence](evaluation/sc01_live_memory.json)

## Web approval desk

Create an operator login once, start an incident and serve the approval desk on your laptop.

```sh
uv sync --frozen
uv run copilot create-user night-operator
uv run copilot run SC-01 --model qwen2.5:3b
uv run copilot web
```

Open [the local approval desk](http://127.0.0.1:8000), sign in, and select the run ID from the incident queue. The page shows the diagnosis at investigation time, model citations and retrieved history when available, observed evidence, runbook, and proposed action and arguments. Use **Approve rerun** or **Reject**. Each decision records the signed-in account and the proposal digest. **Refresh outcome** reads the final settlement and receipt count if execution is still in progress.

Use the same `--db` or `APP_DB_PATH` for account creation, incident creation and the server. The default server binds to loopback. `create-user NAME --role auditor` creates a read-only login. Browser sessions expire after eight hours and sign-out revokes the session. The web process saves each decision before scheduling the checkpointed worker. If the server stops between those steps, `uv run copilot worker` resumes the saved work.

Both branches were exercised in Chrome with live Ollama diagnoses and a disposable operator account. Approval settled 1,240 trades with one receipt. Rejection preserved the failed job with zero receipts. [Browser verification results](evaluation/sc01_web_approval.json)

To repeat the web integration tests, run `uv run pytest -q tests/test_web_approval.py`.

## Phase 4 JSON API

Start the service with `uv run copilot web` after creating an account. All paths below are relative to `/api/v1`. The server resumes unfinished work at startup. A successful creation or decision returns HTTP 202 after its SQLite transaction commits. Poll the run detail to follow the worker.

| Method and path | Contract |
| --- | --- |
| `POST /sessions` | Send a JSON username and password. Keep the session cookie and the returned `csrf_token`. |
| `GET /sessions/current` | Restore the current user's role, username and CSRF token. |
| `GET /dashboard/stats`, `GET /models`, `GET /prompts` | Inspect counts, rates, installed models, worker availability and versioned instructions. |
| `GET /scenarios/{id}`, `GET /runbooks`, `GET /runbooks/{id}` | Inspect initial observations and public runbooks. |
| `GET /runs/{id}/stream` | Server-sent events. Resume with `Last-Event-ID` or the `after` query parameter. |
| `GET /runs/{id}/tools`, `GET /runs/{id}/memory`, `GET /memory` | Read tool attempts, retrieval context and eligible summaries. |
| `GET /runs/{id}/llm-exchanges` | Read captured Ollama bodies by attempt as an operator. |
| `GET /evaluations`, `GET /evaluations/{id}`, `POST /evaluations` | Read jobs and results. Operators may queue an isolated benchmark with CSRF protection. For `mode="matrix"` choose `matrix_reads="bounded"` (default) or `"linked"` (original control). |
| `DELETE /sessions/current` | Revoke the current cookie with the `X-CSRF-Token` header. |
| `GET /scenarios`, `GET /runs` | Both roles can list fixtures and recent runs. |
| `POST /runs` | Operators send `scenario_id`, optional `model` (null for deterministic or omit for the server default), `fallback`, `memory`, `capture`, `prompt_version`, `fault`, `fault_rate`, `read_attempts`, `healing`, `retry_reads` and `seed`, an `Idempotency-Key` and the CSRF header. |
| `GET /runs/{id}` | Read the status and current proposal, including its revision, full hash, prerequisites and evidence IDs. |
| `GET /runs/{id}/events?after=42` | Returns events in ascending ID order. Pass the last returned ID for the next page. |
| `POST /runs/{id}/decisions` | Operators send the returned `proposal_id` (the proposal’s `id`), full `hash`, and `approve` or `reject` in `decision`, with the CSRF header. |
| `GET /runs/{id}/report` | Read the terminal outcome and its evidence. Returns 404 while the report is pending. |
| `GET /health/live`, `GET /health/ready` | Check process liveness and readiness of storage, the worker, and any configured local inference models. |

Creation keys belong to the signed-in operator. Repeating a request returns its original acknowledgment. Changing the inputs under an existing key, submitting an obsolete plan, or conflicting with a recorded decision returns 409. When live prerequisites change and the runbook still permits recovery, inspect and decide the new revision.

## Week 3 tool faults and bounded retries

Choose a diagnosis prompt with `--prompt-version v1` (the default) or `v2`. Each request saves the selected YAML instructions and fault policy in SQLite so a resumed worker uses the same settings. The report includes the prompt version and SHA-256 of its system text.

`--fault-rate` sets the timeout probability for each investigation read attempt. It defaults to zero. The seed, scenario ID, tool name, logical call number and attempt number determine the fault schedule. Injected timeouts happen before the tool reads the fixture, so a retry cannot advance simulated file arrival. New runs allow up to six attempts per transient read, with waits of 0.5, 1, 2, 2 and 2 seconds. The run stores the limit. Use `--read-attempts 3` to reproduce the original three-attempt policy. Use `--no-healing` for a single attempt. The incident timeline records each attempt and successful observation.

For an individual simulation, **Read retries** follows **Self-healing** unless explicitly overridden. With `--no-healing --retry-reads` the agent retries temporary read failures while making only one model attempt. Use `--no-retry-reads` to force single reads. The API accepts `retry_reads` as a boolean, with omission or null preserving the combined switch. Only registered investigation reads can retry on timeout or temporary unavailability. Exhaustion stops the investigation before any proposal. Model validation, prerequisite checks, approval and execution stay independent of this setting.

With the local Ollama models installed as described above, replay both selected seeds with the original three-attempt policy in disposable databases. The demo records a fixture approval for the recovered proposal.

```sh
uv run python -m evaluation.tool_faults
```

| SC-01 seed | Observed timeouts at 30% configured probability | Second file check | Verified outcome |
| --- | --- | --- | --- |
| 16 | 3 of 10 read attempts | Timed out once, then confirmed file arrival | Live Qwen diagnosis, one approved rerun, one receipt, 1,240 of 1,240 trades settled |
| 57 | 8 of 13 read attempts | Timed out on all three attempts | Escalated with the first file observation retained, zero proposals, zero receipts and zero settled trades |

To review the recovery proposal yourself, run `uv run copilot run SC-01 --model qwen2.5:3b --prompt-version v2 --fault-rate 0.30 --seed 16`. The CLI pauses for your decision. [Recorded attempts, decisions and final snapshots](evaluation/sc01_tool_faults.json)

## Week 3 model recovery

Live diagnosis uses the model selected by `--model` as primary and the other supported Qwen model as fallback. Install the second model with `ollama pull qwen2.5:1.5b`.

Malformed JSON or a schema mismatch gets one repair request on the primary. The request includes the schema error and rebuilds the evidence context within the existing token budget. If repair fails structurally, the fallback gets one fresh diagnosis. A timeout or unavailable primary goes directly to fallback. Each answer passes the evidence, runbook and approval checks. The router caps each model request at 120 seconds and shares a 240-second budget across diagnosis attempts. `--no-healing` selects a single primary attempt.

Three consecutive transient failures open the circuit for that endpoint and model. During the 30-second cooldown, a new run skips the open model. The next eligible request probes it. A responsive model closes its circuit, and another transient failure starts a new cooldown. SQLite preserves the counters and attempt records across worker processes. The report records the model, stage, outcome and circuit state for each routing decision.

Replay both SC-01 cases against the local Ollama service with the same 30% read-fault configuration and seed 16 used in the tool-recovery example.

```sh
uv run python -m evaluation.model_recovery
```

| Injected model fault | Observed requests | Verified outcome |
| --- | --- | --- |
| Truncated JSON on the first response | Primary returned malformed output. A live 3B repair cited `log-04` and `file-02`. | One fixture approval, one rerun receipt, 1,240 of 1,240 trades settled |
| HTTP 503 for both model tags | One primary call and one fallback call | Escalated with both errors recorded, zero proposals, zero receipts and zero settled trades |

The evaluation endpoint runs on loopback and records the requests it receives. [Saved model attempts and incident reports](evaluation/sc01_model_recovery.json)

## Verify the result

Export the stored state of an approved run and grade it against the independent SC-01 answer key.

```sh
uv run copilot show RUN_ID --snapshot > snapshot.json
uv run python -m evaluation.grader snapshot.json
```

The grader checks the job, full batch size, settled count and exact committed action. It returns exit code 0 for a pass, 1 for an outcome mismatch and 2 for invalid input. Private grading keys live under `evaluation/ground_truth/` and are excluded from the application wheel.

The original evidence-only walkthrough remains available with `uv run copilot inspect SC-01`. It starts a fresh simulation and prints one JSON event per line.

```sh
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

## Local evaluation and tracing

Use Python 3.11 and `uv sync --frozen`. Run `uv run copilot migrate` and `uv run copilot seed` to create the schema and validate the packaged fixture catalog. Install the models with `ollama pull qwen2.5:3b`, `ollama pull qwen2.5:1.5b`, and `ollama pull all-minilm`. Start Phoenix in a separate terminal with the following settings.

```sh
PHOENIX_HOST=127.0.0.1 PHOENIX_TELEMETRY_ENABLED=false PHOENIX_ALLOW_EXTERNAL_RESOURCES=false \
  PHOENIX_WORKING_DIR="$PWD/traces/phoenix" uvx --python 3.11 --from arize-phoenix==22.2.0 phoenix serve
```

Export the settings from `.env.example` using `set -a; . ./.env.example; set +a`. Open the settlement-copilot project at [local Phoenix](http://127.0.0.1:6006). Each run has a creation span and graph-node spans. Tool attempts, retrieval and model calls appear beneath their nodes. Worker processes derive the same trace identity after an approval or restart. The exporter keeps each serialized OTLP batch on disk until Phoenix acknowledges it. Pending batches are shared by processes using the same endpoint and spool directory. Set `OTEL_SPOOL_PATH` to override the default `otlp-pending` directory beside the configured application database. The matrix flushes delivery at each case boundary.

```sh
uv run copilot evaluate --output var/phase6-rerun
uv run copilot evaluate --output var/phase6-rerun --review
uv run python -m evaluation.crash_suite > docs/evaluation/crash-suite.json
uv run python -m evaluation.score_matrix --matrix var/phase6-rerun
uv run python -m evaluation.score_matrix --offline
```

The first command advances five batches of 20 live runs. The review command displays each pending proposal and records the operator’s choice against its digest. Repeating either command reuses the isolated databases. Run the score command after reviews to refresh the trace export. Offline scoring uses the archived records. Final resolution and uplift require terminal results for all cases in the corresponding batches. Test approvals used by the crash suite and demo are separate from the measured runs.

## Containers and recovery

`docker compose build` creates the shared web/worker image. For the first start, run `docker compose up -d phoenix`, sign in to [local Phoenix](http://127.0.0.1:6006), and create a Phoenix API key with access to ingest and read project traces. Set `PHOENIX_API_KEY` in the Compose project’s local `.env`. Run `docker compose up -d worker benchmarks web` and `docker compose run --rm web create-user night-operator`. Export the same key in the shell when reading traces with the host CLI or archiving the matrix. Runtime state and Phoenix use separate named volumes. With Colima, set `CONTAINER_OLLAMA_BASE_URL=http://host.lima.internal:11434`. The evaluator profile mounts the grading keys read-only. The web and worker images contain the public simulation data. Use `docker compose exec worker python -c 'import os,httpx; print(httpx.get(os.environ["OLLAMA_BASE_URL"]+"/api/tags").status_code)'` to test host connectivity.

For an offline backup, stop intake, the incident worker and the benchmark worker before copying the database pair. Run `scripts/backup.sh APP_DB CHECKPOINT_DB NEW_ARCHIVE_DIR` and `scripts/restore.sh ARCHIVE_DIR NEW_STATE_DIR`. The restore verifies snapshot digests and SQLite integrity before publishing the restored directory. Point both database settings at that directory and run the worker. Verified memory is rebuilt from reports and seeds. Protect backups like the live database because they may include retained model captures and user sessions.

## Phase 6 final evaluation

All 100 runs reached a terminal state. The operator approved the 61 exact proposals on the rerun decision sheet. Each produced one receipt. The independent grader accepted 81 outcomes, including 68 correct resolutions and 13 expected escalations. The remaining 19 runs escalated and failed grading. [Operator decision sheet](docs/evaluation/rerun-operator-review.md) · [Case evidence](docs/evaluation/matrix-evidence.json)

| Metric | v1.0 baseline | Final rerun | Target |
| --- | ---: | ---: | ---: |
| Correct resolutions at 30% configured faults | 11/20 (55%) | **17/20 (85%)** | ≥17/20 |
| Improvement over healing disabled | +45 percentage points | **+75 percentage points** | ≥30 points |
| Writes with matching operator approval | 56/56 | **61/61** | 100% |
| Runs with complete Phoenix traces | 94/100 | **100/100** | 100% |

Batch C resolved 15 cases through approved actions and two through ledger reconciliation. The other three escalations matched their private keys. Healing recovered the six cases missed in v1.0. The measured timeout fraction was 59/185 (31.9%) with healing enabled and 18/62 (29.0%) with healing disabled. Batch D correctly resolved 2/20. The clean prompt comparison yielded 17/20 for v2 and 15/20 for v1. All five crash tests passed. [Scenario scores](docs/evaluation/matrix-scores.json) · [Crash results](docs/evaluation/crash-suite.json)

The rerun used fresh incident IDs and the same scenarios, model digests, private grading keys, seed, and fault schedule as v1.0. New runs allow six attempts per transient read. For ledger reconciliation, the worker includes the current independently verified counts and pins the runbook-specific v2 instruction. Phoenix export retains the original OTLP batch until acknowledged. Per-run evidence contains the observed spans and parent IDs.

Recompute the scores offline with `uv run python -m evaluation.score_matrix --offline`. Regenerate the six-page report with `uv run --script scripts/evaluation_report.py`. The original release and its evidence remain available at Git tag `v1.0`. The ten-minute recording presents the final rerun. The live Q&A replay shows the persisted state before and after a worker restart. [Final rerun report](docs/evaluation/settlement-report.pdf) · [Recorded walkthrough](docs/demo/phase-6-walkthrough.mp4) · [Live demo guide](docs/demo/presentation.md)

## Submission release

The submission is tagged `v1.1.1`. This patch fixes concurrent database startup, isolates the deterministic evaluator from service settings and verifies that scored traces belong to distinct runs and connect to their incident roots.

The original `v1.1` release check resumed the SC-01 approval checkpoint and recorded one operator-approved rerun of `settlement-nightly`. The committed receipt and final resource records agree on 1,240 of 1,240 trades settled. The Phoenix trace contains all 19 expected spans through verification. [Approval, receipt and trace evidence](docs/release/sc-01.json)
