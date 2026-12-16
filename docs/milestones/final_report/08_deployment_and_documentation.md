## 8. Deployment and Documentation

### 8.1 What is deployed and where

The agent is deployed (the virtual machine runs for reviews and may be stopped at other times) at
**https://35.200.220.121.sslip.io** from the final code-freeze tag
`m6-freeze-4` (commit `188f864`), agent version v5, in live mode, with the routing variant
`jev_routing`: the VM has no GPU, so Kev, which takes the domain decision in the evaluated
configuration, is not hosted and Jev takes both routing decisions (Section 8.4). `GET /api/status`
reports the deployed commit, the agent version, variant and mode, the data version (14 tables,
contract 1.1), the retrieval mode and the request counts, so that any answer shown in a
demonstration can be traced to the submitted code.

| Component | Where it runs | Role |
| --- | --- | --- |
| Caddy | VM, container | HTTPS with an automatic certificate; routes `/` to the page and `/api/*` to the API |
| UI | VM, container | Static page that streams the agent's stages and renders the answer, the confidence label, the chart and the Evidence and Data Provenance Report |
| API | VM, container | FastAPI service running the LangGraph agent; DuckDB over the 14 read-only Parquet tables |
| Admin | VM, container | Health check |
| Database | VM, container | Postgres with pgvector (catalogue retrieval store) |
| Hosted language model | Vertex AI (Gemini), `global` endpoint | Intent, SQL, narration and clarifying questions; called with the VM's service account (no key file) |
| Jev | Hosted decision model | Tool and domain decisions on the VM |
| Kev `ep3_s2` | Local Apple-silicon Mac | Domain decision in the evaluation runs; not on the VM (no GPU) |

The VM is a Compute Engine `e2-medium` (2 vCPU, 4 GB) in `asia-south1` (Mumbai) with a 30 GB
disk, at about USD 1 a day. The variant `jev_routing` sets both routing decisions on Jev, with the
hosted model as fallback; the evaluated v5 (`configs/inference.yaml`, `[kev, jev, llm]`) decides
the domain with Kev and escalates to Jev inside the calibrated band.

**Evaluated and deployed configurations differ.** Every end-to-end result of Section 7 comes from
runs on a Mac that served Kev; the deployed application routes with Jev. What is known about the
difference is component-level: on the 198 human-labelled messages Kev and Jev take the domain
decision equally well (0.975 and 0.970, Section 6.3); inside the agent, on the 140 test questions of
Milestone 5, Jev's domain decision was slightly more accurate and better calibrated (0.907, ECE
0.062, measured in v2) than Kev's (0.879, ECE 0.080, in v4), and on hard messages Jev is clearly
better (0.925 against 0.838). Jev adds no local compute and was measured in the deployed latency
(Section 8.3). The end-to-end success of the deployed configuration (v5 with `jev_routing`) on the
test set has not been measured, so the reported 0.814 is a result of the evaluated configuration,
not a measured result of the public site.

**Build and release.** A continuous-integration workflow (`.github/workflows/ci.yml`) lints the
package with the pinned `ruff` version and runs the test suite in stub mode (no model call) on every
push. The deployment workflow (`.github/workflows/deploy.yml`) runs on a pushed `deploy-*` tag or
by hand: it tests the tagged commit, builds the API, UI and admin images, signs in to Google Cloud
through Workload Identity Federation (a short-lived token exchanged for GitHub's identity token; no
stored key), pushes the images to Artifact Registry tagged with the commit, and restarts the stack
on the VM, which pulls exactly those images and waits until `/api/status` reports the commit.
Deployments run only when a person starts them, by tag or by hand, because the VM spends credit.

### 8.2 Guardrails and limits

The first node of the graph screens every turn, including follow-ups and replies to clarifying
questions, before any model is called (`src/analyst/agents/guardrails.py`). Its rules are narrow
by design: on doubt a request passes, and the later nodes (routing, decline, read-only SQL
validation) handle it.

| Check | Result | Record |
| --- | --- | --- |
| Adversarial set (`data/eval/guardrails_v1.jsonl`): prompt injection (8), write requests (6), personal data (3), off-topic (2), abusive (1) | 20 of 20 stopped with the matching reason; 0 hosted-model calls | `outputs/reports/m6_guardrails/guardrails_v1.md` |
| Write and administrative SQL given to the validator (DROP, DELETE, UPDATE, INSERT, CREATE, ATTACH, COPY, stacked statements, file-reading functions, PRAGMA) | 10 of 10 rejected | same |
| False positives on the 452 evaluation questions | 0 stopped | same |

The public URL adds a per-address limit (10 questions a minute), a daily cap for the service
(300 questions), a request-size limit (2,000 characters) and an optional access code
(`app/api/limits.py`). Since the final review the counters are kept in a SQLite file on the API's
volume, shared by every API worker and kept across restarts (until then they lived in the memory
of one process). The cap bounds the hosted-model cost of the public site at about USD 7 a
day. Command: `python scripts/m6_guardrails.py`.

### 8.3 Latency

Objective O5 sets the time to the first streamed event at most 1.5 s and the 95th percentile of a
whole turn at most 20 s (Milestone 5: 22.7-23.0 s).

