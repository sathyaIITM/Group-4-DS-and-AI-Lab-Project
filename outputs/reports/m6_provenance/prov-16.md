# Evidence and data provenance: What share of pregnant women in Belgaum district are anaemic?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `3d8e7dea-d8d0-498d-aff2-aa826d7ff26d`, built 2026-12-10 07:56 UTC.

## Source (P1)
- **NFHS-5 district factsheet indicators, 2019-2021**, IIPS and Ministry of Health and Family Welfare (via data.gov.in)
- Source table: India Districts Factsheet Data
- Dataset `nfhs5_district_indicators`, table `obs_nfhs5_district_indicators`, version `1.0.1+de06b72f`
- Retrieved 2026-10-29; raw file SHA-256 `de06b72f241fa9734676677a15941b93b890009b1c0f88be655b07e8a853a689`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Pregnant women age 15-49 years who are anaemic (<11.0 g/dl)22 (%) (`nfhs5_pregnant_women_age_15_49_years_who_are_anaemic_11_0_g_dl_22_ebaddc39`, percent)
- Area: Belgaum
- Period: 2019-2021 (2019-01-01 to 2021-12-31), LATEST_PERIOD

## Filters and calculations (P3)
- `indicator_id = 'nfhs5_pregnant_women_age_15_49_years_who_are_anaemic_11_0_g_dl_22_ebaddc39'`
- `geo_name = 'Belgaum'`
- `geo_state = 'Karnataka'`
- `period_type = 'survey_round'`
- `period_start >= CAST('2019-01-01' AS DATE)`
- `period_end <= CAST('2021-12-31' AS DATE)`
- `quality_flag <> 'implausible'`
- `is_total_row = FALSE`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag, geo_state FROM obs_nfhs5_district_indicators WHERE indicator_id = 'nfhs5_pregnant_women_age_15_49_years_who_are_anaemic_11_0_g_dl_22_ebaddc39' AND geo_name = 'Belgaum' AND geo_state = 'Karnataka' AND period_type = 'survey_round' AND period_start >= DATE '2019-01-01' AND period_end <= DATE '2021-12-31' AND quality_flag <> 'implausible' AND is_total_row = false
```
_Pregnant women age 15-49 years who are anaemic (<11.0 g/dl) in Belgaum district during 2019-2021_

| geo_name | period_label | indicator_id | value | unit | quality_flag | geo_state |
|---|---|---|---|---|---|---|
| Belgaum | 2019-2021 | nfhs5_pregnant_women_age_15_49_years_who_are_anaemic_11_0_g_dl_22_ebaddc39 | 40.0 | percent | low_sample_estimate | Karnataka |

## Missing data, quality flags and limitations (P5)
- Rows used: 1; flags: low_sample_estimate: 1
- low_sample_estimate: Published with a caveat: the estimate rests on few survey cases (marked by NFHS-5).
- Flagged: Belgaum, 2019-2021, nfhs5_pregnant_women_age_15_49_years_who_are_anaemic_11_0_g_dl_22_ebaddc39: low_sample_estimate (published as "-40")
- Table caveat: District estimates have wide sampling error; low-sample estimates are flagged, suppressed ones are empty.
- Table caveat: Eight district names occur in more than one State; the (State, district) pair identifies a district.
- Caveat: 1 value(s) a low-sample estimate.
- Assumption: No period named: the latest, 2019-2021.

## Numbers in the answer (P7): 1 traced, 0 not traced
- "40.0 percent": result row 0, column `value`
