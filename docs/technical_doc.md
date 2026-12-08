# Technical documentation

A Self-Improving Analyst Agent for Indian Public Data. Procedural reference for developers and
evaluators: how to set up, what is inside, and how to reproduce every result. The narrative and
results are in the final project report (`docs/milestones/`).

| Section | Owner |
| --- | --- |
| 1. Environment setup | T4 |
| 2. Data pipeline | T1 |
| 3. Model architecture | T3 |
| 4. Training summary | T3 |
| 5. Evaluation summary | T3 |
| 6. Inference pipeline | T2 |
| 7. Deployment details | T4 |
| 8. System design considerations | T2 |
| 9. Error handling and monitoring | T4 |
| 10. Reproducibility checklist | T3 |
| 11. Future work and maintenance | T3 |

---

## 1. Environment setup

*(T4)*

---

## 2. Data pipeline

### 2.1 Sources

The catalogue holds 14 tables (723,169 observations) from the Open Government Data Platform
India (data.gov.in), all under the Government Open Data License - India. Publisher, resource id,
retrieval date, version and raw checksum of each table: [`LICENSES.md`](LICENSES.md), Section 2.

| Domain | Tables |
| --- | --- |
| Labour | `plfs_state_ur_usual_status` (unemployment rate, usual status, 2017-18 to 2021-22), `plfs_lfpr_urban_state` (urban LFPR, current weekly status, 2023-24) |
| Rainfall | `imd_subdivision_monthly_rainfall` (36 sub-divisions, 1901-2017), `imd_district_rainfall_normals` (1951-2000 averages) |
| Prices and economy | `cpi_all_india` (CPI base 2012, monthly, 2013-2023), `gsdp_per_capita_state` (2019-20 to 2023-24), `mandi_daily_prices` (one-day snapshot of 29 October 2026) |
| Agriculture | `crop_production_district` (area and production, 1997-98 to 2015-16), `msp_crops` (2013-14 to 2024-25) |
| Health | `nfhs5_district_indicators`, `nfhs5_state_factsheet` (NFHS-5, 2019-21), `srs_imr_state` (infant mortality, 2015-2019) |
| Crime | `ncrb_violent_crimes_state` (2021-2023), `ncrb_annual_crime_statistics` (national, 2022-2024) |

### 2.2 Where the data lives

| Location | Contents | In git |
| --- | --- | --- |
| `data/raw/` | Unmodified downloads | No (downloaded by script) |
| `data/processed/` | Published tables, `catalogue.json`, `dim_period.parquet`, quality reports | No (built by the pipeline; a frozen copy is shared as a zip on the team Drive) |
| `data/MANIFEST.md` | Row counts and SHA-256 of every raw and processed file, config version, code commit | Yes |
| `configs/sources/<dataset_id>.toml` | One configuration per table: columns, periods, places, units, missing markers, checks | Yes |
| `configs/reference/` | Reference lists used by the pipeline and the agent (Section 2.5) | Yes |
| `data/eval/`, `data/labels/`, `data/splits/` | Evaluation items, human labels, decision-model splits | Yes |

### 2.3 Processing

The pipeline is configuration-driven: one engine (`src/analyst/data/engine.py`) turns any raw
file plus its configuration into the published shape. Per table, a run:

1. reads the raw file and compares its headers with the approved snapshot;
2. parses every value: numbers (including lakh and crore), periods (to `period_start` and
   `period_end`; calendar, financial, July-June survey and agricultural years), places (to
   canonical names through `configs/reference/`), units;
3. assigns one `quality_flag` per value and records the rule that set it (`rule_ids`);
4. checks the release rules of the data contract (unique keys, units and flags on every value,
   valid periods, sum and order rules, no overlapping periods, facts in `catalogue.json` equal to
   facts recomputed from the files, identical checksums on a rerun);
5. compares the result with the live release and writes the differences to
   `outputs/review/<dataset_id>.csv` with severity `block`, `warn` or `info`;
6. publishes only if nothing blocks; otherwise the last good version stays live (exit code 2).

Published files per table (data contract v1.1, [`specs/data_contract_v1.md`](specs/data_contract_v1.md)):

| File | Contents |
| --- | --- |
| `obs_<d>.parquet` | One row per value: place (`geo_level`, `geo_code`, `geo_name`, `geo_state`, ... and the published spellings), period (`period_type`, `period_label`, `period_start`, `period_end`), `indicator_id`, categories, `value`, `unit`, `value_raw`, `quality_flag`, `rule_ids`, `source_row`. The agent queries these tables |
| `<d>.parquet` | The Milestone 2 shape of the same values (kept for the reference queries) |
| `<d>_quality_report.csv` | Row count and count of each flag |
| `catalogue.json` | Facts about every table, recomputed from the data: title, publisher, licence, version, checksum, indicators and units, places, periods, categories, flag counts, caveats |

