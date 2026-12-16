# A Self-Improving Analyst Agent for Indian Public Data

**Final Project Report**

DS & AI Lab, Generative AI track. Group 4.

| Member | Roll number | Track |
| --- | --- | --- |
| Shaoni Samanta | 21f1003157 | T1 Data and Tools |
| Shivanshu Gupta | 22f3002985 | T2 Agent |
| Sathya Prakash | 21f1006001 | T3 Model and Evaluation |
| Ashmit Ghose | 24f1001827 | T4 Operations and Deployment |

Repository: https://github.com/sathyaIITM/Group-4-DS-and-AI-Lab-Project. Date: 10 December 2026; revised 15 December 2026 (Sections 2, 3.2, 3.3, 6.5, 7.5, 7.10, 8.3, 8.4 and 9: corrections, and
measurements in the form of the Milestone 1 plan from the committed runs; the evaluated results are
unchanged).

---

## 2. Abstract

Indian public statistics are openly published but hard to use correctly, and general-purpose
chatbots answer questions about them fluently and often wrongly, with no way to check the figure.
This project builds an analyst agent that answers plain-English questions about a frozen catalogue
of 14 tables from data.gov.in (labour, rainfall, prices, agriculture, health and crime; 723,169
observations) and shows how each answer was obtained. The agent is a fixed LangGraph workflow: a
hosted language model writes the structured intent, the SQL and the narration; small decision
models take the routing decisions; and code resolves places and periods, executes read-only SQL,
computes derived values and checks every stated number and claim against the result. A Kev-0.8B
decision model, fine-tuned with LoRA on the team's routing data and calibrated by temperature
scaling, takes the domain decision with a cascade to a hosted model when unsure; on 198
human-labelled messages it scores 0.975 against 0.970 for the hosted reference, with an expected
calibration error of 0.024. Each answer carries an Evidence and Data Provenance Report built from
the execution record: source and version, indicator, place and period, filters and calculations,
the query and its result, the comparison set for rankings, quality flags and missing data, and
the trace of every number. On a frozen test set of 140 questions, end-to-end success rose from
0.650 (Milestone 4 design with Milestone 5 fixes) to 0.690 (prompt-optimised version) and
0.814 for the final version (mean of three runs; 0.829 on 39 held-out items), significantly above
both earlier versions, with incorrect answers, unnecessary declines and unnecessary clarifications
reported separately (11.3, 2.7 and 4.0 a run). The system is
deployed as a web application and a REST API at https://35.200.220.121.sslip.io (running for
reviews; the virtual machine may be stopped at other times).

---

## 3. Introduction

### 3.1 Problem

Data.gov.in and the ministries publish thousands of statistical tables, but a journalist checking
a claim such as "Kerala has the highest unemployment rate" meets several obstacles: finding the
right table; reading a layout with years as columns and footnote markers inside values; knowing
that PLFS reports July-June survey years, that IMD reports rainfall by meteorological
sub-division rather than by State, that NFHS-5 withholds or brackets values based on few cases,
and that cotton is counted in bales of 170 kg; and then computing the figure correctly. General
chatbots answer such questions without showing a source and sometimes invent figures. The
project's users are journalists and fact-checkers, with students, researchers and NGO staff as
secondary users.

### 3.2 Objective

A non-expert should get a correct, explained and verifiable answer within about 30 seconds, and
the system should decline or ask rather than guess when the data cannot answer. Eight objectives
were set in Milestone 1:

| Objective | Target |
| --- | --- |
| O1 Execution accuracy | Above v0 (provisional: at least 10 points), measured against the gold query of each test question |
| O2 Claim support | At least 0.95 of the claims in released answers supported by the result |
| O3 Calibration | Expected calibration error of the confidence badge at most 0.10, with a bootstrap interval |
| O4 Abstention precision | At least 0.85 of the declines, clarifications and abstentions justified |
| O5 Latency | First event within 1.5 s; 95th-percentile total within 20 s |
| O6 Cost | Cost per answered question and model calls per answer lower than v0 |
| O7 Measured improvement | Every version and mechanism reported (change in accuracy, calibration, calls and cost); significant gains on a frozen test set |
| O8 Chart appropriateness | At least 0.90 of charts appropriate |

### 3.3 Approach

The design separates what a language model is good at from what code must guarantee. The hosted
model (Gemini on Vertex AI) writes text: a structured reading of the question, SQL and the
narrated answer. Code does everything a figure depends on: it resolves places, periods and units
against reference data, validates and executes read-only SQL on versioned tables, computes derived
values, and checks every number and claim in the narration against the result. Routing decisions
(which step comes next, which topic a message belongs to) are taken by small decision models whose
confidence is calibrated, so that an uncertain decision can be passed to a stronger model. The
agent improves through measured versions (v0 to v5) on a frozen test set, each adding one
component. Offline, human-approved retraining and recalibration after drift (v6) was planned and
not carried out (Section 9.3).

### 3.4 Contributions

1. A curated, versioned catalogue of 14 Indian public tables with a configuration-driven
   preparation pipeline, a quality flag on every value and a data contract (Section 5).
2. A fixed agent workflow with read-only execution, deterministic checks and explicit decline and
   clarification behaviour, governed by a written rule sheet (Section 5).
3. A fine-tuned and calibrated decision model (Kev-0.8B) for the domain decision, compared with a
   second model (Laya) under one matched protocol, and a cascade to a hosted model (Section 6).
4. An evaluation with validated ground truth, a stricter scorer, blind test items, separate error
   categories and human rating (Section 7).
5. The Evidence and Data Provenance Report and a deployed application with an API (Section 8).

### 3.5 Structure of the report

Section 4 reviews related work. Section 5 describes the data and the methodology, Section 6 the
model development and tuning, Section 7 the evaluation, and Section 8 the deployment and the
documentation. Section 9 concludes. Every result cites the committed file that holds it and the
command that produced it.


## 4. Literature Review

The review of Milestone 1 placed the project at the meeting point of five lines of work: natural
language interfaces to tabular data, retrieval-augmented generation, small decision models used
for routing, calibration and abstention with verification of answers, and the sources and access
layers for Indian public statistics. No reviewed system combined them for Indian public data with
a calibrated confidence and an evidence panel that a non-expert can read. Bracketed numbers refer
to Section 10.

### 4.1 Text-to-SQL and data-analysis agents

Text-to-SQL is the most studied way of answering questions over tables. Spider (10,181 questions
over 200 databases) [33] and BIRD (12,751 question-SQL pairs over 95 databases) [34] are the
standard benchmarks, and execution accuracy, whether the predicted query returns the reference
result, is their main measure. At publication the best model tested on BIRD reached 40.08% execution
accuracy against 92.96% for human annotators [34]; decomposed in-context prompting with
self-correction (DIN-SQL) [35] and multi-stage retrieval and selection (CHESS) [36] have since
raised the figure considerably. Data-analysis agents extend the task to code: DA-Code [17] and
InfiAgent-DABench [18] score analyses written by agents against reference answers, and agents
commonly choose each step with a language-model call that interleaves reasoning and acting [32].
Commercial assistants for organisational data, such as Snowflake Cortex Analyst [21] and
Databricks Genie [22], report high accuracy when a data team has written a semantic model of the
warehouse; the figures are self-reported on private benchmarks.

These benchmarks use curated databases, report no calibrated confidence and contain no question
that the database cannot answer. Query generation is also advancing quickly. The project therefore
does not train a query model: SQL is written by a hosted model from a structured plan, validated
before execution and run read-only, and execution accuracy is kept as the primary answer measure
(objective O1). It departs from the benchmarks in what it adds around the query: questions the
catalogue cannot answer, Indian survey conventions, and checks of every figure in the narration.

### 4.2 Retrieval-augmented generation over catalogues and metadata

Retrieval-augmented generation grounds a model's output in retrieved passages [37], and dense
passage retrieval learns the embedding similarity used to find them [38]; recall@k and mean
reciprocal rank are the usual measures. DataGemma is the closest precedent to this project: it
grounds a language model in Data Commons statistics either by emitting data queries in the answer
or by placing retrieved tables in the prompt [16]. It is not specific to India, shows no executed
query to the reader and reports no calibrated confidence.

The project retrieves over metadata rather than over documents: one entry per table, its
indicators, guidance cards that state survey conventions, and verified question-and-query
examples. Retrieval is hybrid (BM25 fused with BGE embeddings [42]), and the retrieved entries
restrict the values the model may choose in its structured intent. The catalogue audit of Milestone 4
reported recall at 4 and mean reciprocal rank for this retriever, as the retrieval literature does. Unlike DataGemma, every
answer shows the executed query, the source table and version, and the rows used.

### 4.3 Small decision models, routing and calibration

