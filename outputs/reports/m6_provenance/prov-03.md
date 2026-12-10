# Evidence and data provenance: What was the average unemployment rate across the North Eastern States in 2021-22?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `a489dd96-98d1-4c69-8462-c8a8b83546b6`, built 2026-12-10 07:55 UTC.

## Source (P1)
- **PLFS unemployment rate (%), usual status (ps+ss), persons aged 15+, by State/UT**, Ministry of Statistics and Programme Implementation (via Rajya Sabha answer on data.gov.in)
- Source table: State-wise unemployment rate (usual status), 2017-18 to 2021-22
- Dataset `plfs_state_ur_usual_status`, table `obs_plfs_state_ur_usual_status`, version `1.0.0+1c1b78de`
- Retrieved 2026-10-23; raw file SHA-256 `1c1b78de7d20ff7d75e40701fc3b940f0804c80032ba25bf79a78d1fb030b1a6`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Unemployment rate, usual status (ps+ss), persons aged 15+ (`ur_usual_ps_ss`, percent)
- Area: Arunachal Pradesh; Assam; Manipur; Meghalaya; Mizoram; Nagaland; Sikkim; Tripura
- Period: 2021-22 (2021-07-01 to 2022-06-30)

## Filters and calculations (P3)
- `indicator_id = 'ur_usual_ps_ss'`
- `geo_level = 'state'`
- `geo_name IN ('Arunachal Pradesh', 'Assam', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Sikkim', 'Tripura')`
- `period_type = 'survey_year'`
- `period_start = CAST('2021-07-01' AS DATE)`
- `period_end = CAST('2022-06-30' AS DATE)`
- `quality_flag <> 'implausible'`
- `is_total_row = FALSE`
- Derived `d1` (mean): sum of the inputs / number of inputs; A = 7.7 (Arunachal Pradesh, 2021-22, percent, reported, value); result 7.7  (ok)
- Derived `d2` (mean): sum of the inputs / number of inputs; A = 3.9 (Assam, 2021-22, percent, reported, value); result 3.9  (ok)
- Derived `d3` (mean): sum of the inputs / number of inputs; A = 9.0 (Manipur, 2021-22, percent, reported, value); result 9.0  (ok)
- Derived `d4` (mean): sum of the inputs / number of inputs; A = 2.6 (Meghalaya, 2021-22, percent, reported, value); result 2.6  (ok)
- Derived `d5` (mean): sum of the inputs / number of inputs; A = 5.4 (Mizoram, 2021-22, percent, reported, value); result 5.4  (ok)
- Derived `d6` (mean): sum of the inputs / number of inputs; A = 9.1 (Nagaland, 2021-22, percent, reported, value); result 9.1  (ok)
- Derived `d7` (mean): sum of the inputs / number of inputs; A = 1.6 (Sikkim, 2021-22, percent, reported, value); result 1.6  (ok)
- Derived `d8` (mean): sum of the inputs / number of inputs; A = 3.0 (Tripura, 2021-22, percent, reported, value); result 3.0  (ok)

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_plfs_state_ur_usual_status WHERE indicator_id = 'ur_usual_ps_ss' AND geo_level = 'state' AND geo_name IN ('Arunachal Pradesh', 'Assam', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Sikkim', 'Tripura') AND (period_type = 'survey_year' AND period_start = DATE '2021-07-01' AND period_end = DATE '2022-06-30') AND quality_flag <> 'implausible' AND is_total_row = false
```
_Unemployment rate by usual status for North Eastern States in 2021-22_

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Arunachal Pradesh | 2021-22 | ur_usual_ps_ss | 7.7 | percent | reported |
| Assam | 2021-22 | ur_usual_ps_ss | 3.9 | percent | reported |
| Manipur | 2021-22 | ur_usual_ps_ss | 9.0 | percent | reported |
| Meghalaya | 2021-22 | ur_usual_ps_ss | 2.6 | percent | reported |
| Mizoram | 2021-22 | ur_usual_ps_ss | 5.4 | percent | reported |
| Nagaland | 2021-22 | ur_usual_ps_ss | 9.1 | percent | reported |
| Sikkim | 2021-22 | ur_usual_ps_ss | 1.6 | percent | reported |
| Tripura | 2021-22 | ur_usual_ps_ss | 3.0 | percent | reported |

## Missing data, quality flags and limitations (P5)
- Rows used: 8; flags: reported: 8
- Table caveat: Survey years run July-June; a January-December figure cannot be derived from them.
- Table caveat: The All India row is a published figure, not the sum or average of the States.
- Assumption: the North Eastern States is read as North Eastern States: Arunachal Pradesh, Assam, Manipur, Meghalaya, Mizoram, Nagaland, Sikkim, Tripura.

## Numbers in the answer (P7): 8 traced, 0 not traced
- "7.7 percent": result row 0, column `value`
- "3.9 percent": result row 1, column `value`
- "9.0 percent": result row 2, column `value`
- "2.6 percent": result row 3, column `value`
- "5.4 percent": result row 4, column `value`
- "9.1 percent": result row 5, column `value`
- "1.6 percent": result row 6, column `value`
- "3.0 percent": result row 7, column `value`