Version of a table: `<config version>+<first 8 characters of the raw SHA-256>`. Every value can
be traced to its raw row through `source_row`.

### 2.4 Quality flags

| Flag | Meaning | Value kept |
| --- | --- | --- |
| `reported` | Published value; all checks passed | Yes |
| `missing_in_source` | The source shows a missing-value marker | No |
| `suppressed` | The publisher withheld the value (NFHS-5 `*`) | No |
| `unparsed` | Text the configuration does not recognise; never guessed | No |
| `low_sample_estimate` | Published with a caveat for few survey cases (NFHS-5) | Yes |
| `out_of_range`, `inconsistent`, `implausible` | Breaks a range, order or sum rule, or lies outside the believable band | Yes |
| `revised`, `provisional` | Marked so by the source | Yes |

The agent reports these flags with every answer: `src/analyst/evidence/quality.py`
(`summarise_quality`) counts the flags of the rows an answer uses, lists places and periods with
no rows and months missing inside a monthly window (for example CPI, April 2019), and adds the
table's caveats. It reads the data only; no model is involved.

### 2.5 Reference data

| File | Used for |
| --- | --- |
| `states.csv` | Canonical State and UT names (current and historical) |
| `place_aliases.csv`, `subdivision_aliases.csv` | Spelling variants, former names, market short names |
| `state_abbreviations.csv` | Abbreviations and short forms (UP, MP, TN, J&K, NCR, ...); ambiguous forms list every candidate State so the agent asks (rule D6c) |
| `regions.csv` | Region lists with their official source (North Eastern States, Zonal Councils, Official Languages Region A, Union Territories, five southern States); fixed lists map, others are offered as options (rule D6d) |
| `imd_subdivisions.csv` | The States covered by each IMD sub-division (every State and UT maps to at least one) |
| `duplicate_districts.csv` | District names shared by two States in a district-level table |
| `units.csv` | Base unit and factor of every catalogue unit (bales of 170 and 180 kg, tonnes, quintals, lakh, crore, ...) used by the number check |
| `query_glossary.csv` | Hindi and colloquial terms added to the retrieval query |

Helpers: `src/analyst/tools/places.py` (resolution), `src/analyst/tools/reference_data.py`
(abbreviations, regions, unit conversion). Check every file against the data:

```bash
python scripts/check_reference.py --out docs/specs/reference_check.md
```

### 2.6 Rebuild and verify

```bash
export DATA_GOV_IN_API_KEY=...            # free key from data.gov.in
python scripts/download_raw.py            # raw files into data/raw
python scripts/run_pipeline.py            # all 14 tables into data/processed
python scripts/run_pipeline.py --verify   # recompute catalogue facts from the files
python scripts/build_manifest.py          # compare checksums with data/MANIFEST.md
python scripts/check_reference.py         # reference files against the tables
python -m pytest
```

The Mandi resource is a rolling daily snapshot: a new download differs from the frozen version
(29 October 2026). For exact reproduction use the frozen `data/processed/` zip and compare its
checksums with `data/MANIFEST.md`. Adding a table, handling source changes and the review file:
[`scripts/README.md`](../scripts/README.md).

### 2.7 Known data limitations

- Many tables end before 2023 (crop production 2015-16, sub-division rainfall 2017), so "latest"
  answers can be old; the answer states the period.
- The Mandi table is a one-day snapshot.
- CPI has no rows for April 2019.
- GSDP covers 28 States and no Union Territories; 2023-24 is missing for six States.
- The SRS table reports Jammu and Kashmir including Ladakh as one row; PLFS reports Dadra and
  Nagar Haveli and Daman and Diu as two separate UTs (their pre-2020 status).
- NFHS-5 district values: 4,884 low-sample estimates and 4,132 suppressed values.

---

## 3. Model architecture

### 3.1 Components