Cascades and routers reserve expensive models for hard inputs: FrugalGPT reports matching the
best single model at much lower cost [29], and RouteLLM reduces cost without a loss of quality in
its settings [30]. Tool-calling decisions remain error-prone even for large models [31]. A newer
class of decision models reads a state and typed questions and returns probabilities in one
forward pass instead of generated text: TypeSafe AI's hosted Jev [5][6], and the open Kev models
built on Qwen3.5 with a LoRA adapter [7][8], with Laya on ModernBERT [9] and other open checkpoints
[10][11]. Their reported accuracy is self-reported; the Kev-0.8B model card reports weak zero-shot
results on knowledge-heavy questions and on tool routing [8], and fine-tuning is reported to
narrow the gap [7][9]. Neural networks are often poorly calibrated, and temperature scaling is a
simple correction that leaves the ranking of answers unchanged [1]; expected calibration error
[45] measures the remaining gap.

The project applies the cascade principle to the agent's control decisions rather than to its
answers. Kev-0.8B was fine-tuned with LoRA [40] on the team's routing data, calibrated by
temperature scaling on a held-out split, and gated against Jev before use; uncertain domain
decisions inside a calibrated band are re-asked to Jev. Because the gains reported in this
literature were measured on other tasks, the project measures them on its own decisions
(Section 6) instead of assuming them.

### 4.4 Abstention, selective prediction and verification

Selective classification trades coverage for lower risk by allowing a model to decline [14], and
a survey of abstention in language models organises the reasons for declining by query, model and
human values [15]. Language models can estimate whether their own answer is correct [2]. Trained
verifiers improve accuracy on mathematical word problems [12], and step-level supervision
outperforms supervision of the final answer [13]. Judges built from language models agree with
human raters in most cases but show position, verbosity and self-enhancement bias [3], and panels
of smaller judges can match a single large judge at lower cost [4]. Prompt and pipeline
optimisation offers a further lever on such systems: DSPy compiles language-model pipelines
against a metric [19], GEPA evolves prompts by reflection on failures [20], and TextGrad treats
written feedback as a gradient [39].

The review found no benchmark for declining because the requested data is absent from a
catalogue, and no verifier applied to analytic answers over public statistics. The project
therefore treats abstention as an evaluated outcome (abstention precision, O4) with a fixed
decline when the catalogue lacks a measure, period or geographic grain, and logs each decline as
a data request. Verification in the final version is deterministic rather than learned: every
number in the narration must map to a result cell or a value derived in code, and claims of
direction, ranking, place and period are checked against the plan and the result; an untraced
number blocks the answer. The intent prompt was optimised with GEPA [20] on development items
only.

### 4.5 Indian public data and access layers

The Open Government Data Platform India lists hundreds of thousands of resources from ministries
and States [25], published under the Government Open Data License [26]; unit-level survey data,
such as the Periodic Labour Force Survey, is released separately through the statistics
ministry's microdata library [27]. In 2026 the statistics ministry launched a Model Context
Protocol server that lets artificial-intelligence tools query a growing set of official
statistical products [23][24]. These are access layers: they deliver the data but do not check
units, survey years, renamed geographies or comparability, and they report no confidence.

The project builds on these sources rather than competing with them. Its 14 tables come from
data.gov.in under the open licence, and its contribution lies in the conventions that general
tools leave to the user: survey years that run from July to June, fiscal and agricultural years,
lakh and crore, renamed and composite geographies, and official region lists.

### 4.6 The gap addressed

Taken together, the literature offers accurate query generation on curated databases, retrieval
over documents, cheap routing for generated answers, and abstention and verification studied
mainly on reasoning tasks. What it does not offer is a system that answers questions about Indian
public statistics for a non-expert, declines when the catalogue does not hold the data, shows the
evidence behind every figure in a form that person can read, and reports how often its confidence
can be trusted. The project addresses that combination, with the claim limited to its 14-table
catalogue and measured on frozen test sets rather than asserted.


## 5. Dataset and Methodology

This section summarises the data work of Milestones 2 and 3 and the evaluation data built in
Milestones 4 to 6. Procedures and commands are in `docs/technical_doc.md`, Section 2; licences in
`docs/LICENSES.md`.

### 5.1 Source tables

The catalogue holds 14 tables of Indian public statistics (723,169 observations), all published on
data.gov.in under the Government Open Data License - India. They were chosen for the questions the
primary users (journalists and fact-checkers) ask most often, for coverage of five domains, and
for the data problems they contain, which a general chatbot handles badly.

| Domain | Tables | Coverage |
| --- | --- | --- |
| Labour | PLFS unemployment rate (usual status) by State; PLFS urban labour force participation rate (current weekly status) by State | 2017-18 to 2021-22; 2023-24 |
| Rainfall | IMD monthly rainfall for 36 meteorological sub-divisions; IMD district rainfall normals | 1901-2017; 1951-2000 averages |
| Prices and economy | CPI (base 2012 = 100) by item group and month; per capita GSDP by State; daily Mandi prices | 2013-2023; 2019-20 to 2023-24; one day (29 October 2026) |
| Agriculture | Crop area and production by district, season and crop; minimum support prices of 24 crops | 1997-98 to 2015-16; 2013-14 to 2024-25 |
| Health | NFHS-5 district and State factsheets; SRS infant mortality rate by State | 2019-21; 2015-2019 |
| Crime | NCRB violent crimes by State; NCRB national crime statistics | 2021-2023; 2022-2024 |

The data problems are typical of the domain: years laid out as columns; footnote markers inside
values; values withheld or based on few survey cases; units carried in column names (lakh, rupees
per quintal, bales of 170 kg); renamed States (Orissa and Odisha) and merged Union Territories;
State names that do not match rainfall sub-divisions; district names shared by two States; and
three kinds of year (calendar, April-March financial, July-June survey and agricultural).

### 5.2 Preparation

One configuration-driven pipeline turns every raw file into the same published shape, so that a
new table needs a configuration file rather than new code (one source-specific rule exists: the
NFHS-5 convention of marking low-sample estimates with a sign). For each table the pipeline parses
numbers, units, periods and places; keeps the published text of every value beside the clean
value; assigns one quality flag to every value (`reported`, `missing_in_source`, `suppressed`,
`low_sample_estimate`, `implausible` and five others); checks nine release rules (unique keys,
flags and units on every value, valid and non-overlapping periods, sum and order rules, catalogue
facts equal to facts recomputed from the files, identical checksums on a rerun); and publishes only
if nothing blocks.

Each table is published as an observation table with one row per value (`obs_<dataset>`), a
quality report, and an entry in `catalogue.json` with publisher, licence, version, raw checksum,
indicators and units, places, periods, flag counts and caveats. The agent reads only these files,
through read-only SQL in DuckDB. The tables are not merged; a question is answered from one table,
and the catalogue records how tables relate.

Reference files resolve the place names users write: canonical State and UT names, spelling
variants and former names, market short names, the States in each IMD sub-division, duplicated
district names, and, added in Milestone 6 in answer to the Milestone 5 review, State and UT
abbreviations (with ambiguous forms marked so the agent asks), official region lists (North
Eastern States, Zonal Councils, Official Languages Region A, Union Territories) and a unit
conversion table (bales, tonnes, quintals, lakh, crore). `scripts/check_reference.py` checks every
reference file against the tables.

### 5.3 Data for the decision models

The decision models choose the agent's next step (tool) and the topic of a message (domain).

| Set | Size | How it was built | Use |
| --- | --- | --- | --- |
| Routing data v2 | 1,876 train, 322 calibration, 355 development | Templates with slot values, minimal pairs and context variants; labels from written rules (guide 1.0); split by template group with leakage checks | Fine-tuning, temperature fit, model selection |
| `dev_human` | 198 messages | Written by the team; two labellers per item and an adjudicator; Cohen's kappa 0.88 (domain) and 0.70 (tool); tool labels re-adjudicated under guide 1.1 | Test of the decision models |
| `stress_v1` | 80 messages | Hard cases: Hindi and Hinglish, typos, unfamiliar measures, follow-ups | Calibration on hard cases |

### 5.4 Data for the agent evaluation

Every evaluation item is a question with an expected action (`answer`, `clarify`, `decline`,
`describe`, `search`) decided by a written rule sheet (`data/eval/README.md`: action, default,
clarification-slot, follow-up and value rules). For an `answer` item the gold SQL is written on the
published table and executed, and the expected values are copied from the result, never from
memory. Structured gold fields (places, periods, indicators, unit) are computed from the gold SQL.
Every item was validated against the rule sheet in Milestone 5; the rules, not the agent's
output, decide any disputed item.

