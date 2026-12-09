# AI system inventory

| Field | Resilient Ops Copilot |
|---|---|
| Purpose and environment | Investigate incidents and propose recovery in a laptop-hosted synthetic settlement environment for the fictional Drona FinServ. |
| Accountable functions | Core developers maintain the worker and model routing. The testing lead maintains the independent grader. The operator reviews the cited evidence and decides each write. Auditors have read access. |
| Model boundary | Local Ollama serves Qwen2.5 3B, Qwen2.5 1.5B fallback and MiniLM embeddings. Model digests, source hashes, prompt version and experiment seed are frozen in the evaluation manifest. |
| Data | Versioned public fixtures, runbooks, observed job and file state, bounded logs, and up to three verified prior summaries. The evaluator reads the private answer keys after an incident reaches a terminal outcome. |
| Decision rights | The model recommends a registered action or escalation. Code validates evidence IDs, the runbook and live prerequisites. The operator approves a specific revision and digest. |
| Main failure modes | Stale evidence, invalid diagnosis, provider failure, partial settlement and replay after a worker crash. Changed prerequisites require a new decision or escalation. |
| Audit evidence | SQLite contains proposal, decision, receipt, event and outcome records. Phoenix joins worker and model spans using a run-specific trace ID. The crash suite independently counts durable resource updates. |
| Change control | Regrade matched batches after changing a prompt, policy or model. Retain the manifest, decision records, trace export and scenario results with the release evidence. |
| Operating scope | Simulation data and local tools only. Introducing real customer data, production connectivity or external settlement writes requires separate design and governance review. |