```mermaid
flowchart TD
    Q[Question] --> SC[screen_request]
    SC --> RC[retrieve_catalogue_candidates: top 4 tables, BM25 and embedding ranks fused]
    RC --> RT[route_tool_and_domain]
    RT -->|domain: Kev-0.8B ep3_s2, temperature 3.652| ES{calibrated probability below 0.408?}
    ES -->|yes| JV[escalate_to_jev]
    ES -->|no| RD[resolve_routing_decision]
    JV --> RD
    RD --> CX[retrieve_context_and_examples: guidance cards, verified examples]
    CX --> IN[extract_query_intent: hosted LLM, structured output]
    IN --> RS[resolve_places_periods_units: reference files, codelists]
    RS --> CV[check_coverage]
    CV --> SQ[generate_sql_with_hosted_llm, validate_sql_with_sqlglot, bounded_sql_repair]
    SQ --> EX[execute_read_only_duckdb]
    EX --> DV[compute_derivations, deterministic_result_checks]
    DV --> EB[build_evidence_bundle]
    EB --> NR[narrate_from_result_only: hosted LLM]
    NR --> NC[verify_numbers_deterministically: number trace]
    NC --> CC[verify_claim_support_and_intent: claim check, v5]
    CC --> CF[calibrate_end_to_end_confidence: badge, v5]
    CF --> AN[assemble_answer_and_evidence_panel, select_chart_type, render_chart]
```

The graph has 36 nodes and ten outcomes (answer, chart, description, catalogue search,
explanation, clarifying question, decline with a logged data request, abstention, reported
failure, out-of-scope reply); every branch ends at `finalize_response`. The full graph with all
side exits is in [`specs/agent_graph.md`](specs/agent_graph.md); `python scripts/compile_graph.py`
writes the compiled graph as Mermaid to `docs/milestones/figures/agent_graph.mmd`.

| Component | Model or method | Where |
| --- | --- | --- |
| Catalogue retrieval | BM25 and `BAAI/bge-small-en-v1.5` embeddings (384 dimensions), fused by reciprocal rank (word overlap if the index cannot load); top 4 tables | `src/analyst/retrieval/`, `configs/agent.yaml` |
| Tool decision (which step next) | Jev, zero-shot, hosted; the hosted LLM as fallback | `configs/inference.yaml` |
| Domain decision (topic of the message) | Kev-0.8B `ep3_s2`, fine-tuned; escalated to Jev below the threshold; LLM fallback | `configs/model.yaml`, `configs/inference.yaml` |
| Intent, SQL, narration, clarifying questions | Gemini `gemini-3.5-flash-lite` on Vertex AI, temperature 0, JSON-schema output | `configs/model.yaml`, `configs/prompts/` |
| Place, period and unit resolution | Code: reference files, codelists, `dim_period` | `src/analyst/tools/` |
| SQL safety | sqlglot validation; DuckDB read-only, one thread, memory limit, 10 s timeout, 1,000-row cap, no external access | `src/analyst/tools/sql_runner.py` |
| Derived values | Code (percentage change, CAGR, inflation from an index, share, per capita, means) | `src/analyst/tools/calc.py` |
| Number check and trace | Code: rounding to the stated precision, scale words, mass units, recomputed changes | `src/analyst/tools/numbers.py` |
| Claim and intent check (v5) | Code: superlatives, direction, comparisons, places, periods | `src/analyst/tools/claims.py` |
| Confidence badge (v5) | Rules over the checks, data flags, assumptions and routing confidence | `src/analyst/tools/confidence.py` |
| Evidence and provenance | Code, from the execution record (no model) | `src/analyst/evidence/` |
| Chart | Rules over the result shape; Vega-Lite | `src/analyst/tools/charts.py` |

### 3.2 Kev-0.8B (domain decision)

Kev scores the options of a closed question (eight domain labels) given a router state (the top
4 catalogue candidates, the conversation context and the message).

| Item | Value |
| --- | --- |
| Base model | `Qwen/Qwen3.5-0.8B-Base`, revision `dc7cdfe2` |
| Warm start | `jaredpalmer/kev-0.8b@bf75a6a8` (released Kev-0.8B) |
| Adapter | LoRA rank 16, alpha 32, dropout 0.05, all linear modules; pointer head of dimension 256 |
| Output | Softmax over the options |
| Calibration | One temperature, 3.652, fitted by NLL on the calibration split |
| Cascade | Calibrated top probability below 0.408 is re-asked to Jev (set on the calibration split at a 5% error budget) |
| Serving | `scripts/serve_kev.sh models/checkpoints/ep3_s2` (fp32, port 8009); the client applies the temperature |
| Adoption gate | Accuracy within 3 points of Jev and ECE at most 0.10, on the human-labelled `dev_human` set |

### 3.3 Hosted language model

