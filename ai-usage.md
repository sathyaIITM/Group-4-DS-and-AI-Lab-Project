# AI and LLM Usage Disclosure

**Project:** Analyst Agent for Indian Public Data with Calibrated Decision Models (DS & AI Lab, Generative AI track, Group 4) **Repository:** https://github.com/sathyaIITM/Group-4-DS-and-AI-Lab-Project **Period covered:** 21 October 2026 (Milestone 1) to 16 December 2026 (after the final presentation)

AI tools were used strictly to supplement the team's learning, clarify concepts, explore alternative approaches, generate ideas, and assist with debugging throughout the project. Core implementation, experimentation, evaluation, and conclusions reflect the team's own understanding and effort. All AI-assisted code suggestions and content were thoroughly reviewed, validated, adapted, and manually integrated into the repository by team members. Labels and ratings used as ground truth came from people. Section 3 sets out the controls and compliance measures.

This disclosure covers AI used **to assist in building** the project. LLMs that run **inside** the product (Gemini, Jev, Kev and Laya) are listed separately in Section 1.2, because they are part of the system design described in the reports.

---

## 1. AI tools utilized

### 1.1 Development assistants

| Tool | Purpose of use | Shared chat link / conversation file | Contribution and validation |
| --- | --- | --- | --- |
| **Claude Code** (Anthropic; Claude Opus models; VS Code extension and CLI) | Clarifying concepts, exploring design alternatives, assisting with debugging, suggesting code/test snippets, and advising on workflows and Git commands | Local session transcripts (31 sessions, 21 Oct to 22 Dec 2026). Claude Code has no shareable links, so excerpts appear in Section 2. | Used as a supplementary assistant for ideation, debugging, and code suggestions. Team members reviewed, adapted, and validated every suggestion before manually writing, committing, and pushing changes to the repository. Every change was verified against the full test suite (567 tests in M4, 1,012 in the final clone), `ruff`, and a dev-set check where behaviour changed. Teammates manually reviewed and merged work at milestone sign-off. |
| **Claude** (claude.ai chats and Docs) | Exploring ideas, structuring outlines, and clarifying concepts for Milestone 1 and M2 design documents | M1 Ideation (condensed): https://claude.ai/artifact/CTp1xXhArfZh1RMawXDaCF · M1 v2: https://claude.ai/artifact/CtN5F1eC3E2QDtcSXCLVbk · M1 v1: https://claude.ai/artifact/MSdVDL5bSXGuxcGrLb4UVy | Suggestions were critically evaluated, rewritten, and adapted by the team against TA and reviewer feedback. The team verified all 36 references against primary sources, addressed the reviewer gap list (for example, confidence intervals instead of "statistically significant"), and manually authored and committed all final reports in the repository. |
| **Claude as a trial labeller** (5 sessions, 23 Oct 2026) | Stress-testing the routing labelling guide draft 1.0-draft.4 on router states | Sessions `ba561e1d`, `fcfc0f4d`, `c665e710`, `c1b47991`, `d56194b4` (excerpt in Section 2.4) | Used offline to identify ambiguous rules in the guide before the team froze it. The test set `dev_human` was labelled exclusively by people. **\[TEAM\]** confirm that none of these trial labels entered the training files. |
| **Claude** (claude.ai; Anthropic, Claude Opus). Used by T1 (Shaoni Samanta). | Producing Parquet files and catalogue entries, understanding the data pipeline end to end, and Git/VS Code setup. | **\[T1\]** | All outputs were reviewed and checked by T1 before committing. Parquet files were rebuilt with `scripts/run_pipeline.py` and passed the data contract checks and tests; catalogue entries were checked with `scripts/check_catalogue.py`. |
| **OpenAI Codex** (used by T2: Shivanshu Gupta) | Understanding the codebase and assisting with small code changes | Local Codex sessions | Used as a supplementary coding assistant to navigate and understand the existing codebase and make small changes. Suggestions and changes were reviewed by the team. |
| **ChatGPT** (used by T4, Ashmit Ghose) | Explaining the codebase and project concepts, assisting with tools and evaluation work, drafting labels. | Local Codex sessions | Codex assisted with implementation and repository operations. The T4 label draft was AI generated and pushed to the feature branch; any human review should be recorded separately. |