| Set | Items | Use |
| --- | --- | --- |
| Development (`e2e_dev`, extra, Milestone 5 supplement) | 90 | Building fixes, prompt optimisation |
| Development supplement, Milestone 6 (`e2e_dev_m6`, `e2e-501`-`542`) | 42 | One group per failure class of the Milestone 5 review: States on the sub-division table, abbreviations, regions, districts named with their State, missing groups and survey-year periods to clarify, units in bales and lakh, derived inflation and growth, values missing in the source |
| Test: continuity, new, blind (Milestones 4-5) | 140 | Frozen test set; never used for tuning |
| Held-out set, Milestone 6 (`e2e_heldout_m6_t3`, `e2e-701`-`739`) | 39 | Written after the fixes and sealed (SHA-256) before the final code freeze; held out but not blind (Section 7.1) |
| Provenance demonstration (`provenance_demo`, `prov-01`-`20`) | 20 | Five each of aggregation, comparison, missing data and data-quality cases, each with the flags and gaps it must surface, confirmed by a query |

### 5.5 Methodology

The system is a fixed workflow, not an open-ended agent: every question passes the same steps
(screening, table retrieval, routing, intent, place and period resolution, coverage check, SQL
generation and validation, read-only execution, derivations, checks, narration, verification,
evidence and chart), and each step writes a typed record. The hosted language model writes only
text (intent, SQL, narration, clarifying questions); small decision models take the routing
decisions with calibrated confidence and a cascade to a stronger model when unsure; every number
in an answer is checked against the result. This design, set in Milestone 3, makes each failure
attributable to one step and each answer traceable to its data, which the evaluation (Section 7)
and the provenance report (Section 8) rely on.


## 6. Model Development and Hyperparameter Tuning

The agent uses three kinds of model, and each is developed differently:

| Model | Role | How it was developed |
| --- | --- | --- |
| Gemini `gemini-3.5-flash-lite` (hosted) | Intent, SQL, narration, clarifying questions | Used as provided; prompts versioned, and the intent prompt optimised with GEPA (Section 6.4) |
| Jev (hosted decision model) | Tool selection; reference for the domain decision | Used zero-shot with the team's calibration |
| Kev-0.8B (open decision model) | Domain decision | Fine-tuned with LoRA on the team's routing data, calibrated, gated against Jev (Sections 6.1-6.3) |

The decision to fine-tune a small decision model rather than a text-to-SQL model was taken in
Milestone 1: compute was limited to free T4 GPUs, and errors in the system arise more often in
reading the question and routing it than in writing SQL.

### 6.1 Training setup

| Item | Value |
| --- | --- |
| Model | `Qwen/Qwen3.5-0.8B-Base` with a rank-16 LoRA adapter (alpha 32, dropout 0.05, all linear modules) and a pointer head over the options; warm start from the released Kev-0.8B |
| Data | Routing data v2: 1,876 training, 322 calibration and 355 development records (written rules, paraphrases and a teacher model; split by template group with leakage checks) |
| Test set | `dev_human`: 198 messages labelled by two team members and adjudicated (Cohen's kappa 0.88 for domain); never used for training, selection or calibration |
| Optimiser | AdamW, weight decay 0.01; OneCycle schedule with 10% warm-up; gradient clipping at norm 1.0 |
| Loss | Cross-entropy over the options |
| Regularisation | LoRA (frozen base), dropout, weight decay; on-the-fly augmentation (option order shuffled, distractor options added); 324 paraphrased records |
| Hardware | Kaggle and Colab Tesla T4, fp32 (the T4 has no bf16) |
| Calibration | One temperature per run, fitted by NLL on the calibration split |

### 6.2 Hyperparameter search and selection

The search varied one factor at a time from a default recipe (B0: learning rate 2e-5, two epochs,
warm start), with three B0 seeds to measure the noise floor. The selection rule was fixed in
advance: lowest development NLL after temperature, and a setting other than B0 only if it beats
the mean of the B0 seeds by more than their range.

| Run | Change from B0 | Development NLL | Development accuracy |
| --- | --- | --- | --- |
| B0, seeds 0/1/2 | - | 0.035 / 0.037 / 0.053 | 0.992 |
| `lr1e-05` | Learning rate 1e-5 | 0.076 | 0.986 |
| `lr4e-05` | Learning rate 4e-5 | 0.025 | 0.994 |
| `ep1` | One epoch | 0.140 | 0.966 |
| `ep3` | Three epochs | 0.024 | 0.994 |
| `base_r16` | No warm start | 0.034 | 0.989 |
| `ep3`, seeds 1 and 2 (Milestone 5) | Three epochs | 0.024, 0.019 | 0.997 |

A lower learning rate and a shorter horizon under-train; three epochs was the only setting below
the B0 noise threshold, and among its three seeds seed 2 (`ep3_s2`) has the lowest NLL and is
served. Training took 53.9 minutes on one T4 (705 optimiser steps; peak memory 6.8 GB). Records:
`outputs/reports/kev_runs_table.md`, `outputs/reports/kev_selection.json`; Milestone 4 report,
Part B.

### 6.3 Results of the decision models

| Model (`dev_human`, 198 messages) | Domain accuracy | ECE | Tool accuracy |
| --- | --- | --- | --- |
| Kev-0.8B zero-shot | 0.783 | 0.081 | 0.369 |
| **Kev-0.8B `ep3_s2` (served)** | **0.975** | **0.024** | - |
| Kev-0.8B joint (tool and domain) | 0.960 | 0.021 | 0.798 |
| Laya, matched protocol | 0.955-0.965 | 0.030-0.035 | 0.641 |
| Jev (hosted reference) | 0.970 | 0.034 | 0.763 |

- **Gate.** `ep3_s2` passes the gate fixed in advance (within 3 points of Jev, ECE at most 0.10) and
  serves the domain decision from v4, with a cascade to Jev below a calibrated confidence of 0.408,
  set on the calibration split at a 5% error budget.
- **Tool selection.** A joint model trained on both decisions, combined with a cascade to Jev, scores
  0.833 against Jev's 0.763 on tool selection (p = 0.016), but shows no measurable gain inside the
  agent; tool selection therefore stays on Jev.
- **Matched comparison.** Under one protocol (same data, augmentation, search, seeds, selection and
  hardware; 27 runs, 19.3 T4-hours), Kev matches or exceeds Laya on both decisions and holds its
  accuracy on a table withheld from training (14 of 15), where Laya drops (13 to 10).
- **Hard cases.** On 80 hard messages (`stress_v1`: Hindi, Hinglish, typos, unfamiliar measures) Kev
  scores 0.838 against Jev's 0.925 and its calibration degrades (ECE 0.117). The recalibration
  on a calibration split with such messages (the planned v6 procedure) was not carried out in
  Milestone 6; hard cases remain a known weakness (Section 9).

### 6.4 Prompt optimisation (GEPA)

The intent prompt, the step where most errors began in Milestone 4, was optimised with GEPA
(reflective prompt evolution, DSPy 3.5): 66 development items (43 for training, 23 for
validation), a metric that checks the action and the places, periods and indicators against the
structured gold, the hosted model as task model and a larger model for reflection, and a budget of
300 metric calls. The validation score rose from 0.812 to 0.899 (USD 3.35, 16 minutes); the chosen
prompt keeps the original rules and adds five. On the test set it adds 3.5 points over v2 on 100
items and 8.7 points on the blind items (indicative). Record: `outputs/reports/gepa_v3.json`.

### 6.5 Milestone 6 components

Milestone 6 adds no trained model. Its verification components are deterministic and were built
and calibrated on development items only:

- a number check that accepts rounding to the stated precision, scale words and converted mass
  units (bales of 170 and 180 kg, quintals, tonnes), and recomputes changes and shares from the
  result;
- a claim and intent check of superlatives, directions, comparisons, places and periods;
- a confidence badge whose levels are set by rules. Its probabilities are fitted on development
  runs and evaluated on the test and held-out runs (ECE 0.067 and 0.033; the Milestone 5 badge had
  0.13-0.14). The top level is over-confident on the test set, so the interface shows the badge as
  a label with its reasons and no probability (Section 7.6).


## 7. Evaluation and Analysis

This section reports the final evaluation of the agent (Milestone 5 method, extended in Milestone 6)
and the objectives O1 to O8 set in Milestone 1. Every figure comes from a committed file under
`outputs/`, produced by the command named with it; the runs and commands are listed in the README,
section "Reproducing the results", and `python scripts/reproduce.py` re-scores them.

### 7.1 Evaluation design

**Test set.** 140 items written before the Milestone 6 work and validated against the written
expected-action rules (`data/eval/README.md`, rules E, D, S, F and V): 60 continuity items
(`e2e_test.v1`), 40 items added in Milestone 5 (`e2e_test_ext.v1`) and 40 items written blind by a
team member who had not built the agent (`e2e_test_t1.v1`). Each item has an expected action
(answer, clarify, decline, describe or search) and, for answers, expected values computed by
executing a gold SQL query on the published tables.

**Held-out set.** 39 items (`e2e_heldout_m6_t3.v1`, ids `e2e-701` to `e2e-739`) written on
9 December 2026, after the Milestone 6 fixes, from the tables and the rule sheet, checked for
overlap against all 472 existing evaluation questions (no duplicates, median similarity 0.68) and
sealed with its SHA-256 before the code freeze. The agent was never run on it before the freeze.
It is held out but not blind: it was written and validated by the integration track, which also
built some of the fixes. A set written fully blind to the agent is left as future work.

**Scoring.** Scorer v3 (`src/analyst/evaluation/scorer_v3.py`): an item succeeds when the action
is the expected one and, for answers, every expected value is stated within tolerance with the
right place, period, indicator and unit; a clarification must ask for the expected missing detail.
Each version is run three times on the full set with one worker; reported values are the mean of
runs, with the range. Versions are compared on the same items with McNemar's exact test.

**Error categories.** Every unsuccessful item falls in exactly one category, reported separately
(the Milestone 5 review asked for this): incorrect answer, unnecessary decline, unnecessary
clarification, wrong clarification, missed decline, abstained, wrong route and system failure.

**Development and test discipline.** Fixes were diagnosed and checked on development items only
(132 items, `e2e_dev*.jsonl`); the test and held-out sets were used only for the frozen versions.

### 7.2 Version ladder on the test set

| Version | What changed | Success (140 items) | Range of runs | Source |
| --- | --- | --- | --- | --- |
| v2 (M5) | Milestone 5 fixes to place, period and clarification handling | 0.650 | - | `outputs/reports/m5_test/` |
| v3 (M5 commit) | Intent prompt optimised by GEPA | 0.690 | 0.671-0.729 (three runs; M5 reported 0.700 for two) | `outputs/reports/m6_test/m6f4_test140_v3_scorer_v3.json` |
| v4 (M5 commit) | Kev-0.8B on the domain decision, cascade to Jev | 0.682 | 0.664-0.700 (two runs) | `outputs/reports/m6_test/m6f4_test140_v4_scorer_v3.json` |
| v5, `m6-freeze-3` | Number trace, claim check, badge, provenance, reference data, asynchronous agent | 0.781 | 0.729-0.814 | `outputs/reports/m6_test/m6f3_test_v5_scorer_v3.json` |
| **v5, `m6-freeze-4`** | Abstention-precision fixes (Section 7.4) | **0.814** | 0.793-0.829 | `outputs/reports/m6_test/m6f4_test140_v5_scorer_v3.json` |

Paired comparisons (McNemar, exact, items where only one version succeeds): v5 at `m6-freeze-3`
against v4: 20 against 7 items, p = 0.019; against v3: 16 against 7, p = 0.093. The final version
against v4: +0.132, 22 against 8 items, p = 0.016; against v3 (three runs): +0.124, 23 against 5
items, p = 0.0009 (`outputs/reports/m6_test/m6f4_compare_v5_vs_v4.json`, `..._vs_v3.json`). The
95 per cent interval of a single final run is about 0.72 to 0.86, and the success of an item changed
between runs for 12 per cent of items (17 per cent at `m6-freeze-3`).

### 7.3 Error categories

| Category (mean per run, 140 items) | M5 v4 (2 runs) | v5 `m6-freeze-3` | v5 `m6-freeze-4` |
| --- | --- | --- | --- |
| Correct | 95.5 | 109.3 | 114.0 |
| Incorrect answer | 16.5 | 9.3 | 11.3 |
| Unnecessary decline | 8.5 | 8.7 | 2.7 |
| Unnecessary clarification | 9.0 | 2.7 | 4.0 |
| Wrong clarification | 2.5 | 2.0 | 1.7 |
| Missed decline | 0.0 | 1.3 | 3.3 |
| Abstained | 3.0 | 2.0 | 0.0 |
| Wrong route | 0.0 | 0.7 | 0.0 |
| System failure | 5.0 | 4.0 | 3.0 |

Against Milestone 5 (v4, the version the review assessed), the final version has 18.5 more correct items a run, 5.2 fewer incorrect answers, 5.8 fewer unnecessary declines and 5.0 fewer unnecessary clarifications; Milestone 5 counts: `outputs/reports/m6_test/m5_test_error_categories.md`. Between the two M6 freezes, the fixes removed most unnecessary declines and every deadline abstention. Part of the questions
the agent now attempts instead of declining are answered wrongly or asked about, so incorrect
answers, unnecessary clarifications and missed declines rose; the net gain is 4.7 correct items a
run. Per-run counts: `outputs/reports/m6_test/m6f4_split_error_categories.md`.

### 7.4 Closing the gap on abstention precision (O4)

At `m6-freeze-3` the agent's abstention precision on the test set was 0.764 (runs 0.829, 0.778,
0.686) against the target of 0.85: about a quarter of its non-answers were declines,
clarifications or abstentions on questions it could have answered. The causes were diagnosed on
the four development runs of the same agent (development items only):

