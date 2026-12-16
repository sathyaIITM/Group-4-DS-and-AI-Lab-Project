# Analyst Agent for Indian Public Data with Calibrated Decision Models

DS & AI Lab course project, Generative AI track, Group 4. Working title.

The agent answers questions in plain English about a curated catalogue of 14 Indian public
statistics tables. Every figure in an answer comes from a read-only SQL query on a versioned
table, and every answer carries its evidence: the table, the filters, the query and the result.
When the catalogue cannot answer, the agent says so instead of guessing.

The research contribution is the control layer. Small decision models, fine-tuned and calibrated
on the project's own labels, take the agent's routing decisions; a hosted LLM is used only where
text must be written (query intent, SQL, narration, clarifying questions).

## Contents

- [Status](#status)
- [Quick start](#quick-start)
- [Key features](#key-features)
- [Problem and users](#problem-and-users)
- [Architecture](#architecture)
- [Models](#models)
- [Data](#data)
- [Results](#results)
- [Setup](#setup)
- [Running](#running)
- [Reproducing the results](#reproducing-the-results)
- [Repository layout](#repository-layout)
- [Documents](#documents)
- [Troubleshooting](#troubleshooting)
- [Limitations and future work](#limitations-and-future-work)
- [Team](#team)

## Status

Milestone 6 (deployment and documentation, final report) is submitted on 10 December 2026. The
agent is deployed at https://35.200.220.121.sslip.io from the code-freeze tag `m6-freeze-4`; the
virtual machine runs for reviews and may be stopped at other times. Every reported result comes
from `m6-freeze-4`; changes made after it are listed in [CHANGELOG.md](CHANGELOG.md) under
"Unreleased" and are not part of the evaluated system.

| Area | State |
| --- | --- |
| Data catalogue | 14 tables frozen, 723,169 observations, built by a configuration-driven pipeline; reference files for place resolution (IMD sub-divisions, aliases, duplicate district names) |
| Ground truth | 140 test, 39 held-out and 90 development items validated against written expected-action rules (Milestone 5: 10 items corrected, 7 rules added); 42 development items added in Milestone 6 (`e2e_dev_m6`) are not marked validated |
| Agent | LangGraph graph, built and tested; runs end to end with Gemini on Vertex AI |
| Versions measured | v0-v2 (Milestone 4); v2 with the Milestone 5 fixes, v3 (GEPA-optimised intent prompt) and v4 (Kev on the domain decision) on 140 test items; v5 (Milestone 6) on 140 test and 39 held-out items; v0-v5 together on the 60 items every version ran (final report, Section 7.10) |
| Decision models | Kev-0.8B `ep3_s2` serves the domain decision (passes the gate against Jev); Kev and Laya compared under one matched fine-tuning protocol; tool selection stays on Jev |
| Agent v5 (Milestone 6) | Code check of every stated number (trace to a result cell or a derived value), claim and intent check, confidence badge shown as a label, Evidence and Data Provenance Report built by code with every answer; asynchronous model calls |
| Deployment | Docker Compose stack on a Compute Engine VM (Mumbai): Caddy (HTTPS), browser page, FastAPI service, Gemini on Vertex AI through the VM's service account; images built and pushed by GitHub Actions to Artifact Registry; input guardrails, rate limit and daily cap, `/status` |
| Documentation | `docs/overview.md`, `docs/technical_doc.md`, `docs/user_guide.md`, `docs/api_doc.md`, `docs/LICENSES.md`, `deployment/README.md`; final report in `docs/milestones/` |

## Quick start

**Live demonstration:** https://35.200.220.121.sslip.io (agent v5 at the code-freeze tag
`m6-freeze-4`; `GET /api/status` shows the deployed commit). Screenshots of the deployed application:
[docs/figures/m6/](docs/figures/m6/).

Run it locally in five commands (Python 3.12 or 3.13; stub mode makes no model call and costs
nothing):

```bash
git clone https://github.com/sathyaIITM/Group-4-DS-and-AI-Lab-Project.git && cd Group-4-DS-and-AI-Lab-Project
python -m venv .venv && source .venv/bin/activate
python -m pip install -e ".[dev,retrieval,eval,optimise]"
python scripts/run_pipeline.py        # builds data/processed/ (or unzip the frozen data release)
AGENT_LLM=stub AGENT_VERSION=v5 uvicorn app.api.main:app --port 8000   # open http://localhost:8000/
```

Live mode (Gemini on Vertex AI, about USD 0.02 a question), the Docker Compose stack and the cloud
deployment are described in [`deployment/README.md`](deployment/README.md); the API in
[`docs/api_doc.md`](docs/api_doc.md) and the user guide in [`docs/user_guide.md`](docs/user_guide.md).

## Key features

- **Answers with a checked figure.** Plain-English questions over 14 frozen data.gov.in tables;
  every figure comes from read-only SQL on a versioned table, and every stated number is traced
  to a result cell or a value recomputed in code before release.
- **Evidence and Data Provenance Report with every answer:** source and version, indicator, place
  and period, filters and calculations, the query and its result, the comparison set for
  rankings, quality flags, missing data and the number trace (JSON and Markdown).
- **Asks or declines instead of guessing:** resolves State abbreviations, regions, place aliases,
  periods and units (bales, quintals, lakh, crore) first, then asks for a missing detail or
  declines what the catalogue cannot answer.
- **Calibrated decision models:** Kev-0.8B fine-tuned with LoRA for the domain decision, with a
  cascade to a hosted model when unsure.
- **Confidence label with reasons**, charts chosen by rules, input guardrails, rate limits.
- **Data domain tags** (Labour, Agriculture, Rainfall, Prices and Economy, Health, Crime): each
  shows its measures and units, attributes, periods and places, built from the published tables.
- **Five-turn conversations:** follow-ups use the last five turns.
- **Operational metrics** (`/api/metrics`) and a health check for cron (`deployment/check_health.sh`).
- **Deployed web app and REST API** (`/api/ask`, `/api/stream`, `/api/status`, `/api/domains`, `/api/metrics`) with CI/CD to Google Cloud.
- **Reproducible evaluation:** frozen test items with validated gold, three error categories
  reported separately, and one command that re-scores every reported result.

## Problem and users

Indian public data from data.gov.in, MoSPI (PLFS, CPI), IMD, the agriculture ministry, NFHS and
NCRB is open but hard to use: tables arrive in different shapes (years as columns, footnotes,
lakh and crore), names change (Orissa and Odisha), and domain conventions matter (usual against
weekly status, agricultural against fiscal year). A chatbot figure cannot be checked against the
source. The goal is a correct, explained and verifiable answer for a non-expert in about 30
seconds.

Primary users are journalists and fact-checkers. Secondary users are students and researchers,
NGO staff and local administrators.

### Objectives

| | Objective | Target |
| --- | --- | --- |
| O1 | Execution accuracy on the frozen test set | Above v0, with a 95% interval (provisional: at least 10 points) |
| O2 | Claim support | At least 0.95 |
| O3 | ECE of the confidence badge | At most 0.10, with a bootstrap interval |
| O4 | Abstention precision | At least 0.85 |
| O5 | Time to first streamed event; p95 end to end | At most 1.5 s; at most 20 s |
| O6 | Cost per answered question; model calls per answer | Below v0 |
| O7 | Improvement across versions | Every version and mechanism reported |
| O8 | Chart appropriateness | At least 0.90 |

## Architecture

A fixed LangGraph workflow, not an open-ended agent loop. Every path ends in one of six
terminal outcomes (answer, clarification, decline, abstention, out of scope, system failure),
and every edge enforces a 75 s deadline and a budget of 8 model calls.

```mermaid
flowchart LR
    Q[Question] --> I[Intake<br/>memory, screening]
    I --> R[Retrieval<br/>top 4 tables:<br/>BM25 + bge-small]
    R --> D{Routing<br/>tool and domain<br/>LLM, Jev or Kev}
    D -->|query or chart| P[Query path<br/>intent, place and period<br/>resolution, coverage]
    P --> S[SQL by Gemini<br/>read-only DuckDB<br/>checks and repair]
    S --> N[Narration<br/>number check<br/>against the result]
    N --> O[Answer, evidence,<br/>Vega-Lite chart]
    D -->|describe, search,<br/>explain| O
    D -->|clarify or decline| O
```

| Stage | What happens |
| --- | --- |
| Intake | Reads the last five turns, a pending clarification and the prior result; screens prompt-override attempts |
| Retrieval | Ranks the catalogue (BM25 fused with `bge-small-en-v1.5`, plus place and indicator slots), then retrieves indicators, guidance cards and verified examples for the top four tables |
| Routing | Chooses one of seven branches (query, chart, describe, search, explain, clarify, decline) and the domain |
| Query path | Extracts the query intent, resolves places, periods and units, checks coverage, writes SQL, executes it read-only, derives values in code and checks the result against the intent |
| Output | Narrates the result, checks that every narrated number is in the result, stores the evidence bundle and draws the chart |

Full design contract: [docs/specs/agent_graph.md](docs/specs/agent_graph.md). Built system and
its configuration: [Milestone 4 report](docs/milestones/Milestone4_Report.md), Section A2.

### Version ladder

| Version | Change | State |
| --- | --- | --- |
| v0 | Hosted LLM routes and writes SQL; catalogue only | Measured |
| v1 | v0 plus guidance cards in the retrieved context | Measured |
| v2 | v1 plus verified question and SQL examples; Jev routes | Measured |
| v3 | v2 plus the intent prompt optimised by GEPA on development items | Measured (Milestone 5) |
| v4 | v3 with fine-tuned Kev `ep3_s2` on the domain decision, cascade to Jev | Measured (Milestone 5) |
| v5 | v4 plus rule-based answer verification (number trace, claim and intent check), the confidence badge, the provenance report and the abstention fixes; the planned Jev verifier was not adopted (AUROC 0.547) | Measured (Milestone 6) |
| v6 | Recalibration and human-approved retraining after drift | Not done (`configs/inference.yaml` keeps `v6` equal to v5) |

## Models

No model is trained from scratch, and no model is fine-tuned to write SQL. Reasons and
alternatives: [Milestone 4 report](docs/milestones/Milestone4_Report.md), Section 1.4.

| Role | Model | How it is used |
| --- | --- | --- |
| Query intent, SQL, narration, clarification | `gemini-3.5-flash-lite` on Vertex AI | Temperature 0, JSON-schema replies validated by code, thinking level set per purpose ([configs/model.yaml](configs/model.yaml)) |
| Domain decision | Kev-0.8B `ep3_s2` (Qwen3.5-0.8B base, LoRA rank 16, pointer head) | Fine-tuned on 1,876 routing records; checkpoint chosen by a fixed rule on synthetic data; one temperature fitted for calibration; escalates low-confidence decisions to Jev ([configs/model.yaml](configs/model.yaml), [configs/train.yaml](configs/train.yaml)) |
| Tool selection, reference decision model | Jev (hosted, TypeSafe AI) | Zero-shot; reference for the Kev gate and the fallback of the cascade |
| Comparator | Laya, fine-tuned under the same protocol as Kev | Compared on both decisions; not served ([protocol](docs/specs/kev_laya_parity_protocol.md)) |
| Retrieval embeddings | `BAAI/bge-small-en-v1.5` | CPU, fused with BM25 |

## Data

Fourteen tables from government sources, each published as one observation table
(`obs_<dataset>`) under a fixed [data contract](docs/specs/data_contract_v1.md). The frozen
data release behind every reported result is in the repository
([data/release/data_processed_m6.zip](data/release/data_processed_m6.zip), unpacked by
`scripts/reproduce.py`); the download and pipeline scripts rebuild the tables from data.gov.in, and
[data/MANIFEST.md](data/MANIFEST.md) holds their hashes. Raw files are not in git.

| Domain | Tables |
| --- | --- |
| Labour | PLFS unemployment rate by State (2017-18 to 2021-22); PLFS urban labour force participation rate by State (2023-24) |
| Agriculture | Crop area and production by district and season (1997-98 to 2015-16); minimum support prices of 24 crops (2013-14 to 2024-25) |
| Rainfall | IMD monthly rainfall for 36 sub-divisions (1901-2017); IMD district rainfall normals (1951-2000) |
| Prices and economy | CPI All India, rural, urban and combined (2013-2023); Mandi daily commodity prices; per capita GSDP by State (2019-20 to 2023-24) |
| Health | NFHS-5 district indicators; NFHS-5 State factsheets; SRS infant mortality rate by State (2015-2019) |
| Other | NCRB crime incidence and rates (2022-2024); NCRB violent crimes by State (2021-2023) |

Sources, units and quirks of each table: [docs/specs/candidate_tables.md](docs/specs/candidate_tables.md).

| Evaluation material | Size | Use |
| --- | --- | --- |
| End-to-end sets ([data/eval/](data/eval/)) | Test: 140 items (60 continuity, 40 new, 40 written blind); development: 132 items; held-out: 39 items | End-to-end evaluation of the agent; every item validated against the expected-action rules in [data/eval/README.md](data/eval/README.md) |
| Routing data v2 ([data/splits/kev/](data/splits/kev/)) | 1,876 train, 322 calibration, 355 validation | Kev training, calibration and checkpoint selection |
| `dev_human` ([data/labels/dev_human_v1/](data/labels/dev_human_v1/)) | 198 items, two labellers and an adjudicator; tool labels re-adjudicated under guide 1.1 | Test set for the decision models |
| `stress_v1` ([data/labels/stress_v1/](data/labels/stress_v1/)) | 80 ambiguous, code-mixed and unfamiliar messages | Calibration of the domain decision on hard cases |

## Results

**Milestone 6, final version** (v5 at `m6-freeze-4`; scorer v3; three runs each;
[final report, Section 7](docs/milestones/Final_Project_Report.md);
[outputs/reports/m6_test/](outputs/reports/m6_test/)):

| Measure | v3 | v4 | v5 (final) | Target |
| --- | --- | --- | --- | --- |
| End-to-end success, 140 test items | 0.690 | 0.682 | **0.814** | - |
| End-to-end success, 39 held-out items | - | - | **0.829** | - |
| Abstention precision (O4) | 0.683 | 0.690 | **0.847** (two of three runs at least 0.85) | 0.85 |
| Confidence badge ECE (O3), test / held-out | - | - | 0.067 / 0.033 | 0.10 |
| Claim support, chart appropriateness (rule checks) | - | - | 1.000 / 1.000 | 0.95 / 0.90 |
| Claim support, chart appropriateness (two human raters, 50 answers) | - | - | 0.95 / 0.98 | 0.95 / 0.90 |
| Deployed latency: first event p95, turn p95 | - | - | 0.97 s, 10.7 s | 1.5 s, 20 s |

- v5 against v4: +0.132 (McNemar p = 0.016); against v3: +0.124 (p = 0.0009).
- Remaining errors per run: 11.3 incorrect answers, 4.0 unnecessary clarifications, 3.3 missed
  declines, 2.7 unnecessary declines, 3.0 system failures, no abstention.

Milestone 5 results ([Milestone 5 report](docs/milestones/Milestone5_Report.md)). All figures
come from committed files under [outputs/](outputs/); costs are estimates from token counts.

**Agent, test set of 140 items** (scorer v3; v3 and v4 are the mean of two runs;
[outputs/reports/m5_test/](outputs/reports/m5_test/)):

| Measure | v2 | v3 | v4 |
| --- | --- | --- | --- |
| End-to-end success, 140 items | 0.650 | 0.700 | 0.682 |
| End-to-end success, 40 blind items | 0.650 | 0.738 | 0.700 |
| Abstention precision (100 items) | 0.657 | 0.704 | 0.738 |
| Cost per answered question (USD, estimate) | 0.027 | 0.025 | 0.024 |

- The Milestone 5 fixes (places, periods, clarification) raise v2 on the blind items from 0.30 at
  the Milestone 4 commit to 0.60 (12 items better, none worse; p = 0.0005).
- The optimised prompt (v3) adds a likely gain; Kev on the domain decision (v4) matches v3 within
  run-to-run variation, replacing Jev at no loss.

**Decision models, human-labelled test set** (`dev_human`, 198 items):

| Model | Domain accuracy | Domain ECE | Tool accuracy |
| --- | --- | --- | --- |
| Kev-0.8B zero-shot | 0.783 | 0.081 | 0.369 |
| Kev-0.8B `ep3_s2` (served) | 0.975 | 0.024 | - |
| Kev-0.8B joint (tool and domain) | 0.960 | 0.021 | 0.798 |
| Laya, matched protocol | 0.955-0.965 | 0.030-0.035 | 0.641 |
| Jev (reference) | 0.970 | 0.034 | 0.763 |

- Kev `ep3_s2` passes the gate (within 3 points of Jev, ECE at most 0.10).
- On 80 hard messages (`stress_v1`) Kev falls to 0.838 (ECE 0.117) against Jev's 0.925.

Milestone 4 results (v0-v2 on 60 test items): [Milestone 4 report](docs/milestones/Milestone4_Report.md)
and [version_ladder_test.md](outputs/reports/version_ladder_test.md).

## Setup

Python 3.12 or 3.13 (results produced with 3.13). Tested on macOS 15+ (Apple silicon) and
Ubuntu 22.04/24.04; on Windows use WSL2. Hardware: any machine with 8 GB RAM and about 5 GB of disk
runs the tests, the stub agent and the re-scoring of every reported result. Kev-0.8B needs a
GPU (training: one 16 GB T4, fp32) or an Apple-silicon Mac for serving; live runs need a Google
Cloud project with Vertex AI and a Jev key (`.env.example` lists every variable).

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -e ".[dev,retrieval,eval,optimise]"
cp .env.example .env        # fill in the keys you need; never commit .env
```

The exact versions behind the reported results are in
[requirements.lock.txt](requirements.lock.txt).

Build the data (needs a free `DATA_GOV_IN_API_KEY` from data.gov.in):

```bash
python scripts/download_raw.py
python scripts/run_pipeline.py
python scripts/build_manifest.py      # compare hashes with data/MANIFEST.md
```

Details and the handling of blocked runs: [scripts/README.md](scripts/README.md).

## Running

**Tests** (after the data build):

```bash
python -m pytest
```

**Agent from the command line.** The default `stub` mode runs every node with scripted model
replies and spends nothing; `live` calls Gemini on Vertex AI and spends cloud credit.

```bash
python scripts/run_agent.py --question "Show monthly rainfall in Kerala"
GOOGLE_CLOUD_PROJECT=<project> python scripts/run_agent.py --llm live --yes \
    --version v2 --question "What was the unemployment rate in Gujarat in 2021-22?" --save-chart
```

Live mode authenticates with Google Application Default Credentials
(`gcloud auth application-default login`); v2 also needs `TYPESAFE_API_KEY` for Jev.

**Demonstration app** (streams each stage, then the answer, evidence and chart):

```bash
AGENT_LLM=stub uvicorn app.api.main:app --port 8000
# open http://localhost:8000/ ; AGENT_LLM=live uses the hosted model
```

The full stack (UI, API, admin, Postgres with pgvector, Caddy) runs with `docker compose up --build`;
see [infra/README.md](infra/README.md).

**Evaluation of the agent** (Milestone 5 report, Appendix F):

```bash
python -m analyst.evaluation.e2e_eval run --live --yes --workers 1 --version v4 \
    --experiment test_v4_r1 --set data/eval/e2e_test.v1.jsonl data/eval/e2e_test_ext.v1.jsonl \
    --out outputs/predictions/test_v4_r1.jsonl
python -m analyst.evaluation.e2e_eval score --scorer v3 \
    --predictions outputs/predictions/test_v4_r1.jsonl \
    --gold data/eval/e2e_test.v1.jsonl data/eval/e2e_test_ext.v1.jsonl \
    --out outputs/reports/test_v4.json
python -m analyst.evaluation.e2e_eval compare --scorer v3 --a <runs> --b <runs> --gold <sets> --out <report>
python scripts/m5_agent_analyses.py        # clarification, Kev inside the agent, v3 against v4
python scripts/m5_decision_figures.py      # decision-model figures
```

v4 needs Kev served locally: `scripts/serve_kev.sh models/checkpoints/ep3_s2`.

Scoring is deterministic: saved predictions are compared with the gold records, so re-scoring
gives the same figures and calls no model.

**Kev training and scoring.** Training runs in
[notebooks/kev_train_t4.ipynb](notebooks/kev_train_t4.ipynb) on a Colab or Kaggle T4 (fp32);
serving uses [scripts/serve_kev.sh](scripts/serve_kev.sh) and scoring
`scripts/score_kev_run.sh <run>`. The protocol is
[docs/specs/kev_training_protocol.md](docs/specs/kev_training_protocol.md), and every command
with its output is listed in report Appendix A. The served checkpoint is in the repository at
[models/checkpoints/ep3_s2/](models/checkpoints/ep3_s2/) (LoRA adapter, pointer head, tokenizer,
training configuration and metrics; base model `jaredpalmer/kev-0.8b` is downloaded from Hugging
Face at its pinned revision on first use); other run weights are not in git. Run records are in
[outputs/reports/kev_runs/](outputs/reports/kev_runs/) and [models/registry.json](models/registry.json).

## Reproducing the results

One entry point runs the major steps in sequence and needs no API key and no cloud credit:

```bash
python scripts/reproduce.py                  # check -> tests -> results (about 5 minutes)
python scripts/reproduce.py --steps results  # only re-score the committed runs (about 3 minutes)
python scripts/reproduce.py --steps data     # rebuild data/processed/ (needs DATA_GOV_IN_API_KEY)
python scripts/reproduce.py --steps live     # print the paid commands that re-run the agent
```

The `results` step re-scores the committed agent runs (`outputs/predictions/m6f4_*`,
`m6_test140_*`) with the same scorer and scripts as the final report, writes the new reports to
`outputs/reproduce/` and compares every value with the committed reports in
`outputs/reports/m6_test/`, `outputs/reports/m6_rating/` and `outputs/reports/m6_feedback/`.
Expected ending:

```text
  m6f4_test140_v5_scorer_v3.json                       1518          0
  ...                                               (17 reports, 0 differing values)
  Headline results (final report, Section 7):
    v5 end-to-end success, 140 test items, mean of 3 runs: 0.814
    v5 abstention precision (O4), per run: 0.829, 0.854, 0.857
    v5 end-to-end success, 39 held-out items: 0.829
    v5 minus v3: +0.124, McNemar p = 0.0009
REPRODUCED
```

| Result in the final report | Reproduced by | Cost |
| --- | --- | --- |
| End-to-end success, error categories, abstention precision (O1, O4, O7) | `reproduce.py --steps results` | Free |
| Claim support and chart rubric (O2, O8), badge ECE (O3) | `reproduce.py --steps results` | Free |
| Human rating (O2, O8, kappa) | `reproduce.py --steps results` (`scripts/m6_rating.py score`) | Free |
| Objectives in the form of the Milestone 1 plan: v0-v5 on common items, EX interval, badge ECE interval (Section 7.10) | `reproduce.py --steps results` (`scripts/m6fb_objectives_vs_m1.py`) | Free |
| LLM judge against the human raters | `python scripts/m6fb_llm_judge.py run`, then `score` | About USD 0.15 |
| Kev and Laya decision-model results | `scripts/score_kev_run.sh <run>` on committed predictions (Milestone 4 report, Appendix A) | Free |
| New agent runs | `reproduce.py --steps live` prints the commands | About USD 2.3 per 140-item run |
| Kev training | [notebooks/kev_train_t4.ipynb](notebooks/kev_train_t4.ipynb) on a Colab or Kaggle T4 | About 54 minutes per run |
| Deployed latency (O5) | `python scripts/m6_latency.py --base <url>` | About USD 0.25 |

Re-running the agent gives different runs (the hosted model is not deterministic, and Vertex AI
model versions change); the report gives the range over three runs. The record of the
independent fresh-clone check is in [REPRODUCIBILITY.md](REPRODUCIBILITY.md).

**Minimal working example** (no key, no cost): after installing, run
`python scripts/run_agent.py --question "Show monthly rainfall in Kerala"` (stub mode), or start
the app as in the Quick start and ask a question in the browser. Against the API:

```bash
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"question":"Unemployment rate in Kerala in 2021-22"}' https://35.200.220.121.sslip.io/api/ask
```

returns JSON with `text` (the answer), `outcome` (`answered`), `badge_label`, `badge_reasons`, `evidence`
and the Evidence and Data Provenance Report under `provenance`; a full example reply is in
[docs/api_doc.md](docs/api_doc.md).

## Repository layout

How the course's recommended structure maps onto this repository:

| Recommended | Here | Note |
| --- | --- | --- |
| `app/` (Streamlit or Gradio app) | `app/ui/` | Static browser page served by Caddy; streams from the API |
| `api/` (FastAPI or Flask service) | `app/api/` | FastAPI, routes under `/api`: `/ask`, `/stream`, `/status`, `/healthz`, `/conversations/{id}`, `/domains`, `/metrics` |
| `src/` (model and pipeline code) | `src/analyst/` | Package `analyst` (layout below) |
| `notebooks/` | `notebooks/` | EDA, Kev and Laya training notebooks |
| `data/` (structure, links or samples) | `data/` | Evaluation sets, splits, labels and samples; the published tables (`data/processed/`) are built by `scripts/run_pipeline.py` or unzipped from the frozen data release |
| `models/` (saved models or weights) | `models/` | Run registry; the served Kev checkpoint `models/checkpoints/ep3_s2/` (LoRA adapter and pointer head, 66 MB, Apache-2.0); other checkpoints are not tracked |
| `docs/` (overview, technical doc, user guide, API doc, licences) | `docs/` | `overview.md`, `technical_doc.md`, `user_guide.md`, `api_doc.md`, `LICENSES.md` |
| `requirements.txt`, `README.md`, `LICENSE` | Repository root | `requirements.txt` holds the runtime pins; `requirements.lock.txt` the full evaluated environment |
| (deployment) | `deployment/`, `docker-compose.yml`, `infra/`, `.github/workflows/` | VM set-up and deploy scripts, Compose stack, Caddy, CI and CD |

```
app/           api (FastAPI service, /ask and /stream), ui (browser page), admin (health check only)
configs/       agent, model, train, inference and evaluation settings; prompts; table sources
data/          eval sets, routing splits, human labels, samples, frozen data release (raw not tracked)
docs/          milestone reports and slides, specifications
infra/         Caddy, database initialisation, deployment notes
models/        run registry and the served Kev checkpoint ep3_s2 (other checkpoints not tracked)
notebooks/     EDA, Kev and Laya training notebooks
outputs/       committed predictions, reports, figures and logs cited by the reports
scripts/       data pipeline, agent runner, evaluation and Kev tooling
src/analyst/
  agents/      LangGraph graph, control, model and tool nodes, memory, run log
  contracts/   Pydantic contracts shared by every node
  data/        acquisition, cleaning, catalogue
  decisions/   routing and coverage decisions; System One client for Kev and Jev
  evaluation/  end-to-end scoring; decision-model scoring, gate and cascade; retrieval evaluation
  inference/   hosted LLM client and prompt registry
  models/      Kev run planning, registry and reports
  ops/         run export and collation for the drift baseline
  pipelines/   RAG proof of concept of Milestone 3
  retrieval/   hybrid catalogue retrieval, guidance cards, verified examples
  tools/       read-only SQL, resolvers, derivations, checks, charts
tests/         unit and integration tests
```

## Documents

| Document | Content |
| --- | --- |
| [Final project report](docs/milestones/Final_Project_Report.pdf) ([Markdown](docs/milestones/Final_Project_Report.md)) | Milestone 6: the whole project, ten sections |
| [Overview](docs/overview.md), [technical documentation](docs/technical_doc.md), [user guide](docs/user_guide.md), [API](docs/api_doc.md), [licences](docs/LICENSES.md), [deployment](deployment/README.md) | Milestone 6 documentation |
| [Milestone 5 report](docs/milestones/Milestone5_Report.md), [slides](docs/milestones/Milestone5_TA_Presentation.pptx) | Evaluation and analysis of results |
| [Milestone 4 report](docs/milestones/Milestone4_Report.md), [slides](docs/milestones/Milestone4_TA_Presentation.pptx) | Training, configuration and evaluation |
| [Milestone 3 report](docs/milestones/Milestone3_Report.md) | Architecture and end-to-end pipeline design |
| [Milestone 2 report](docs/milestones/Milestone2_Report.md) | Dataset identification and preparation |
| [Milestone 1 report](docs/milestones/Milestone1_Report.md) | Problem definition and literature review |
| [docs/README.md](docs/README.md) | Index of every report, slide deck and specification |
| [CHANGELOG.md](CHANGELOG.md), [WORKLOG.md](WORKLOG.md) | Changes by milestone; individual contributions by week |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Branches, code standards and working agreements |

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `ModuleNotFoundError: analyst` | Install the package (`pip install -e ".[dev,retrieval,eval,optimise]"`) or run with `PYTHONPATH=src:.` |
| Tests skip, or the app says a table is missing | `data/processed/` is empty: run `python scripts/run_pipeline.py` (after `download_raw.py`) or unzip the frozen data release into `data/processed/` |
| `download_raw.py` fails with 401 or 403 | Set `DATA_GOV_IN_API_KEY` in `.env`; data.gov.in sometimes blocks automated downloads, see [scripts/README.md](scripts/README.md) |
| Live mode: `DefaultCredentialsError` or 403 from Vertex AI | `gcloud auth application-default login`, set `GOOGLE_CLOUD_PROJECT`, and enable the Vertex AI API |
| Live mode: 429 from Vertex AI | Shared quota; the client retries with a pause. Run evaluations with `--workers 1` |
| v4/v5 fall back to Jev for the domain decision | Kev is not reachable: serve it (`scripts/serve_kev.sh models/checkpoints/ep3_s2`) and set `KEV_BASE_URL` (on a Mac outside Docker: `http://127.0.0.1:8009`) |
| The deployed site answers 502 just after a restart | The retrieval model loads for about 50 s; wait and retry |
| `reproduce.py` reports differing values | Make sure the working tree is clean (`git status`) and the lock file versions are installed (`-c requirements.lock.txt`) |

More: [deployment/README.md](deployment/README.md), Section 9; [docs/user_guide.md](docs/user_guide.md).

## Limitations and future work

Known limitations (final report, Section 9.2; deployment details in
[deployment/README.md](deployment/README.md), Section 10):

- **Coverage:** 14 tables, frozen at the data release; other questions are declined or answered by
  a catalogue search.
- **Plan errors:** a wrong period, place or indicator chosen by the model is not caught when the
  query is valid; these are most of the remaining incorrect answers.
- **Evaluation:** the held-out set was written after the fixes by the team, not fully blind; the
  hosted model is not deterministic, so results are given over three runs.
- **Deployment:** one VM without redundancy (containers restart on failure; the API has a health
  check); Kev is not hosted (no GPU quota), so the live site routes with Jev, and the end-to-end
  accuracy of that configuration is not measured (the reported results are for Kev routing);
  conversation memory, run log and limit counters are SQLite files on the VM (kept across
  restarts, not shared across machines).
- **Unfamiliar data:** 14 curated tables; a wrong indicator, place or period with valid SQL gives a
  wrong answer; robustness on questions from outside the team and on refreshed tables is untested.
- **Language:** English with Indian place names and some Hinglish; Hindi is not evaluated.

Future work (Section 9.3): checking the resolved plan against the question before execution,
with a Jev verifier calibrated on hand-labelled answers; an LLM judge scored against the human
ratings; one-at-a-time ablations; hosting Kev on a GPU and extending it to the tool decision;
recalibration on a refreshed split with code-mixed questions; more tables and fresher data; shared
storage for limits and memory. Departures from the Milestone 1 plan (test-set size, v4 and v5
scope, v6, ablations, rating sample) are listed in the final report, Section 7.10.

## Team

| Track (Milestone 4) | Member | Roll number |
| --- | --- | --- |
| T1 Data and Tools | Shaoni Samanta | 21f1003157 |
| T2 Agent | Shivanshu Gupta | 22f3002985 |
| T3 Model | Sathya Prakash | 21f1006001 |
| T4 Ops and Evaluation | Ashmit Ghose | 24f1001827 |

Tracks rotate between milestones; see [CONTRIBUTING.md](CONTRIBUTING.md).

**Contributions** (summary; one row per task with dates and evidence links in
[WORKLOG.md](WORKLOG.md)):

| Member | Main contributions |
| --- | --- |
| Shaoni Samanta | Source records and downloads for the T1 tables; reference data for place resolution (sub-division map, aliases, duplicate districts); 40 blind test items (Milestone 5); ground-truth validation; testing and human rating of the final agent |
| Shivanshu Gupta | Base LangGraph agent design (with T4); agent fixes for places, periods and clarification (Milestone 5); agent fixes B1-B6 (Milestone 6); ground-truth validation decisions |
| Sathya Prakash | Project and milestone plans; data pipeline (Milestone 2 resubmission); agent graph specification; Kev training, selection and Kev-Laya parity; scorer v3 and validated gold; Milestone 6 reference data, number trace, claim check, confidence badge, provenance report, integration, final evaluation, deployment work, reports and documentation |
| Ashmit Ghose | Base LangGraph agent design (with T2); reproduction of the Milestone 2 data preparation; tool layer, SQL isolation, evaluation harness (Milestone 4); GEPA prompt optimisation (v3); testing and human rating of the final agent |

## Licence

Code and documentation: MIT, see [LICENSE](LICENSE). The datasets are published by Indian
government bodies under their own terms.