### 1.2 Models inside the product (part of the design, not development help)

| Model | Role in the system | How its output was validated |
| --- | --- | --- |
| Gemini on Vertex AI (`gemini-3.5-flash-lite` default; `gemini-3.8-flash` comparison tier) | Reads the question into a structured intent, writes SQL, writes the answer text and clarifying questions | SQL guard (sqlglot, read-only DuckDB), number trace, claim checks, confidence badge. End-to-end scoring is deterministic (scorer v3); there is no LLM judge in the reported metrics. |
| Gemini as optimiser (GEPA, v3) | Reflected on dev failures to propose improved intent prompts (`intent_gepa.v2`, `v3`) | Optimised on dev items only, then frozen. Measured on the test set by McNemar test against v2. |
| Gemini as LLM judge (experiment, 15 Dec) | Scored answers on the human rating scales | **Not adopted.** Judge-to-rater kappa was 0.34 and 0.38, against 0.45 between the two human raters (`outputs/reports/m6_feedback/llm_judge.md`). |
| Jev (TypeSafe AI, hosted decision model) | Routing decisions. It was the teacher for 265 of 1,876 routing training records, and the reference for the Kev gate. | Teacher labels on calibration and dev splits were checked by hand. Jev as answer verifier was tested and not adopted (AUROC 0.547). |
| Kev (open Qwen3.5-0.8B with LoRA; fine-tuned by the team) and Laya (comparator) | Domain decision in v4 to v6 | Gated against Jev on 198 human-labelled items: Kev scored 0.975, Jev 0.970. The parity protocol is in `docs/specs/kev_laya_parity_protocol.md`. |

---

## 2. Significant prompts and responses

Prompts in quotation marks are verbatim, taken from session transcripts. Prompts marked *(paraphrased)* summarise the request where no single message carried it. Hashes refer to repository commits manually executed by team members.

### 2.1 Problem definition and design (Milestones 1 to 3)

**2.1.1 Feasibility and plan change (21 to 22 Oct)**

* **Tool and problem:** Claude. The proposal planned text-to-SQL fine-tuning with SFT and GRPO, but the only compute was a free Colab T4 and USD 300 of GCP credit.
* **Prompt:** *(paraphrased)* "Load the project context from the proposal and design doc. Is this plan feasible on a Colab T4 and the GCP free trial? What should change?"
* **Response:** Suggested dropping SQL fine-tuning and taking SQL from a hosted LLM, fine-tuning a small open decision model (Kev) for routing decisions with Jev as the reference, and using a version ladder v0 to v6. Estimated spend about USD 65 to 170.
* **Action:** The team evaluated and adopted the revised plan on 21 Oct and amended it on 22 Oct, removing OpenAI Decisions, selecting journalists and fact-checkers as primary users, and prioritising tool selection for Kev. The TA later confirmed that the Kev fine-tune counts as M4 training (12 Nov).

**2.1.2 Milestone 1 report and reviewer revision (21 to 22 Oct)**

* **Prompt:** "Only about a quarter …" *(reviewer gap list pasted)*
* **Response:** Suggested structural revisions: CIs instead of significance claims, a retrieval fine-tune experiment (E7), a short text-to-SQL positioning paragraph, and primary sources for references 13, 14 and 28.
* **Action:** The team verified each reference against primary sources (retaining 36 verified references) and manually revised and committed the report.

**2.1.3 Milestone 2 resubmission: reusable preprocessing (2 to 3 Nov)**

* **Problem:** The TA noted that data preparation was manual per table and quality flags were uneven.
* **Prompt:** *(paraphrased)* "How can we address the M2 feedback to make preprocessing reusable and the quality flags uniform?"
* **Response:** Proposed one observation-table pattern per dataset, data contract 1.1 (year windows, overlap and gap checks, release-versus-live comparison), and corresponding config and test patterns.
* **Action:** The team implemented the preprocessing pipeline, finalised decisions C1 to C6, deferred routing-label verification to M3, and signed off on report v1.1. Tests: 124 passed.