| Call | Prompt | Thinking level | Output cap (tokens) |
| --- | --- | --- | --- |
| Intent | `intent_gepa.v1` (v3, v4; GEPA-optimised) | low | 1,024 |
| SQL / repair | `sql.v3` / `sql_repair.v1` | minimal / low | 1,024 |
| Narration | `narrate.v2` | minimal | 2,000 |
| Clarifying question | `clarify.v3` | minimal | 150 |
| Decline, description | `decline.v1`, `describe.v1` | minimal | 800, 1,200 |

Temperature 0 throughout; request timeout 20 s. Prompts are versioned files in
`configs/prompts/`; `prompt_pins` in `configs/model.yaml` fixes the prompt of each agent version.

### 3.4 Run limits

From `configs/agent.yaml`: deadline 45 s per run; at most 8 LLM calls, 3 SQL generations, 2 SQL
repairs, 2 narrations, 2 clarifications, 1 resolution retry, 1 coverage recheck and 1 widened
search. No edge relies on the LangGraph recursion limit.

### 3.5 Versions

| Version | Adds |
| --- | --- |
| v0 | Hosted LLM for every step, no retrieval context |
| v1 | Guidance cards and verified examples |
| v2 | Routing on Jev; Milestone 5 fixes (places, periods, clarification, follow-ups) |
| v3 | Intent prompt optimised with GEPA |
| v4 | Kev-0.8B on the domain decision, cascade to Jev |
| v5 | Milestone 6: number trace with units and recomputed changes; claim and intent check; confidence badge; place resolution before coverage; clarification of missing groups and periods; provenance report; guardrails |

Backend chains per version: `configs/inference.yaml`; version ladder:
`python scripts/version_ladder.py`.

---

## 4. Training summary

Only the decision models are trained; the hosted LLM is used as provided, and its prompts are
optimised (GEPA) rather than its weights. Full detail: Milestone 4 report, Part B, and Milestone 5
report, Section 3 and Appendix J.

### 4.1 Data

| Split | Records | Labels | Use |
| --- | --- | --- | --- |
| `train.v2` | 1,876 (domain); 3,752 single-question records for the joint model | Written rules, paraphrases, teacher model | Training |
| `calibration.v2` | 322 | Rules and teacher, checked by hand | Temperature, cascade threshold, validation loss |
| `dev_synthetic.v2` | 355 | Rules and teacher, checked by hand | Checkpoint selection |
| `dev_human.v1` / v1.1 | 198 | Human: two labellers and an adjudicator; kappa 0.88 (domain), 0.70 (tool) | Test, scored once |
| `stress_v1` | 80 | Human | Hard cases (Hindi, Hinglish, typos, unfamiliar measures) |

Files: `data/splits/kev/`, `data/labels/`; hashes in `data/MANIFEST.md` and `configs/train.yaml`.

### 4.2 Served domain model `ep3_s2`

| Item | Value |
| --- | --- |
| Optimiser and schedule | AdamW, weight decay 0.01; OneCycle with 10% warm-up; gradient clipping at norm 1.0 |
| Learning rate, batch, epochs | 2e-5; batch 1 with gradient accumulation 8; 3 epochs |
| Loss | Cross-entropy over the options |
| Selection | Fixed in advance: temperature fitted on calibration, lowest `dev_synthetic` NLL after temperature (0.0187; seeds 0 and 1: 0.0237) |
| Hardware and time | One Tesla T4 (Kaggle), fp32; 53.9 minutes, 705 optimiser steps over 5,628 records (three epochs of 1,876), peak memory 6.8 GB |
| Result on `dev_human` | Accuracy 0.975 (Jev 0.970, zero-shot Kev 0.783), ECE 0.024; gate passed |
| Hard cases (`stress_v1`) | Accuracy 0.838 (Jev 0.925), ECE 0.117 |

### 4.3 Other training runs

| Study | Runs | Outcome |
| --- | --- | --- |
| Milestone 4 recipe search (one factor at a time from the default B0: epochs, learning rate, from the base model; three B0 seeds) | 8 | `ep3` (three epochs) selected |
| Joint tool and domain model (phase 2) | 2, then 6 in the parity cell | Served candidate `joint_lr4e-05_s1`: tool 0.798 on `dev_human` (Jev 0.763); cascade to Jev 0.833 (p = 0.016); no gain end to end, so tools stay on Jev |
| Kev against Laya under one matched protocol | 27 new runs (10.7 and 8.6 T4-hours) | Kev chosen per decision; Laya 0.955-0.965 on the domain decision, 0.64 on tools |
| GEPA prompt optimisation (v3) | 1 (300 metric calls) | Validation score 0.812 to 0.899; USD 3.35, 16 minutes |