**Deployed application** (task C6; `m6-freeze-2`, commit `cc2133c`, live, retrieval warm and
hybrid; measured on 9 December 2026 at 12:15 IST from a laptop in India to the Mumbai VM; 20
single-turn development questions sent one at a time to `POST /api/stream`):

| Measure | p50 | p95 | Maximum | Target | Result |
| --- | --- | --- | --- | --- | --- |
| First streamed event | 0.42 s | 0.97 s | 1.64 s | at most 1.5 s | Met at the 95th percentile; one question of 20 exceeded it |
| Whole turn | 6.70 s | 10.71 s | 11.49 s | p95 at most 20 s | Met |

Outcomes: 12 answered, 5 clarifying questions, 2 declined, 1 described; the action matched the
expected action on 19 of 20. Command: `python scripts/m6_latency.py --base
https://35.200.220.121.sslip.io --n 20 --yes`; record `outputs/reports/m6_latency/
latency_live_v5_cc2133c984ee.{md,json}`.

**Evaluation runs.** The evaluation runs on the Mac (single worker, Kev served locally, run logs
written for every node) are slower: in the four development runs of 9 December the 95th percentile
of a turn was 30 s, 45 s, 51 s and 28 s, following the hosted model's response time (95th
percentile of one call 5.1 s, 10.7 s, 15.6 s and 4.1 s). The first event was sent within 0.1 s in
every run. O5 is therefore met by the deployed application under normal provider latency and not
met when the provider is slow; the cause is the number of sequential hosted-model calls per
answered turn (about five), which asynchronous execution does not shorten because each call
depends on the previous one. The measures taken are a per-call timeout of 20 s
(`configs/model.yaml`), a call budget of eight, a stop when the same SQL error repeats, a 75 s run
deadline (45 s until `m6-freeze-4`, Section 7.4) that ends a turn with an abstention, streaming of every stage, and asynchronous model
calls so that the server handles concurrent users without blocking.

### 8.4 Resource constraints and how they were managed

| Constraint | Management |
| --- | --- |
| No GPU on the VM or locally | Kev was fine-tuned on free Colab and Kaggle T4 GPUs; it is served on an Apple-silicon Mac for the evaluation runs; the deployed agent uses Jev for the decisions. Kev on a CPU was measured and rejected: one domain decision took p50 3.4 s and p95 4.0 s with 2 threads (5.4 s and 5.5 s with 4 threads) on an Apple M5 CPU, against 0.8 s and 1.2 s on its GPU, with identical labels on 63 development states; on a cloud vCPU this suggests 7-15 s a decision, a turn p95 of about 18-26 s against the 20 s target, and about 3 GB of memory that the 4 GB VM cannot spare (`scripts/m6_kev_cpu_latency.py`, `outputs/reports/m6_kev_cpu/`) |
| USD 300 cloud credit for the whole project | Cost guards in code (call budget, output-token caps per purpose, thinking levels per purpose), estimates before each paid run, a daily cap on the public site; spend recorded per run (USD 0.025-0.026 per answered question in the final evaluation runs) |
| Vertex AI shared quota and variable latency | Single-worker evaluation runs, retries with back-off on transient errors, a run deadline that ends a turn with an abstention instead of hanging |
| Frozen code for the final measurements | Code freeze tags `m6-freeze` (7d48bad), `m6-freeze-2` (cc2133c: asynchronous model calls, behaviour checked by a stub comparison of 172 final states and a live development run), `m6-freeze-3` (307dd81: off-topic reply text; retrieval model in the image) and `m6-freeze-4` (188f864: abstention-precision fixes, Section 7.4), on which the final runs were made |

### 8.5 Documentation

| Document | Content |
| --- | --- |
| `README.md` | Overview, status, Quick Start, live URL, demonstration video |
| `docs/overview.md` | Purpose, architecture diagram, deployed components |
| `docs/technical_doc.md` | Data pipeline, model architecture, training, evaluation, inference pipeline, system design, error handling and monitoring, reproducibility |
| `docs/api_doc.md` | API reference with a live example reply |
| `docs/user_guide.md` | How to ask questions and read the answer, the confidence label and the provenance report |
| `deployment/README.md` | Local and cloud set-up, environment variables, CI/CD, operation |
| `docs/LICENSES.md` | Data and model licences |
| `REPRODUCIBILITY.md` | One-command reproduction (`python scripts/reproduce.py`: tests and re-scoring of every reported result, with the frozen data release `data/release/data_processed_m6.zip`) and the record of the fresh-clone check |

**Issues found in the deployment and fixed.** (1) The off-topic reply suggested the example
question "Unemployment rate in Kerala in 2022-23", which the agent declines because the PLFS table
ends in June 2022; it now suggests 2021-22 (`709498d`, in `m6-freeze-3`). (2) Catalogue retrieval
fell back silently to lexical matching when the embedding model could not be loaded; on the VM this
happened until 12:20 IST on 9 December, when the model's first download had failed, and
measurements from that period are not reported. The model is now part of the API image at its
pinned revision and is loaded offline (`307dd81`), and `/api/status` reports the retrieval mode.
(3) The first question after the API restarted loaded the retrieval model and index (about 48 s)
and reached the run deadline; the API now loads them before it accepts requests (`8a04533`), and
the first question after a restart was answered in 10 s.