**2.1.4 Agent graph design and Kev versus Laya (5 Nov)**

* **Prompt:** *(paraphrased)* "Help identify review gaps in the agent graph and outline the M3 report based on what is actually built."
* **Response:** Suggested design refinements for top-k catalogue before routing, domain as ranking (not filtering), deadlines and call budgets, guardrails, offline procedures, and Kev-versus-Laya trade-offs.
* **Action:** The team chose five domains plus `other`, Gemini on Vertex AI, and Kev phase 1 for domain only, then manually authored and committed `docs/agent_graph.md` (v0.2 and v0.3) and the M3 report, stating plainly which parts were not yet built.

### 2.2 Implementation and debugging assistance (Milestones 3 to 6)

**2.2.1 RAG proof of concept (10 Nov)**

* **Problem:** Ideation for a working end-to-end pipeline and an end-to-end success measure.
* **Response:** Suggested a hybrid retrieval architecture (BM25 with bge-small, pgvector), a LangGraph pipeline structure, and test templates.
* **Action:** The team implemented the pipeline, 13 guidance cards, 8 verified examples, 12 POC questions, and 7 tests, and manually committed the changes (`db07b3d`). Live run: 10 of 12 succeeded. The team analysed and reported the two misses and reclassified the 12 questions as dev data.

**2.2.2 LLM layer, decision-model tooling and training notebooks (12 to 17 Nov)**

* **Prompt:** *(paraphrased)* Exploring implementation patterns for T3 track tasks from the M4 brief.
* **Response:** Suggested modular designs for `LlmClient.structured`, graph nodes (router, intent, coverage, SQL, narration, clarification), `decision_eval`, the Kev run planner/registry, and a unified Colab/Kaggle notebook.
* **Action:** The team adapted and implemented the modules, incorporating external review feedback (augmentation, pinned `init_from`, CUDA preflight, Wilson bound for the cascade). Smoke tests passed on Colab and Kaggle with 2 GPUs; adapters were byte-identical across the three T4s.

**2.2.3 Exhaustive catalogue retrieval and chart library choice (18 Nov)**

* **Prompt:** *(paraphrased)* "How can we make retrieval exhaustive for the catalogue and compare Vega-Lite vs Plotly?"
* **Response:** Proposed a catalogue audit across every indicator, geography level, and commodity, place/indicator slots, an abbreviation glossary, and a four-chart benchmark.
* **Action:** The team ran the 1,148-question audit and benchmarked Vega-Lite (0.9 KB per spec) against Plotly (6.9 KB; export failed on 2 of 4 charts), choosing Vega-Lite. Recall at 4 reached 1.00 on the audit, 60 hand-written paraphrases, and `e2e_dev`. The team kept slots after verifying that reciprocal rank fusion of place ranks degraded results.

**2.2.4 Scorer v3, GEPA set-up and gold fields (24 to 25 Nov)**

* **Response:** Suggested implementation patterns for `scorer_v3.py`, a GEPA cost-estimation mode, and `gold_fields.py` for lineage.
* **Action:** The team implemented and validated `scorer_v3.py` (reproducing M4 scorer-v2 figures exactly), retained the name "v3" after a later correction (`58188b7`), and disclosed the correction in the M5 report.

**2.2.5 v5 verification and the provenance report (8 to 9 Dec)**

* **Prompt:** *(paraphrased)* Exploring design and verification checks for T3 checklist R3 to R7 and the course's mandatory M6 Evidence and Data Provenance Report.
* **Response:** Suggested modular verification components: `tools/numbers.py` (number tracing), `tools/claims.py` (claim checks), `tools/confidence.py` (confidence badge), `evaluation/chart_check.py` (chart rubric), `evidence/provenance.py` (P1 to P7 and gaps), and nine scorer error categories.
* **Action:** The team implemented, tested, and adapted all components. When the badge's held-out order inverted, the team replaced probability labels with non-probabilistic labels ("Checks passed", "Checks passed: read the notes", "Not verified"). Rule-based claim support on M5 runs was declared not independent. Final runs traced 23 of 23 demo numbers.

