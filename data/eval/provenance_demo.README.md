# Provenance demonstration set (`provenance_demo.v1.jsonl`)

**Purpose.** The demonstration set for the Evidence and Data Provenance Report, the engineering
enhancement required by the course team for Milestone 6 (checklist item P9). Each question is run
through the agent, and the report produced for it is checked: source and table, indicator, area
and period, filters and calculations, SQL and result, comparison set, quality flags and missing
data, and the tracing of every number in the answer.

**Categories (5 questions each).**

| Category | What it exercises |
| --- | --- |
| `aggregation` | Sums and averages over districts, months or a region list (rule D6d regions), with the formula and inputs |
| `comparison_ranking` | Highest, lowest, top five, two-State comparison; the full comparison set (P6), including rows the comparison leaves out |
| `missing_data` | A month absent from the table (CPI April 2019), `missing_in_source` values (GSDP 2023-24, black soyabean MSP, Lakshadweep 1903), and a period outside every table (NCRB 2019) |
| `quality_issue` | NFHS-5 `low_sample_estimate` and `suppressed` values; Mandi `implausible` prices, including one that would win a ranking; the one-day Mandi snapshot |

**Fields.** `id` (`prov-01` to `prov-20`), `question`, `category`, `dataset_id`,
`expected_action` (by the rule sheet in `README.md`; E14 for values missing in the source, E6 for
a period outside every table), `expected_flags` (count of each `quality_flag` in the rows the
answer uses), `expected_gap` (periods or places the answer must name as absent, or null),
`check_sql` (the query that confirms the flags and the gap), `notes` (the expected content and
the rule), `author`, `written_on`.

**How the flags were confirmed.** Each `check_sql` was run with DuckDB on
`data/processed/obs_<dataset_id>.parquet` (registered as the view `obs_<dataset_id>`), and
`expected_flags` was computed from its result, not written by hand. Gaps were confirmed by
listing the periods present (CPI: 131 months from January 2013 to December 2023, April 2019
absent; NCRB violent crimes: 2021-2023).

**Use.** T3 runs the set after the Milestone 6 code freeze (one run, live) and reports, per
category and overall: the share of numbers in the answers traced to a result cell or a derived
value; whether each expected flag and gap appears in the provenance report; and whether the
expected action was taken. The set is a demonstration and is not used to tune the agent.
