# Overview

A Self-Improving Analyst Agent for Indian Public Data. DS & AI Lab project, Generative AI track,
Group 4.

## Purpose

Indian public statistics (labour, rainfall, prices, agriculture, health, crime) are published
openly on data.gov.in, but they are hard to use correctly: years laid out as columns, values
withheld or based on few survey cases, units hidden in column names, renamed States, rainfall
reported by meteorological sub-division rather than by State, and three kinds of year (calendar,
April-March financial, July-June survey). General chatbots answer such questions fluently and
often wrongly, with no way to check the figure.

The agent answers a plain-English question about a frozen catalogue of 14 tables with a figure
that comes from a read-only SQL query on a versioned table, and shows how the figure was
obtained: the table and its publisher, the indicator, place and period, the filters and
calculations, the query and its result, the comparison set for rankings, and any missing or
flagged data. When the catalogue cannot answer, it asks for the missing detail or declines,
instead of guessing. The primary users are journalists and fact-checkers; students, researchers
and NGO staff are secondary users.

Objectives (set in Milestone 1): execution accuracy (O1); claim support of at least 0.95 (O2);
calibration error of at most 0.10 (O3); abstention precision of at least 0.85 (O4); first event
within 1.5 s and 95th-percentile latency within 20 s (O5); cost per answer (O6); measured
improvement across versions on a frozen test set (O7); chart appropriateness of at least 0.90
(O8). Their status is in the final report, Section 7.

## Architecture

```mermaid
flowchart LR
    Q[Question in the browser or API] --> S[Screen: scope and guardrails]
    S --> R[Retrieve candidate tables from the catalogue]
    R --> D{Decision layer: tool and domain}
    D -->|Kev-0.8B, calibrated; Jev below the confidence threshold| I[Intent: structured plan, hosted LLM]
    I --> P[Resolve places, periods, units in code]
    P --> C{Coverage}
    C -->|not covered| X[Decline and log the data request]
    C -->|a detail is missing| A[Ask a clarifying question]
    C -->|covered| G[SQL by the hosted LLM, validated by sqlglot]
    G --> E[(DuckDB, read-only, versioned Parquet)]
    E --> K[Derivations and result checks in code]
    K --> N[Narration by the hosted LLM, from the result only]
    N --> V[Number trace and claim check]
    V -->|fails| B[Abstain with the reason]
    V -->|passes| O[Answer, evidence and provenance panel, chart, confidence badge]
```

The workflow is a fixed LangGraph graph of 36 nodes (`src/analyst/agents/graph.py`), not an
open-ended agent loop: every question passes the same steps, each step writes a typed record, and
every loop has a limit. The hosted language model (Gemini `gemini-3.5-flash-lite` on Google Cloud
Vertex AI) writes only text: the structured intent, SQL, the narration and clarifying questions.
Routing decisions are taken by decision models: Kev-0.8B, fine-tuned by the team on the domain
decision, with its confidence calibrated and a cascade to Jev (a hosted decision model) below a
calibrated confidence of 0.408; tool selection stays on Jev. Every number in an answer is traced
to a result cell or to a value computed in code; an answer whose numbers or claims cannot be
traced is withheld.

Detail: [`technical_doc.md`](technical_doc.md), Sections 3, 6 and 8; design record:
[`specs/agent_graph.md`](specs/agent_graph.md).

## Deployed components

| Component | What it is | Where it runs |
| --- | --- | --- |
| Web interface (`app/ui`) | Domain tags with what each domain holds, question box, streamed stages, answer, evidence and provenance panel, chart, badge; five-turn conversations | Docker Compose stack on one Google Compute Engine VM, behind Caddy (HTTPS) |
| API and agent (`app/api`) | FastAPI service: `POST /api/ask`, `POST /api/stream`, `GET /api/status`, `GET /api/domains` (domain tags), `GET /api/metrics` (operational metrics); runs the agent graph | Same VM |
| Data | 14 versioned Parquet tables and the catalogue, mounted read-only | Same VM |
| Postgres with pgvector | Catalogue search and retrieval store | Same VM |
| Hosted LLM | Gemini on Vertex AI, reached through the VM's service account | Google Cloud |
| Jev | Hosted decision model (tool selection; domain on the VM) | TypeSafe AI API |
| Kev-0.8B | Fine-tuned domain decision model; needs a GPU or an Apple-silicon machine | Team machine, for the measured results and the demonstration video; not on the VM |

The public URL, the API base URL and the demonstration video are listed in the
[README](../README.md); how to run the stack locally or on a VM is in
[`deployment/README.md`](../deployment/README.md), and the API in [`api_doc.md`](api_doc.md).

## Documents

| Document | Audience | Contents |
| --- | --- | --- |
| [`technical_doc.md`](technical_doc.md) | Developers and evaluators | Setup, data pipeline, model architecture, training, evaluation, inference, deployment, system design, error handling, reproducibility, maintenance |
| [`user_guide.md`](user_guide.md) | Non-technical users | How to ask, what the answer and the evidence panel show, troubleshooting |
| [`api_doc.md`](api_doc.md) | Integrators | Endpoints, request and response formats, examples |
| [`LICENSES.md`](LICENSES.md) | Everyone | Code, dataset and model licences and citations |
| [`milestones/`](milestones/) | Reviewers | Milestone reports 1-5 and the final project report |