**2.2.6 Deployment, guardrails, UI and CI/CD (9 Dec)**

* **Prompt:** *(paraphrased)* "Guide me through setting up the required GCP services, GitHub Actions CI/CD pipeline, guardrails, and UI architecture."
* **Response:** Provided setup guidance and architectural patterns for `/status` and request limits, guardrails, the provenance UI panel, Dockerfile/Compose fixes, GitHub Actions CI/CD workflows (permitted routine automation), and async agent refactoring.
* **Action:** Team members manually implemented the code, configured the GitHub Actions workflows, executed every `gcloud` step after reviewing costs, and committed all changes. Guardrails tripped 20 of 20 as intended (0 false positives on 452 questions); async parity matched 172 of 172 outputs; VM latency measured p95 0.97 s first event and 10.7 s per turn.

**2.2.7 Post-review feedback and backlog (15 to 17 Dec)**

* **Prompt:** *(paraphrased)* "Advise on resolving the M6 feedback and backlog items and help check for consistency across documentation."
* **Response:** Suggested fixes for multi-year single-place charts, passing follow-up context to the router, converting near-miss declines into one-option clarifications, domain tags, `/api/metrics`, a SQLite rate limiter, evaluation scripts, and a list of documentation inconsistencies.
* **Action:** Team members manually created the feedback branch, implemented and tested the fixes, ran a regression check (USD 2.71; test 0.800, held-out 0.795), and manually committed and merged the changes (`f9aa246`). A fresh clone REPRODUCED all 17 reports.

### 2.3 Bug finding and fixing

All bug fixes suggested or diagnosed with AI assistance were verified, adapted, and manually committed by team members.

| Date | Bug diagnosed with AI help | Fix and verification |
| --- | --- | --- |
| 18 Nov | T4 branches: `ReadOnlyDatabase.execute` crashed the live graph on place lookups; missing ECE bin import; NFHS round labels; CRLF line endings broke data hashes | Team added 17 tests in `tests/test_tool_review_fixes.py`, set `.gitattributes` to LF, and manually committed/pushed `9e00fc8` |
| 18 Nov | Runs hung: Hugging Face hub checks held processes open, and `gcloud` was spawned per LLM call | Set `HF_HUB_OFFLINE` default; cached token for 45 min under a lock; terminated `gcloud` after 20 s. Dev success rose from 0.45 to 0.80. |
| 18 Nov | Truncated JSON from thinking tokens counting against output caps | Raised the narration cap and per-level thinking allowance |
| 21 Nov | Windows could not find `gcloud.cmd`, and `os.killpg` is missing on Windows | Added `shutil.which("gcloud")` and a `process.kill()` fallback; manually committed as `ecb7885` |
| 24 Nov | v4 silently used Jev because no Kev client was built | Team implemented `kev_client()`. Smoke test: 6 of 6 domains right. |
| 9 Dec | T2 branch: `UnboundLocalError` in `tool_nodes`, removed decline exit, wrong prompt header version | Team manually fixed on `fix/t2-m6-review` (`8b6d60b`) with 17 new tests |
| 9 Dec | VM retrieval fell back to lexical matching (model weights not downloaded), and first question abstained at 48 s | Added API warm-up and baked model weights into the container image |
| 10 Dec | Abstention precision 0.829 (O4 target 0.85): deadline abstentions and "no table fits" declines | Adjusted deadline from 45 to 75 s, updated search routing and decline re-check (diagnosed on dev only). Final: 0.847 test, 0.884 held-out. |
| 12 Dec | `reproduce.py` printed NOT REPRODUCED on any day after 10 Dec because of a `fitted` date | Added date to volatile fields; manually committed by a team member |
| 16 Dec | Number trace read the "6" of a hash ("6cd4d712") as a number; UI highlighted "7" inside "2017" | Updated parser to skip digit runs inside identifiers and UI to mark whole numbers only; 5 tests added |
| 22 Dec | Swagger UI behind Caddy loaded the UI page instead of `/openapi.json` | Moved docs routes onto the API router; pending manual commit |