| Cause in the development runs | Turns | Fix (`m6-freeze-4`, commit `188f864`) |
| --- | --- | --- |
| The 45 s run deadline was reached while the hosted model was slow (mostly in a night run) | 16 | Run deadline 75 s (`configs/agent.yaml`); the deployed turn's p95 is 10.7 s, so only slow turns are affected |
| A question whether data exists ("Do you have anything on road accidents?") was declined as not covered instead of searched (rule E2) | 4 | Such questions, with no year named, go to search (`control_nodes.asks_which_data_exists`) |
| Intent extraction declined with no table although a table held the measure (a State asked of the IMD sub-division table; cotton in bales) | 4 | A "no table fits" decline on a question routed to a data domain is asked once more at a higher thinking level (`model_nodes.recheck_decline`) |

On the development items (scorer v3, `outputs/reports/m6_dev_v5_r4.json` and
`outputs/reports/m6_dev_v5_o4fix_r1.json`) the fixes raised success from 0.886 to 0.924 and
abstention precision from 0.846 to 1.000, with no deadline abstention left (the message of the tag
`m6-freeze-4` gives 0.780 and 0.833, a preliminary count that did not apply scorer v3's
clarification rules); one item changed for the worse (a 2023
onion price, now a clarifying question instead of the expected decline). On the test set the
final version reaches 0.847 (runs 0.829, 0.854, 0.857): two of three runs meet the target and the
mean falls short by 0.003; on the held-out set it is 0.884 (runs 0.909, 0.909, 0.833).

### 7.5 Objectives O1 to O8

| Objective | Target | Final measurement | Result |
| --- | --- | --- | --- |
| O1 Execution accuracy | Execution accuracy (EX) above v0; provisional target at least 10 points over v0 (Milestone 1) | EX on the 60 items every version ran: v0 0.417, v5 0.625, +0.208 (95% interval +0.025 to +0.383; Section 7.10). Primary measure since Milestone 3: end-to-end success 0.814 on 140 test items (v3 0.690); 0.829 on the 39 held-out items; precision of released answers 0.852-0.884 | Met (EX +21 points over v0; the lower end of the interval is below 10 points) |
| O2 Claim support | At least 0.95 | Human rating 0.95 on 30 answered rows, two raters, no adjudicator (Section 7.8; Milestone 1 planned 100 answers and a third rater); deterministic check 1.000 of released answers in each run (intent aligned 0.988-0.989), which is not independent evidence: the same check gates release in v5 | Met at the threshold (human rating) |
| O3 Calibration | ECE of the confidence badge at most 0.10, with a bootstrap interval | Confidence badge 0.067 on the test runs (95% interval 0.027-0.135) and 0.033 on the held-out set (0.008-0.127); levels out of order (Section 7.6). Kev domain decision 0.024 on human labels (0.023 before temperature scaling) and 0.080 inside the agent (Milestone 5, 140 test questions) | Met for the point estimates; the intervals reach above 0.10 |
| O4 Abstention precision | At least 0.85 | 0.847 on the test set (runs 0.829, 0.854, 0.857; `m6-freeze-3`: 0.764); 0.884 on the held-out set | Partly met: two of three test runs and the held-out mean |
| O5 Latency | First event at most 1.5 s; p95 at most 20 s | Deployed: first event p95 0.97 s (one of 20 at 1.64 s); turn p95 10.7 s | Met (first event at the 95th percentile) |
| O6 Cost per answer | Cost per answered question and model calls per answer lower than v0 | On the 60 items every version ran: model calls per answered question 8.75 (v0) to 5.13 (v5); cost per answered question USD 0.0269 to 0.0250 (Section 7.10). Deployed: USD 0.0119 per question (58 live questions); final evaluation runs USD 0.025-0.026 per answered question (M5: 0.024-0.027) | Met for calls (41 per cent fewer); cost 7 per cent lower, within the range of runs |
| O7 Measured improvement | Every version and mechanism reported: change in EX, ECE, calls and cost (Milestone 1); a significant gain on a frozen test set | Every version v0 to v5 on one common item set (Section 7.10); v5 against v4: +0.132, p = 0.016; against v3: +0.124, p = 0.0009 (McNemar, 140 items). Mechanisms were added cumulatively; no one-at-a-time ablation was run | Met for versions; not met for mechanisms |
| O8 Chart appropriateness | At least 0.90, two raters on 100 answers with a third to adjudicate (Milestone 1) | Human rating 0.98 on 30 rows, two raters, no adjudicator (Section 7.8); independent rubric 1.000 (260 of 260 released answers) | Met, on a smaller sample than planned |

