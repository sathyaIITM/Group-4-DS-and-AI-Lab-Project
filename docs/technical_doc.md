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

*(T3)*

---

## 4. Training summary

*(T3)*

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

*(T3)*

---

## 11. Future work and maintenance

*(T3)*
