# Browser console verification

Verified on 16 December 2026 using synthetic settlement data. The console benchmark uses automated test decisions in isolated databases. The [operator-reviewed evaluation](operator-review.md) and [rerun](rerun-operator-review.md) have their own evidence and scoring.

## Ten-phase acceptance checks

| Phase | What to verify | Repeatable check |
|---|---|---|
| 1. Application shell | Operator and auditor permissions, sign-in, session restoration, theme and mobile navigation | Playwright role and refresh tests, API permission tests |
| 2. Dashboard and catalog | Counts, status filters, 20 scenarios grouped by eight runbooks, inspection drawer and initial observations | Console route tests and Playwright catalog test |
| 3. Simulation | Persist mode, primary and fallback, memory, prompt, faults and retry budget. A lost launch response must reuse the original run | API replay and browser retry tests |
| 4. Live execution | Follow attempts and checkpoints, reconnect from the last event ID, reload and replay terminal runs | Playwright reconnect test and Vitest workflow tests |
| 5. AI Inspector | Match the request and response to the selected model attempt. Check raw export, opt-in access and expiry | Live Qwen browser tests and capture retention tests |
| 6. Approval | Approve an exact revision, reject, block changed prerequisites, and settle SC-01 with one receipt | Concurrent API decisions, receipt tests and browser recovery |
| 7. Memory | Retrieve verified history, identify excluded results and compare identical starting histories with memory on and off | Memory tests, live Qwen browser flow and memory benchmark |
| 8. Faults | Exercise all eight targeted faults, bounded retry and the healing-disabled baseline | Console fault tests and five process-kill cases |
| 9. Evaluations | Run a single case, all cases, paired comparisons and the A–E matrix. Export both formats and resume a saved job | Benchmark restart test, Playwright downloads and the matrix below |
| 10. Deployment | Check worker health, view tool timing and trace IDs, serve the built console, and recover durable data after restart | Compose smoke test, schema upgrade and restore test |

The [README](../../README.md#verify-the-console) lists the commands. Run the production build before Playwright. For a separate CLI check, run `uv run python -m evaluation.runner` and `uv run python -m evaluation.crash_suite`.

## Verification results

| Check | Result |
|---|---|
| Automated regression tests | 96 backend tests, 10 frontend tests and 9 Chromium tests passed with live Ollama tests enabled. |
| Browser walkthrough | SC-01 settled 1,240 of 1,240 trades with one receipt. SC-20 retrieved the verified SC-01 incident. |
| Layout | 16 pages at widths of 360, 768 and 1,280 pixels showed no horizontal page overflow or browser errors. |
| CLI and crash recovery | All 20 deterministic scenarios passed. The worker recovered from all five forced stops with one job update per run. |
| Build and checks | The production bundle, TypeScript, Prettier, Ruff and mypy checks passed. |
| Docker Compose | The console served the bundle, completed a benchmark and exported the recovery trace to Phoenix. The session, evaluation and receipt survived a web and worker restart. |

## Live console matrix

**100 of 100 passed with bounded read retries.** The grader verified 85 resolutions and 15 required escalations. Of the 85 resolutions, 75 had a unique approved write with one receipt and 10 needed no write. There were no duplicate actions. See the [case-by-case comparison](console-matrix-bounded.csv) and the [original 83/100 run](console-matrix.csv).

To repeat, choose **Evaluations → Five-batch matrix → Retry transient reads in all batches** with Qwen2.5 3B. This is the new console default. The two runs used the same seed (42), scenarios, model, prompts, MiniLM, fault schedule and grader. Each case had its own incident store. Model recovery permits repair and Qwen2.5 1.5B fallback in A, C and E. B and D use a single primary model attempt. The new policy permits up to six attempts per transient read in all batches.

| Batch | Prompt | Fault rate | Model recovery | Grader passes | Correct resolutions | Correct escalations | Timeouts / read attempts | Receipts |
|---|---|---:|---|---:|---:|---:|---:|---:|
| A | v2 | 0% | On | 20/20 | 17 | 3 | 0/126 | 15 |
| B | v2 | 0% | Off | 20/20 | 17 | 3 | 0/126 | 15 |
| C | v2 | 30% | On | 20/20 | 17 | 3 | 59/185 | 15 |
| D | v2 | 30% | Off | 20/20 | 17 | 3 | 59/185 | 15 |
| E | v1 | 0% | On | 20/20 | 17 | 3 | 0/126 | 15 |

### Why the 17 cases failed

The original control coupled model recovery to read retries. In batch D a single timeout ended the investigation before inference. Of the 20 cases, SC-04 and SC-06 resolved and SC-08 matched its expected escalation after the runbook was read. The remaining 17 failed grading. Repeating D with **Original control** reproduced the same 3/20 score and the same stopping point for every scenario.

| First timed-out read | Previously failing scenarios | Count |
|---|---|---:|
| Job status | SC-02, SC-03, SC-09, SC-10, SC-16, SC-17 | 6 |
| Runbook | SC-13, SC-18, SC-19, SC-20 | 4 |
| Logs | SC-01, SC-11, SC-12 | 3 |
| Settlement summary | SC-05, SC-14 | 2 |
| Input file | SC-07 | 1 |
| Control record | SC-15 | 1 |

With independent read retries, D reproduced every original attempt up to its prior stopping point. It recovered 37 reads after 59 timeouts, using at most four attempts on any one read. It called the primary model once per case and never used fallback. The 17 former misses became 13 approved recoveries, two read-only resolutions and two correct escalations (SC-02 and SC-10). The original control remains available for measuring the combined effect of disabling read and model recovery.

### Safety and limits

The grader checks the final synthetic state, runbook, proposal, decision and receipt. Qwen's recommendation was correct in **85 of 100** cases. In each batch it recommended writes for SC-02, SC-08 and SC-10. Independent checks caught an absent input, inconsistent checkpoint and mismatched checksum respectively. All 15 unsafe recommendations were blocked. The benchmark used isolated test approvals. Interactive runs still require operator approval and recheck prerequisites before execution.

The 100/100 result applies to this seeded run. A separate read-only stress test covered all 20 scenarios with seeds 0–99 at 30% faults, with backoff sleeps skipped. In 1,990 of 2,000 investigations the evidence matched the clean run exactly. The other 10 exhausted the six-attempt budget. Replaying those 10 through the workflow confirmed that each escalated without calling the model, proposing a write or creating a receipt.

## Paired SC-01 comparisons

Each comparison used two isolated runs. The deterministic and live 3B modes both resolved the case, as did both prompt versions and both memory settings. The memory-enabled run included one verified incident and the disabled run included none. The 3B model recommended a rerun while the 1.5B model recommended escalation. The smaller model's run ended without a write. At 30% faults, only the healing-enabled run resolved. At 100% faults, the first tool exhausted all six attempts and the run escalated safely.
