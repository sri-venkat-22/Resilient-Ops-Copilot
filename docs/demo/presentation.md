# Ten-minute demonstration and discussion

The ten-minute recording follows SC-01 from alert to receipt and shows the final rerun. Healing recovered 17/20 cases under faults, versus 2/20 with healing disabled. All 61 writes had matching approvals and all 100 terminal traces were complete. The fault-demo clip at 4:00 uses the three-attempt v1.0 policy. [Ten-minute recording](phase-6-walkthrough.mp4)

| Recording time | Chapter |
|---|---|
| 0:00 | SC-01 alert and file observations |
| 1:00 | Phoenix trace and measured run identifiers |
| 2:00 | Approval desk, proposal digest and receipt |
| 3:00 | Five batches and paired comparisons |
| 4:00 | Fault and crash replay |
| 5:00 | Final resolution and grading results |
| 6:00 | Six additional recoveries and complete trace coverage |
| 7:00 | Decision rights and restore evidence |
| 8:00 | Prepared Q&A on replay and stale proposals |
| 9:00 | Prepared Q&A on grading and offline recomputation |

## Live session

| Time | Operator action | What to show |
|---|---|---|
| 0:00–1:00 | Open the incident catalog and select SC-01. | Identify the delayed exchange file, failed job and 1,240 pending trades. |
| 1:00–2:30 | Follow the clean incident in Phoenix. Expand the investigation and diagnosis nodes. | Find the two file observations, the local model attempt and token usage. Match the trace ID to the evaluation record. |
| 2:30–4:00 | Open the approval desk with a disposable operator account. Inspect evidence and the complete digest before deciding the demo run. | The receipt and final report record the decision. A repeated submission preserves one write. |
| 4:00–5:30 | Play recovery.mp4. | Compare seeds 16 and 57 at 30% configured faults. Pause at the killed worker and identify what committed before the checkpoint. |
| 5:30–7:00 | Open matrix-scores.json beside the frozen manifest. | Compare A with E for prompt changes and C with D for the healing uplift. Explain the difference between a correctly escalated case and a resolved case. |
| 7:00–8:00 | Open the inventory and regulatory mapping. | Identify the model boundary, operator accountability and evidence kept for an audit. |
| 8:00–10:00 | Take questions. | Demonstrate receipt replay, a rejected proposal, or an independent score recomputation in response to the audience. |

## Questions the evidence can answer

**Why does replay check the receipt first?** A successful write changes the job state. Rechecking the old prerequisites first could incorrectly escalate a committed recovery.

**Does a 30% setting guarantee exactly three failures in ten attempts?** Each logical tool attempt gets a reproducible sample. The measured fraction varies with the case, seed and retry budget.

**Can memory authorize a write?** The model sees verified summaries and current observations. The executor reads the current decision, plan digest and live prerequisites from SQLite.

## Live Q&A replay

**What happened after a worker crash?** In a fresh SC-01 demonstration, the harness killed the worker after it committed the approved job update and before the graph saved its execution checkpoint. A new worker saw the receipt, verified all 1,240 settled trades and closed the run. A database trigger counted exactly one job update across both processes. The successful replay used a 120-second subprocess timeout after the first attempt reached the 30-second limit. [Observed before-and-after state](live-crash-replay.json)

## Live walkthrough evidence · 10 December 2026

The audience followed a fresh SC-01 investigation using prompt v2, seed 16 and 30% configured read faults. Three of ten read attempts timed out. The retry of the second file check observed the arrival of the missing file. At the review checkpoint the job was failed with 0/1,240 settled. Backing up and restoring the database pair preserved the same run ID and approval checkpoint. A separate run with healing disabled stopped on its first log-read timeout with zero receipts. [Live investigation trace](http://127.0.0.1:6006/projects/UHJvamVjdDoy/traces/b2745d980666a80706584a2788d32b67)

For execution and verification, the presenter restored an isolated copy of the already approved batch C / SC-03 run and replayed its exact proposal. The executor returned the existing receipt for 630/630 settled. SQLite held one decision, one receipt and 26 events before and after replay. A new trigger counted zero additional job updates. [Measured SC-03 trace](http://127.0.0.1:6006/projects/UHJvamVjdDoy/traces/3c93e572c96921e8ac5e93cfc0fbb667)

The live readback from Phoenix reproduced all 100 terminal scores and 1,372 spans. An in-memory copy of the successful SC-01 report with only 1,239 settled trades failed the private grading key. The measured archive and decision sheet contain the original 100 runs. [Final scores](../evaluation/matrix-scores.json) · [Evaluation evidence](../evaluation/matrix-evidence.json)