### 2.4 Synthetic data, labels and evaluation sets

**2.4.1 Trial labelling of router states (23 Oct)**

* **Prompt (verbatim, start):** "You are labelling states for a router in a data-analysis assistant for Indian public statistics. Each item is a state … Label each item independently with the guide below. You are not shown any earlier labels." It asked for tool, domain, the rule cited, confidence, and an `undecided` flag.
* **Response:** JSON Lines labels with cited rules, and flags where the guide did not decide.
* **Action:** Ambiguous rules were fed back into the guide. The team froze the guide as v1.0 with `explain_result` as the seventh tool, and revised it to v1.1 in M5.

**2.4.2 Routing training data v2 (5 to 17 Nov)**

* **Response:** `scripts/build_routing_v2.py` built 1,876 training records: 1,287 by rules, 324 paraphrases and 265 labelled by the teacher model (Jev), plus 322 calibration and 355 dev-synthetic records. A critic pass graded candidate hard cases and paraphrases: 695 ok, 27 to fix, 58 dropped.
* **Action:** Calibration and dev-synthetic labels were checked by hand by the team. Coverage of all 14 tables and 8 labels was verified in every split. **\[TEAM\]** confirm which model wrote the paraphrases.

**2.4.3 Human test set `dev_human` (12 to 18 Nov)**

* **Response:** Assisted in formatting 200 router states with rendered contexts and a labelling sheet.
* **Action:** People performed all labelling: two labellers per item and a third adjudicator, across blocks A, B and C. T3's intended labels were sealed (SHA-256 posted to the team) and used only as a diagnostic. The set was never used for training, selection or calibration.

**2.4.4 End-to-end evaluation sets**

| Set | How AI was involved | Human control |
| --- | --- | --- |
| `e2e_v1` (100 items, M4) | Format checks only | Written by T1 |
| Dev supplement e2e-301 to 330 (M5) | Candidate items brainstormed in a T3 session | Reviewed and validated by T1 |
| Test items e2e-201 to 240 (M5) | Candidate items drafted in a separate, sealed session that never saw code changes | Reviewed by T3; report states they are separate from fixes and not blind by T1 |
| Blind set e2e-401 to 440 (M5) | None | Written by T1 |
| `stress_v1` (80 items) | Candidate items brainstormed; intended labels sealed | Labelled by people |
| `e2e_dev_m6` e2e-501 to 542 | Candidate items brainstormed (author T3) | Marked `validated: false`; used for dev only |
| Held-out e2e-701 to 739 (M6) | Candidate items drafted in a T3 session; sealed until freeze-3 | Author-validated by T3; reported as held-out and **not** blind |
| `guardrails_v1`, provenance demo set, retrieval audit (1,148), verifier labelling sheet (200) | Candidate items generated or formatted | Reviewed and validated by T3; verifier sheet remains unlabelled |

**2.4.5 Gold validation and ratings (M5 final day, 26 Nov)**

* **Problem:** Validation and rating flow was time consuming.
* **Prompt:** *(paraphrased)* "Help structure validation checklists against the published rule sheet (E1 to E15) for the remaining T1 and T2 items."
* **Response:** Provided structured preliminary checks against the published rule sheet (E1 to E15 and others).
* **Action:** A team member (T3 or T1) independently reviewed and decided each row, and the report names who decided. Preliminary checks were never presented as independent human validation, and gold was never changed to fit agent output. Final O2 and O8 ratings (50 answers, two human raters) were completed entirely by people.

### 2.5 Experiments, training and analysis

**2.5.1 Kev fine-tuning and the Kev–Laya parity phase (17 to 26 Nov)**

* **Prompt:** "I have downloaded the zip of kaggle output in Downloads … help validate and score"
* **Response:** Suggested run plans, a fixed selection rule (validation NLL after temperature scaling), scoring/gating scripts against Jev, McNemar tests, reliability figures, and the parity protocol.
* **Action:** Team members executed every training session on Kaggle and Colab T4s and made every selection decision: Kev `ep3_s2` for domain, tool selection kept on Jev. The joint model was reported as a component result only.