Run records (setting, seed, session, wall time, hashes, scores): `outputs/reports/kev_runs/`,
`outputs/reports/parity_runs.md`, `models/registry.json`, `outputs/reports/gepa_v3.json`.

### 4.4 How to retrain

```bash
python -m analyst.models.kev_runs check-data         # local files against the recorded hashes
python -m analyst.models.kev_runs plan               # sessions and runs from configs/train.yaml
# run notebooks/kev_train_t4.ipynb on a Colab or Kaggle T4 (the notebook finds the data by hash)
scripts/score_kev_run.sh <run> models/checkpoints/<run>   # calibration, dev_synthetic, dev_human
python -m analyst.evaluation.decision_eval gate --decision domain ...   # gate against Jev
```

The protocol, including the selection rule that must be fixed before any run, is in
[`specs/kev_training_protocol.md`](specs/kev_training_protocol.md).

---

## 5. Evaluation summary

*(T3)*

---

## 6. Inference pipeline

*(T2)*

---

## 7. Deployment details

*(T4)*

---

## 8. System design considerations

*(T2)*

---

## 9. Error handling and monitoring

*(T4)*

---

## 10. Reproducibility checklist

| Item | Where |
| --- | --- |
| Python and packages | Python 3.12 or 3.13; `pip install -e ".[dev,retrieval,eval]"`; exact versions in `requirements.lock.txt` |
| Data | Frozen `data/processed/` (zip on the team Drive) or rebuilt with `scripts/download_raw.py` and `scripts/run_pipeline.py`; checksums in `data/MANIFEST.md` |
| Reference files | `configs/reference/`; checked by `python scripts/check_reference.py` |
| Configurations | `configs/agent.yaml` (limits, retrieval), `configs/model.yaml` (models, temperatures, prompt pins), `configs/inference.yaml` (backends, cascade, gate), `configs/train.yaml` (training runs, selection rules), `configs/confidence_badge.json` (badge table) |
| Prompts | `configs/prompts/*.md`, versioned; the version used per agent version is pinned in `configs/model.yaml` |
| Seeds | Data splits and GEPA split: seed 0; Kev runs: seeds 0-2 per recipe (recorded per run); bootstrap intervals: 10,000 resamples, seed 0 |
| Checkpoints | `models/checkpoints/<run>/` (not in git; weights hashes in `models/registry.json`); the served base and warm start are pinned by revision |
| Evaluation sets | `data/eval/` (development, test, blind, provenance demonstration); `data/labels/` (decision-model sets) |
| Run records | `outputs/predictions/*.jsonl` (one record per item: plan, SQL, result, checks, decisions, badge, number trace) |
| Scores and reports | `outputs/reports/` (force-added where cited) |

Hosted-model calls are not fully deterministic even at temperature 0; agent results are therefore
reported over repeated runs with their spread (final report, Section 7). Re-scoring saved run
records is deterministic and calls no model.

| Result | Command |
| --- | --- |
| Agent run on a set (live; spends cloud credit) | `python -m analyst.evaluation.e2e_eval run --live --yes --workers 1 --version v5 --experiment <name> --set <sets> --out outputs/predictions/<name>.jsonl` |
| Success, error categories, abstention precision | `python -m analyst.evaluation.e2e_eval score --scorer v3 --predictions <runs> --gold <sets> --out <report>` |
| Paired comparison of two versions | `python -m analyst.evaluation.e2e_eval compare --scorer v3 --a <runs> --b <runs> --gold <sets> --out <report>` |
| Error categories of the Milestone 5 runs | `python scripts/m6_error_categories.py` |
| Claim support (O2), by rule | `python scripts/m6_claim_support.py --runs <runs> --out <report>` |
| Confidence badge: fit on development, evaluate held out | `python scripts/m6_fit_badge.py fit ...`; `python scripts/m6_fit_badge.py evaluate ...` |
| Chart appropriateness (O8) | `python scripts/m6_chart_check.py --runs <runs> --out <report>` |
| Decision models | `python -m analyst.evaluation.decision_eval score|gate|cascade ...` |
| Reference files against the data | `python scripts/check_reference.py` |
| Tests | `python -m pytest` |

The commands behind every figure of the Milestone 5 report are in its Appendix F; those of the
final report are listed beside each table of its Section 7.

---

## 11. Future work and maintenance

*(T3)*
