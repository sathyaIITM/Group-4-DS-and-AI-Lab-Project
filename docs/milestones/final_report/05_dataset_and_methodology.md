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