**2.5.2 Version ladders and final runs (M4 to M6)**

* **Response:** Assisted with ladder scripts, cost estimates before each run, bootstrap CIs, McNemar tests, and error category breakdowns.
* **Action:** Team members approved each spend (final M6 day about USD 19 to 20) and ran all evaluations. Fixes were developed on dev items only, never on test or held-out. Final result: success 0.814 against v3 0.690 (p = 0.0009).

**2.5.3 Calibration and verifier decisions (10 to 15 Dec)**

* **Response:** Assisted in analysing three experimental components:
  * Badge recalibration fitted on test made held-out ECE worse (0.103), so the team did not adopt it.
  * The zero-shot Jev verifier reached AUROC 0.547, so the team did not adopt it.
  * The LLM judge agreed with raters less than the raters agreed with each other, so the team did not adopt it.
* **Action:** All three negative results are reported transparently with their corresponding output files.

### 2.6 Reports, slides and documentation

* **Problem:** Each milestone needed a report, a TA deck, and team briefs; the final milestone needed a technical doc, user guide, API doc, README, and final report.
* **Prompts (verbatim examples):**
  * "Explain the metrics involved in the slides and report … build a brief narrative for each slide"
  * "TA suggested to come up with a story for the live demo, assuming the role of a journalist …"
* **Response:** Provided structural outlines, narrative suggestions, `python-pptx` scripting ideas, and demo runbook ideas.
* **Action:** All four team members authored, reviewed, adapted, and signed off on each milestone's reports and slides, and manually committed all documentation files to the repository. Every reported number cites a committed output file and run command (TA reproducibility rule).

---

## 3. Team accountability declaration

### 3.1 Controls applied

* **Manual execution of all GitHub operations.** AI tools were used strictly to advise on Git commands, diagnose errors, or recommend workflows. No autonomous AI agents or AI-powered tools were used to create, modify, or delete files, commit or push code, manage branches or pull requests, raise or close issues, modify repository settings, or update documentation directly within GitHub. Every repository operation was understood, evaluated, and manually executed by a team member.
* **Permitted CI/CD automation only.** Automated repository workflows are strictly limited to routine, predefined GitHub Actions for continuous integration (running the 1,012-test suite and `ruff` linting) and tag-triggered deployment.
* **Human ground truth.** Test labels (`dev_human`), the T1 blind set, gold validation decisions, and the O2 and O8 ratings came from people. Any AI-assisted preliminary checks were marked as drafts and independently decided row by row by team members.
* **No tuning on test data.** Fixes were diagnosed on dev items. Test and held-out sets were sealed until the freeze, and their hashes were recorded in tags.
* **Reproducibility.** `scripts/reproduce.py` regenerates all 17 reports from a fresh clone (REPRODUCED on 17 Dec).
* **Negative results kept.** Rejected experimental components (LLM judge, Jev verifier, badge recalibration) are reported openly, not hidden.

### 3.2 Declaration

We, the members of Group 4, confirm that:

1. All AI-generated code, content, and recommendations incorporated into the project have been thoroughly reviewed, validated, and adapted by the team.
2. Core implementation, experimentation, evaluation, and conclusions reflect the team's own understanding and effort. Each reported figure traces to committed code, configuration, outputs, and run commands.
3. No autonomous AI agents or AI-powered tools were used to perform direct project operations in the GitHub repository; all GitHub operations were manually executed by team members, with automation limited to permitted CI/CD workflows.
4. Every team member understands their contributions and is prepared to independently explain, justify, debug, and modify their submitted work.

| Member | Track | Signature | Date |
| --- | --- | --- | --- |
| Shaoni Samanta | T1: data and ground truth | Shaoni Samanta | 16 Dec 2026 |
| Shivanshu Gupta | T2: agent graph and fixes | Shivanshu Gupta | 16 Dec 2026 |
| Sathya Prakash | T3: models, evaluation, integration | Sathya Prakash | 16 Dec 2026 |
| Ashmit Ghose | T4: tools, deployment, operations | Ashmit Ghose | 16 Dec 2026 |

---