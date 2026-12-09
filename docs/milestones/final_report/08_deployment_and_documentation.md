## 8. Deployment and Documentation

### 8.1 What is deployed and where

The agent is deployed at **https://35.200.220.121.sslip.io** from the code-freeze tag `m6-freeze`
(commit `7d48bad`), agent version v5, in live mode. `GET /api/status` reports the deployed commit,
the agent version and mode, the data version (14 tables, contract 1.1) and the request counts, so
that any answer shown in a demonstration can be traced to the submitted code.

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
disk, at about USD 1 a day. On the VM the domain decision falls back from Kev to Jev, as the
inference configuration's decision chain provides (`configs/inference.yaml`, v5:
`[kev, jev, llm]`); the evaluation results report Kev inside the agent from the runs on the Mac.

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
(`app/api/limits.py`). The cap bounds the hosted-model cost of the public site at about USD 7 a
day. Command: `python scripts/m6_guardrails.py`.

### 8.3 Latency

Objective O5 sets the time to the first streamed event at most 1.5 s and the 95th percentile of a
whole turn at most 20 s.

[FILL: C6 latency table from `scripts/m6_latency.py` against the deployed site (20 single-turn
development questions): first event p50 and p95, whole turn p50 and p95, outcome counts; record in
`outputs/reports/m6_latency/`.]

In the development runs on the Mac (132 items), the 95th percentile of a turn was 30 s, 45 s and
51 s in three runs on 9 December; the 95th percentile of a single hosted-model call rose from 5.1 s
to 15.6 s between the first and the third run, and 11 turns of the third run reached the 45 s run
deadline. The p95 target is therefore **not met**. The first event is sent within 0.1 s, as the
stages stream from the first node. The main cause is the number of sequential hosted-model calls
per answered turn (about five) combined with the provider's variable response time; the measures
taken are a per-call timeout of 20 s (`configs/model.yaml`), a call budget of eight, a stop when the same SQL error repeats, and
streaming, so that the user sees progress at once.

### 8.4 Resource constraints and how they were managed

| Constraint | Management |
| --- | --- |
| No GPU on the VM or locally | Kev was fine-tuned on free Colab and Kaggle T4 GPUs; it is served on an Apple-silicon Mac for the evaluation runs; the deployed agent uses Jev for the decisions |
| USD 300 cloud credit for the whole project | Cost guards in code (call budget, output-token caps per purpose, thinking levels per purpose), estimates before each paid run, a daily cap on the public site; spend recorded per run (about USD 0.02 per answered question) |
| Vertex AI shared quota and variable latency | Single-worker evaluation runs, retries with back-off on transient errors, a run deadline that ends a turn with an abstention instead of hanging |
| Frozen code for the final measurements | Code freeze tag `m6-freeze`; after it only documentation and deployment configuration changed |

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

**Known issue.** The off-topic reply suggests the example question "Unemployment rate in Kerala in
2022-23", which the agent declines because the PLFS table ends in June 2022. The text is in
`src/analyst/agents/templates.py`; it was found after the code freeze and is left unchanged so that
the deployed code is the measured code.
