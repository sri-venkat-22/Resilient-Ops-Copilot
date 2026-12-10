# Ten-minute demonstration and discussion

The v1.0 recorded walkthrough follows SC-01 from the alert to an approved receipt, plays the fault and crash replay, explains the two original target misses, and closes with prepared questions. For a live session, use the rerun scores of 17/20 with healing and 2/20 without healing, all 61 writes approved and 100/100 complete terminal traces. [Ten-minute recording](phase-6-walkthrough.mp4)

| Recording time | Chapter |
|---|---|
| 0:00 | SC-01 alert and file observations |
| 1:00 | Phoenix trace and measured run identifiers |
| 2:00 | Approval desk, proposal digest and receipt |
| 3:00 | Five batches and paired comparisons |
| 4:00 | Fault and crash replay |
| 5:00 | Final resolution and grading results |
| 6:00 | Failed recoveries and missing spans |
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