### 7.6 Calibration of the confidence badge (O3)

The badge shown with each answer ("Checks passed", "Checks passed: read the notes", "Not
verified") is assigned by rules from the checks; its probability, used only for evaluation and not
shown to users, was fitted on development runs. On the test runs of `m6-freeze-3` its expected
calibration error was 0.052, but the levels are not in order: "Checks passed" answers were right 80
per cent of the time against a stated 0.98, and "read the notes" answers 92 per cent against 0.93.
The badge cannot see an error in the query plan (a wrong period or place chosen by the model), which
is the main cause of incorrect answers that pass every check. The probabilities were therefore
refitted on the 140-item test runs of the final version and evaluated on the held-out set, which
neither fitting nor development used. At `m6-freeze-4` the frozen table gives an expected
calibration error of 0.067 on the test runs ("Checks passed" right 78 per cent of the time against
0.98) and 0.033 on the held-out set (100 per cent against 0.98). The table refitted on the test
runs (0.78, 0.91, 0.35) is better ordered on the test set but gives 0.103 on the held-out set, where
"Checks passed" answers were all right; it was therefore not adopted, and the frozen table stays
(`outputs/reports/m6_test/m6f4_heldout_t3_v5_badge_*.json`). O3 is met on both sets with the frozen
table, but the over-confidence of the top level on the test set is the visible sign of the plan errors
the badge cannot see.

### 7.7 Evidence and Data Provenance Report (P9 demonstration)

The provenance report is built by code from the execution record for every answered turn
(`src/analyst/evidence/provenance.py`): source table, version and raw-file SHA-256; indicator,
places and periods; filters and calculations; the executed SQL and its result; the full comparison
set for rankings; quality flags and missing data; and the trace of every number in the answer. On
the 20-question demonstration set (`data/eval/provenance_demo.v1.jsonl`, covering aggregation,
comparison, missing data and quality issues), run once on
`m6-freeze-4` (`scripts/m6_run_provenance_demo.py`, summary by `scripts/m6_provenance_demo.py`,
reports and summary in `outputs/reports/m6_provenance/`):

| Category | Items | Action as expected | Reports built | Numbers traced | Expected flags shown | Expected gaps named |
| --- | --- | --- | --- | --- | --- | --- |
| Aggregation | 5 | 5 | 5 of 5 | 16 of 16 | - | - |
| Comparison and ranking | 5 | 4 | 4 of 4 | 4 of 4 | 1 of 1 | 0 of 1 |
| Missing data | 5 | 4 | 3 of 3 | - | 3 of 3 | 1 of 3 |
| Quality issue | 5 | 4 | 4 of 4 | 3 of 3 | 3 of 5 | - |
| **All** | **20** | **17** | **16 of 16** | **23 of 23** | **7 of 9** | **1 of 4** |

Every number in every answer was traced to a result cell or a derived value (P7), and every
answered question carried a report. The weaker parts are the missing-data reporting: two expected
quality flags were not shown in the report, and three of four expected gaps (a period or place the
table lacks) were not named as gaps, although the answers themselves state the coverage.

### 7.8 Human evaluation

Two raters scored the same 50 answers of the final version's first test run independently
(stratified by outcome and domain; `data/labels/rating_m6/`), on accuracy, claim support, chart
appropriateness and usefulness, with written scales (`scripts/m6_rating.py score`, output in
`outputs/reports/m6_rating/`). The rating key that maps each row to its item was kept from the
raters and is committed with the ratings.

| Scale | Rated by both | Exact agreement | Cohen's kappa | Mean (A, B) | Mean |
| --- | --- | --- | --- | --- | --- |
| Accuracy (0-2) | 50 | 0.78 | 0.45 | 1.72, 1.76 | 1.74 |
| Claims supported (0-1) | 30 | 0.90 | 0.00 | 1.00, 0.90 | **0.95** |
| Chart appropriate (0-1) | 30 | 0.97 | 0.00 | 1.00, 0.97 | **0.98** |
| Usefulness (0-2) | 45 | 0.69 | 0.34 | 1.69, 1.67 | 1.68 |

Human raters confirm both objectives: claim support 0.95 (target 0.95, met at the threshold) and
chart appropriateness 0.98 (target 0.90). Agreement on accuracy is moderate (weighted kappa 0.45)
and on usefulness fair (0.34). The kappa of 0.00 on the two binary scales is the known effect of a
skewed distribution: rater A marked every answered row 1, so kappa is zero although the raters
agree on 90 and 97 per cent of rows. The three answers rater B marked as unsupported state wording
not in the result rows (a "default applied" label, a corrected sub-division spelling, and a ranking
claim over one returned row). Rater A left usefulness empty on five declines, which are excluded
from the usefulness figures. The raters noted two plan-level problems the checks do not catch: a
cotton answer that does not name the crop, and an ambiguous district (two Aurangabads) for which the
agent asked about the measure instead of the place, consistent with Section 7.7.

### 7.9 What improved, and what remains

**Response to the Milestone 5 review.**

| # | Review point | Response in Milestone 6 | Measured effect | Section |
| --- | --- | --- | --- | --- |
| 1 | Overall gain limited (68-70%); Kev no clear gain over GEPA | v5: number trace, claim check, reference data, abstention fixes; three runs per version and paired tests | Success 0.814 (v3 0.690, v4 0.682); +0.124 over v3 (p = 0.0009), +0.132 over v4 (p = 0.016); 0.829 on held-out items. Kev matches Jev on the domain decision (0.975 against 0.970), it does not add accuracy | 6.3, 7.2 |
| 2 | Unnecessary declines and clarifications | Places, periods and slots resolved before the coverage decision; decline only after resolution fails | Unnecessary declines 8.5 to 2.7 a run; unnecessary clarifications 9.0 to 4.0 | 5, 7.3, 7.4 |
| 3 | Abbreviations, regions, place mappings; missing period or group taken as unavailable | Reference files for abbreviations, regions and aliases (rules D6c, D6d); a missing year convention or group is a clarification (E10); 42 development items, one group per failure class; tests | Included in the counts of row 2; development items `e2e-501`-`542` | 5 |
| 4 | Units (bales) and derived values (inflation) not verified | Number trace with unit conversion (bales, quintals, tonnes, lakh, crore) and recomputed changes, differences and shares; tests | Claim and number check: 1.000 of released answers supported in each run | 5, 6.5, 7.5 |
| 5 | Unmet objectives: abstention precision, calibration on hard cases, p95 latency | Objectives table with status; abstention-precision fixes; asynchronous model calls and a run deadline | O4 0.847 (partly met: two of three runs and the held-out set at least 0.85); O5 met when deployed (p95 10.7 s); calibration on hard cases not re-done (stated as a limitation) | 6.3, 7.4, 7.5, 8.3 |
| 6 | Human evaluation preliminary (30 answers) | 50 answers of the final run, stratified by outcome and domain, two independent raters, Cohen's kappa | Accuracy 1.74 of 2 (kappa 0.45); claim support 0.95; chart appropriateness 0.98 | 7.8 |
| 7 | Claim support, chart appropriateness, verification deferred | Built and measured in v5 | O2 met (0.95 human, 1.000 rule check); O8 met (0.98 human, 1.000 rubric) | 7.5, 7.8 |


The final version answers 81 per cent of the frozen test items correctly (0.814, against 0.690 for
the best earlier version measured in the same way), and 83 per cent of the held-out items written
after the fixes, so the gain is not specific to the items used during development. The gain over
both earlier versions is significant. Two kinds of change produced it: the code checks and
reference data of v5 (numbers traced, regions and abbreviations resolved, units converted), and the
abstention-precision fixes, which turned most unnecessary declines and every deadline abstention
into attempts. What remains is mostly incorrect answers (11 a run) whose query plan is wrong in a
way the checks cannot see, and questions now asked about or answered where a decline was expected;
these set the direction of the future work (Section 9). Abstention precision reaches the target in
two of three test runs and on the held-out set, but its test mean (0.847) is 0.003 short of it.

### 7.10 Measured against the Milestone 1 plan

Some objectives above were reported in a different form from the one the Milestone 1 plan set
(`docs/milestones/Milestone1_Report.md`, Section 9). This section measures them in the planned
form from the committed runs, with no new model call
(`python scripts/m6fb_objectives_vs_m1.py`, output
`outputs/reports/m6_feedback/objectives_vs_m1.{json,md}`), and states where the work departed from
the plan.

**One ladder for every version.** Versions v0 to v2 were run only on the 60 continuity items in
Milestone 4, so the ladder is measured on those 60 items for every version, with scorer v2: the
records of v0 to v2 hold no plan or evidence fields, which scorer v3 needs. All runs are scored
against the gold as validated in Milestone 5, so the v0 to v2 values differ by up to 0.025 from the
Milestone 4 report. Mean over runs (range):

| Measure (60 items, scorer v2) | v0 | v1 | v2 | v3 | v4 | v5 |
| --- | --- | --- | --- | --- | --- | --- |
| Success | 0.683 | 0.689 | 0.694 | 0.767 | 0.758 | 0.811 (0.767-0.850) |
| Execution accuracy (EX) | 0.417 | 0.500 | 0.608 | 0.633 | 0.675 | 0.625 (0.600-0.650) |
| Abstention precision | 0.610 | 0.544 | 0.568 | 0.725 | 0.757 | 0.810 |
| Model calls per answered question | 8.75 | 8.56 | 6.05 | 5.44 | 5.39 | 5.13 |
| Cost per answered question (USD, est.) | 0.0269 | 0.0296 | 0.0190 | 0.0246 | 0.0238 | 0.0250 |
| Latency p95 (s) | 13.0 | 11.9 | 10.0 | 17.7 | 17.3 | 15.4 |
| Runs | 3 | 3 | 3 | 3 | 2 | 3 |

- **O1 (EX over v0).** On the 40 answer items, v5 against v0: +0.208 (bootstrap 95% interval
  +0.025 to +0.383); v2 against v0 +0.192 (+0.058 to +0.333); v5 against v2 +0.017 (-0.100 to
  +0.133). The provisional target of 10 points is met by the point estimate from v2 on. Execution
  accuracy stopped rising after v2: the later versions gained mainly by choosing the right action
  (answer, clarify, decline), which EX does not measure; end-to-end success, the primary measure
  since Milestone 3, captures both.
- **O3 (bootstrap interval).** The badge ECE with an item-level bootstrap (2,000 resamples, all runs
  of an item together) is 0.067 (0.027 to 0.135) on the test runs and 0.033 (0.008 to 0.127) on the
  held-out runs. Both point estimates meet the target; neither interval excludes values above 0.10,
  because only 90 and 24 items produced answers. Inside the agent Kev's domain ECE was 0.080
  (Milestone 5, 140 test questions, `outputs/reports/m5_agent_analyses.json`), against 0.024 on the
  human-labelled messages; temperature scaling improved the log loss (0.0805 to 0.0801) but not the
  ECE (0.023 before, 0.024 after).
- **O6 (against v0).** Model calls per answered question fell by 41 per cent (8.75 to 5.13); the
  estimated cost per answered question fell by 7 per cent (0.0269 to 0.0250), within the range of
  runs, because the v5 calls are longer (retrieved context, a recheck of declines).
- **O7 (every version and mechanism).** The table above reports every version; the mechanisms were
  added cumulatively and no one-at-a-time ablation (experiment E5) was run, so the effect of each
  mechanism inside a version is not separated.

**Departures from the plan.**

| Planned in Milestone 1 | Done | Reason or consequence |
| --- | --- | --- |
| Frozen test set of 200 questions, at least 20 unanswerable | 140 test items (16 expected declines, 20 expected clarifications) and 39 held-out items | Fewer items than planned, each validated against the written rules; the 95% interval of one run is about 0.72 to 0.86 (Section 7.2) |
| v4: Kev replaces the LLM for tool selection and domain | Kev takes the domain decision only; tool selection stays on Jev | The joint model gained on tool selection offline but not inside the agent (Section 6.3) |
| v5: calibrated verification by Jev (E4: 150-200 human-labelled instances, against execution-agreement voting and an LLM judge) | Deterministic number, claim and intent checks; no LLM judge in the evaluated system (one was built after the submission and not adopted, below) | A zero-shot Jev verifier separated correct from wrong answers only weakly (below) |
| v6: retraining and recalibration after drift (E6) | Not done; `configs/inference.yaml` keeps a `v6` entry equal to v5 | Section 9.3, item 5 |
| E5: one-at-a-time ablations | Not run | O7 is met for versions, not mechanisms |
| O2 and O8: two raters on 100 answers, a third to adjudicate | Two raters on 50 answers (30 answered rows for claims and charts), no adjudicator | Kappa is 0.00 on both binary scales because rater A marked every row 1 (Section 7.8) |

**The zero-shot Jev verifier (why v5 verifies with rules).** In Milestone 5 a Jev verifier was
tried as a component (`python scripts/v5_verifier_check.py`; per-answer scores
`outputs/predictions/v5_verifier_v4_r1.jsonl`; summary
`outputs/reports/v5_verifier_component.json`; Milestone 5 report, Appendix I.4). The evaluation set
was the 75 answers that v4 released in its first test runs (55 of the 100 items of
`m5_test_v4_r1` and 20 of the 40 items of `m5_test_t1_v4_r1`; declines, clarifications and other
non-answers were dropped, which is why the item ids are not consecutive). An answer was labelled
correct when it passed every scorer v3 check: 60 correct, 15 wrong. The verifier's AUROC was 0.547;
at a cut-off of 0.5 it flagged 6 of the 15 wrong answers and 19 of the 60 correct ones, raising the
precision of released answers only from 0.80 to 0.82 while withholding a third of them. The test
items had been seen before the check was written and only 15 answers were wrong, so 0.547 is an
indicative, not a held-out, figure. The verifier was therefore not adopted, and v5 and v6 verify
with rules (`configs/inference.yaml`).

**An LLM judge against the human raters (after submission).** Experiment E4 planned an LLM judge,
scored against human labels. It was built after the submission and run once on the 50 answers the
two raters scored, with the same written scales and the same view of each answer (no gold), on a
larger model than the one that wrote the answers (`gemini-3.8-flash`; prompt `judge.v1`;
`python scripts/m6fb_llm_judge.py run`, then `score`; USD 0.06; output
`outputs/reports/m6_feedback/llm_judge.{json,md}`, ratings
`outputs/predictions/llm_judge_rating_m6.jsonl`). The adoption rule, fixed before the run, was
agreement with each rater at least as high as the raters' agreement with each other.

| Scale | Judge and rater A (exact, kappa) | Judge and rater B | Rater A and rater B |
| --- | --- | --- | --- |
| Accuracy (0-2), 50 rows | 0.74, 0.34 | 0.74, 0.38 | 0.78, 0.45 |
| Claims supported (0-1), 30 rows | 1.00, undefined | 0.90, 0.00 | 0.90, 0.00 |
| Chart appropriate (0-1), 30 rows | 0.96, 0.00 | 0.92, -0.04 | 0.97, 0.00 |
| Usefulness (0-2), 45 rows | 0.71, 0.35 | 0.64, 0.37 | 0.69, 0.34 |

The judge meets the rule on no scale and is not adopted as a scorer: on accuracy it agrees with
each rater less than the raters agree with each other, and on usefulness its exact agreement with
rater B is lower. It is also stricter than both raters on the shorter half of the responses (mean
accuracy 1.28 against 1.44 and 1.52); 15 of those 25 responses are clarifications or declines. The two binary
scales cannot separate the judge from the raters, for the same reason as in Section 7.8 (almost
every row is rated 1).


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


## 9. Conclusion and Future Work

### 9.1 Conclusion

The project set out to build an analyst agent that answers questions about Indian public
statistics correctly and shows how each answer was obtained, and to measure whether a sequence of
design changes improves it. The final system answers plain-English questions over 14 frozen tables
from data.gov.in through a fixed LangGraph workflow in which a hosted language model proposes the
intent, the SQL and the narration, small decision models take the routing decisions, and code
does everything that can be checked: resolving places and periods, executing read-only SQL,
computing derived values, tracing every stated number to a result cell and checking the claims
against the result. Every answer carries an Evidence and Data Provenance Report built from the
execution record, without any text written by a model.

Measured on the same 140 frozen test items, end-to-end success rose from 0.650 (Milestone 5 fixes)
to 0.690 (optimised intent prompt) and to 0.814 for the final version, with the gain
over the Kev-routed version significant (McNemar p = 0.016). The last round of work, made
after the first final runs and diagnosed on development items only, addressed the one objective
then clearly missed, abstention precision: from 0.764 to 0.847 on the test set (two of three
runs above the 0.85 target) and 0.884 on the held-out set. The deployed application
meets the latency objective under normal provider conditions (first event p95 0.97 s, turn p95
10.7 s) at about USD 0.012 per question, and is reproducible from a tagged commit through the
continuous-deployment pipeline.

Three findings carry beyond this project. First, a code check of numbers and claims is cheap and
catches the errors that are easy to verify, but most remaining incorrect answers come from a wrong
query plan that passes every check; a confidence signal built only from the checks cannot see them,
which is why the badge is shown as a label with reasons and not as a probability. Second, a small
fine-tuned decision model (Kev-0.8B) can replace a hosted classifier on a narrow decision at equal
accuracy and good calibration, but it needs a GPU to serve interactively, which a free-tier
deployment does not provide. Third, the largest reliability gains came from the evaluation
discipline itself: written expected-action rules, validated gold, error categories reported
separately and paired comparisons on frozen items.

### 9.2 Limitations

- **Coverage.** Fourteen tables, frozen at the dates of the data release; questions outside them
  are declined or answered by a search of the catalogue.
- **Plan errors.** A wrong period, place or indicator chosen by the model is not detected by the
  checks when the resulting query is valid; these are the main remaining incorrect answers.
- **Held-out evidence.** The held-out set was written after the fixes by the integration track; a
  set written fully blind to the agent is future work.
- **Deployment.** One VM, no redundancy (containers restart on failure and the API has a health
  check, but a VM or zone outage takes the site down); Kev is not hosted (no GPU quota on the
  trial account), so the deployment routes with Jev and its end-to-end accuracy is not measured
  (Section 8.1); conversation memory, the run log and the limit counters are SQLite files on the
  VM, so they survive restarts and are shared by API workers on the VM, but not across machines
  (`deployment/README.md`, Section 10).
- **Unfamiliar data and questions.** The agent covers 14 curated tables. A wrong indicator, place
  or period chosen by the model gives a wrong answer even when the SQL is valid, and robustness has
  been measured only on items written by the team (the held-out set) and not on refreshed tables.
- **Language.** English questions with Indian place names and some Hinglish; Hindi and code-mixed
  questions were not evaluated systematically.

### 9.3 Future work

1. **Plan verification.** Compare the resolved plan with the question before execution (a second
   reading by a small model, or rules for period and place words), the main source of remaining
   errors and of the badge's over-confidence. A Jev verifier for these plan errors would keep the
   rule checks first, be calibrated on 150-200 hand-labelled answers fitted on development
   answers only, and be adopted only if it raises the precision of released answers on a held-out
   set with at least 40 wrong answers (the zero-shot attempt, Section 7.10, had 15). The procedure
   and a labelling sheet of 200 development answers are prepared
   (`scripts/m6fb_jev_verifier.py`, `data/labels/verifier_m6fb/`).
2. **An LLM judge that meets the adoption rule.** Experiment E4 planned an LLM judge. One was built
   after the submission and run once on the 50 rated answers (Section 7.10); it agreed with each
   rater less than the raters agree with each other and was not adopted, so wording, interpretation
   and usefulness are judged only by the two raters. A revised judge, tuned on development answers
   only and adopted under the same rule, would allow larger rated samples (O2 and O8 were rated on
   30 rows, not the planned 100).
3. **Ablations.** One-at-a-time removal of the v5 checks, reference data and abstention fixes
   (experiment E5), to separate the effect of each mechanism (O7).
4. **Hosting Kev and extending it to the tool decision.** A GPU endpoint (one T4, or Cloud Run with
   a GPU scaling to zero) would let the deployment run the evaluated configuration; the joint
   tool-and-domain checkpoint reached 0.960 on the domain decision and is the starting point.
5. **Calibration on a refreshed split.** Refit the decision models' temperatures and the badge on a
   calibration split with code-mixed questions and follow-ups (the planned v6 procedure).
6. **More tables and fresher data.** The configuration-driven pipeline adds a table through a
   source configuration and a data contract; the catalogue, cards and evaluation items follow.
7. **Operations.** For more than one machine: conversation memory, run log and limit counters in a
   shared database (Postgres is already in the stack) instead of SQLite files, and two VMs or a
   managed instance group behind a load balancer; alerts from `GET /api/metrics` sent to a
   notification channel instead of the system log; tracing of production turns for drift.
8. **Unfamiliar questions and refreshed data.** A test set written fully blind to the agent, by
   people outside the team, and a re-run of the evaluation after the tables are refreshed from
   data.gov.in, to measure robustness beyond the curated catalogue.

### 9.4 Changes after submission

Three faults found after the code freeze were fixed on the branch `feature/m6-feedback-backlog`;
they are not part of the evaluated system, whose results all come from `m6-freeze-4`
(`CHANGELOG.md`, "Unreleased"). A comparison of one place over several years drew no chart (the
single-valued place column was taken as the category); it is now drawn by period, which changes 7
of 605 recorded chart decisions, all from a table to a bar the chart rubric accepts
(`scripts/m6fb_chart_rule_impact.py`). On follow-up turns the routing models were shown no
earlier request or tool; the context is now filled in the format of Kev's training data. A request
for a measure the catalogue does not hold, where a close but different measure is held (an
employment rate against the unemployment rate), was declined without an offer; the decline now
says the measures differ and offers the held table, which a "yes" selects.

One live run of v5 with these changes (and the five-turn window of Section 9.5) was compared with the
three frozen runs (`python scripts/m6fb_regression.py`, output
`outputs/reports/m6_feedback/regression.md`; USD 2.71). It stays inside their range: success 0.800
on the 140 test items (frozen runs 0.793-0.829) and 0.795 on the 39 held-out items (0.795-0.846);
abstention precision 0.854 and 0.833; follow-up items 13 of 15 right (13 in every frozen run);
expected declines 13 of 16 (12-13); answers with a chart 29 of 34 right (29-31). One run cannot show
a difference of the size the changes could make, so the run shows no regression, not an
improvement. Across both sets, 13 declines now offer a table (12 on the test items, 1 held-out). About half are
close measures (murders against violent crimes; deaths before the first birthday against the
infant mortality rate; jobless persons against the unemployment rate; a State crime rate against
the national rates); the rest are loose (the water table or tomorrow's rain against rainfall
history, wages against the unemployment rate, hospital beds against NFHS indicators). The reply
says the measures differ in each case, so no answer is replaced, but the rule for offering a table
should be made stricter (only the same measure at another place, period or level, or a measure
that contains the asked one) and checked on development items.

### 9.5 Response to the final project review

The final review (December 2026) found that the application does what it is meant to do and asked
for two improvements and named five remaining gaps. The changes are on the branch
`feature/m6-feedback-backlog`, after the evaluated code freeze (`CHANGELOG.md`, "Unreleased").

| # | Review point | Response | Evidence |
| --- | --- | --- | --- |
| 1 | Conversations limited to two turns; increase to five | The memory kept five turns and the intent model saw them, but descriptions and explanations were given only the last two. The window is now one setting (`limits.history_turns: 5`, `configs/agent.yaml`) used for memory, intent, descriptions and explanations; the page numbers the turns and says how many are used | `tests/test_review_feedback.py` (a sixth turn sees the five before it) |
| 2 | Clickable domain tags with what each domain holds | Tags Labour, Agriculture, Rainfall, Prices and Economy, Health and Crime at the top of the page; each opens the tables of the domain with their measures and units, the attributes that split them (crop, season, sector ...), the periods covered and the places at each level, plus example questions. The description is built by code from the published tables (`tools/domain_guide.py`, `GET /api/domains`, `configs/domains.yaml`), so it always matches the data | `docs/figures/m6/09_domain_tags.png`; tests: all 14 tables are under a tag |
| 3 | Evaluated (Kev) and deployed (Jev) configurations differ | Stated in Sections 8.1 and 9.2 with the component-level evidence (domain decision: equal on human labels, Jev slightly better inside the agent and on hard messages); the end-to-end accuracy of the deployed configuration is stated as not measured | Sections 6.3, 8.1 |
| 4 | One VM without redundancy | Containers restart on failure; the API now has a Docker health check that covers the warm-up; recovery is a restart or a redeployment of a commit, with the local stack as fallback. Redundancy (a second VM or a managed instance group) remains future work | `docker-compose.yml`, `deployment/README.md` Sections 6 and 10 |
| 5 | Conversation state and rate limits in memory | Conversation memory and the run log were already SQLite files on the API's volume (kept across restarts); the rate-limit and daily-cap counters, which lived in process memory, are now in a SQLite file too, shared by every API worker on the VM and kept across restarts. A database shared across machines remains future work | `app/api/limits.py`; tests: two workers share one count, a restart keeps it |
| 6 | Monitoring of failures, response times and model usage | `GET /api/metrics?hours=N` summarises the run log: outcomes and failure causes, deadline hits, turn and first-event latency (p50, p95), model calls, tokens and cost, routing backends, and which objective thresholds the window breaks; `deployment/check_health.sh` checks liveness and these thresholds from cron and writes OK or ALERT lines to the system log | `src/analyst/monitoring.py`; tests |
| 7 | Unfamiliar data and questions; plan errors with valid SQL | Stated as a limitation (Section 9.2); future work 1 (plan verification) and 8 (a blind test set and refreshed tables) | Section 9.3 |


## 10. References

Items 1-39 are the verified reference list of the Milestone 1 report (links opened on 21 and 22
October 2026; items 5, 7-11, 21 and 22 are vendor or project documents whose performance figures
are self-reported). Items 40-50 were added for methods used in Milestones 2-6.

1. Guo, C. et al. (2017). [On Calibration of Modern Neural Networks](https://arxiv.org/abs/1706.04599). ICML 2017.
2. Kadavath, S. et al. (2022). [Language Models (Mostly) Know What They Know](https://arxiv.org/abs/2207.05221). arXiv:2207.05221.
3. Zheng, L. et al. (2023). [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685). NeurIPS 2023 Datasets and Benchmarks.
4. Verga, P. et al. (2024). [Replacing Judges with Juries: Evaluating LLM Generations with a Panel of Diverse Models](https://arxiv.org/abs/2404.18796). arXiv:2404.18796.
5. TypeSafe AI (2026). [Introducing System One Models and Jev](https://typesafe.ai/blog/introducing-system-one-models-and-jev). Vendor blog; early access.
6. TypeSafe AI. [API documentation: System One endpoint](https://docs.typesafe.ai/api); [OpenAPI schema](https://api.typesafe.ai/openapi.json).
7. [Kev: small open decision models on Qwen3.5](https://github.com/jaredpalmer/kev) (jaredpalmer/kev). Project README.
8. [Kev-0.8B model card](https://huggingface.co/jaredpalmer/kev-0.8b). Hugging Face.
9. [Laya](https://pypi.org/project/laya/). Project documentation on PyPI.
10. Contrastive-LM. [CLM-v0.1-8B](https://huggingface.co/Contrastive-LM/CLM-v0.1-8B). Hugging Face model card.
11. CobuildX-AI. [RubriX-8B](https://huggingface.co/CobuildX-AI/RubriX-8B). Hugging Face model card.
12. Cobbe, K. et al. (2021). [Training Verifiers to Solve Math Word Problems](https://arxiv.org/abs/2110.14168). arXiv:2110.14168.
13. Lightman, H. et al. (2023). [Let's Verify Step by Step](https://arxiv.org/abs/2305.20050). arXiv:2305.20050.
14. Geifman, Y. and El-Yaniv, R. (2017). [Selective Classification for Deep Neural Networks](https://arxiv.org/abs/1705.08500). arXiv:1705.08500.
15. Wen, B. et al. (2025). [Know Your Limits: A Survey of Abstention in Large Language Models](https://arxiv.org/abs/2407.18418). TACL 2025; arXiv:2407.18418.
16. Radhakrishnan, P. et al. (2024). [Knowing When to Ask: Bridging Large Language Models and Data](https://arxiv.org/abs/2409.13741) (DataGemma). arXiv:2409.13741.
17. Huang, Y. et al. (2024). [DA-Code: Agent Data Science Code Generation Benchmark for Large Language Models](https://arxiv.org/abs/2410.07331). EMNLP 2024.
18. Hu, X. et al. (2024). [InfiAgent-DABench: Evaluating Agents on Data Analysis Tasks](https://arxiv.org/abs/2401.05507). arXiv:2401.05507.
19. Khattab, O. et al. (2023). [DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines](https://arxiv.org/abs/2310.03714). arXiv:2310.03714.
20. Agrawal, L. A. et al. (2025). [GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning](https://arxiv.org/abs/2507.19457). ICLR 2026 (Oral, per arXiv).
21. Snowflake (14 August 2024). [Snowflake Cortex Analyst: Behind the Scenes](https://www.snowflake.com/en/engineering-blog/snowflake-cortex-analyst-behind-the-scenes/). Vendor blog.
22. Databricks. [Genie documentation](https://docs.databricks.com/aws/en/genie/). Vendor documentation.
23. Press Information Bureau, MoSPI (6 February 2026). [NSO Launches MCP Server to Make Government Data AI Ready](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2224472&reg=3&lang=1).
24. Press Information Bureau, MoSPI (23 March 2026). [Government has introduced a Model Context Protocol server to facilitate linking of Artificial Intelligence tools with Official Statistical databases](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2243781&reg=3&lang=2).
25. Open Government Data (OGD) Platform India. [Home page statistics](https://www.data.gov.in/) (accessed 22 October 2026).
26. Open Government Data Platform India. [Government Open Data License - India](https://www.data.gov.in/Godl).
27. National Statistics Office, MoSPI. [Unit-level data of PLFS, monthly (April to December 2025)](https://microdata.gov.in/nada/index.php/catalog/291). Online Microdata Library.
28. Google Cloud. [Free Google Cloud features and trial offer](https://docs.cloud.google.com/free/docs/free-cloud-features).
29. Chen, L., Zaharia, M. and Zou, J. (2023). [FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance](https://arxiv.org/abs/2305.05176). arXiv:2305.05176.
30. Ong, I. et al. (2024). [RouteLLM: Learning to Route LLMs with Preference Data](https://arxiv.org/abs/2406.18665). arXiv:2406.18665.
31. Ross, H., Mahabaleshwarkar, A. S. and Suhara, Y. (2025). [When2Call: When (not) to Call Tools](https://arxiv.org/abs/2504.18851). NAACL 2025.
32. Yao, S. et al. (2023). [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629). ICLR 2023.
33. Yu, T. et al. (2018). [Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task](https://arxiv.org/abs/1809.08887). EMNLP 2018.
34. Li, J. et al. (2023). [Can LLM Already Serve as A Database Interface? A BIg Bench for Large-Scale Database Grounded Text-to-SQLs](https://arxiv.org/abs/2305.03111). NeurIPS 2023; arXiv:2305.03111.
35. Pourreza, M. and Rafiei, D. (2023). [DIN-SQL: Decomposed In-Context Learning of Text-to-SQL with Self-Correction](https://arxiv.org/abs/2304.11015). NeurIPS 2023; arXiv:2304.11015.
36. Talaei, S. et al. (2024). [CHESS: Contextual Harnessing for Efficient SQL Synthesis](https://arxiv.org/abs/2405.16755). Preprint; arXiv:2405.16755.
37. Lewis, P. et al. (2020). [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401). NeurIPS 2020; arXiv:2005.11401.
38. Karpukhin, V. et al. (2020). [Dense Passage Retrieval for Open-Domain Question Answering](https://arxiv.org/abs/2004.04906). EMNLP 2020; arXiv:2004.04906.
39. Yuksekgonul, M. et al. (2024). [TextGrad: Automatic "Differentiation" via Text](https://arxiv.org/abs/2406.07496). arXiv:2406.07496.
40. Hu, E. J. et al. (2022). [LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685). ICLR 2022; arXiv:2106.09685.
41. Warner, B. et al. (2024). [Smarter, Better, Faster, Longer: A Modern Bidirectional Encoder for Fast, Memory Efficient, and Long Context Finetuning and Inference](https://arxiv.org/abs/2412.13663) (ModernBERT). arXiv:2412.13663.
42. Xiao, S. et al. (2023). [C-Pack: Packaged Resources To Advance General Chinese Embedding](https://arxiv.org/abs/2309.07597) (BGE embedding models). arXiv:2309.07597.
43. Raasveldt, M. and Mühleisen, H. (2019). [DuckDB: an Embeddable Analytical Database](https://doi.org/10.1145/3299869.3320212). SIGMOD 2019 (demonstration).
44. LangChain. [LangGraph documentation](https://langchain-ai.github.io/langgraph/). Project documentation.
45. Naeini, M. P., Cooper, G. F. and Hauskrecht, M. (2015). [Obtaining Well Calibrated Probabilities Using Bayesian Binning](https://ojs.aaai.org/index.php/AAAI/article/view/9602). AAAI 2015 (expected calibration error).
46. Cohen, J. (1960). A Coefficient of Agreement for Nominal Scales. *Educational and Psychological Measurement*, 20(1), 37-46.
47. McNemar, Q. (1947). Note on the Sampling Error of the Difference between Correlated Proportions or Percentages. *Psychometrika*, 12(2), 153-157.
48. Wilson, E. B. (1927). Probable Inference, the Law of Succession, and Statistical Inference. *Journal of the American Statistical Association*, 22(158), 209-212.
49. Efron, B. (1979). Bootstrap Methods: Another Look at the Jackknife. *The Annals of Statistics*, 7(1), 1-26.
50. Ministry of Home Affairs, Government of India. Zonal Councils (States Reorganisation Act, 1956, Section 15); North Eastern Council Act, 1971 (amended 2002); Official Languages (Use for Official Purposes of the Union) Rules, 1976 (sources of `configs/reference/regions.csv`).

Dataset sources (14 data.gov.in resources, publishers and versions) are listed in
`docs/LICENSES.md`, Section 2, rather than repeated here.
