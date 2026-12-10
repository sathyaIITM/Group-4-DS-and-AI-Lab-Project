# Evidence and data provenance: Which State had the highest unemployment rate in 2021-22?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `2b351015-61b6-4f94-aff6-81802d9b83c0`, built 2026-12-10 07:55 UTC.

## Source (P1)
- **PLFS unemployment rate (%), usual status (ps+ss), persons aged 15+, by State/UT**, Ministry of Statistics and Programme Implementation (via Rajya Sabha answer on data.gov.in)
- Source table: State-wise unemployment rate (usual status), 2017-18 to 2021-22
- Dataset `plfs_state_ur_usual_status`, table `obs_plfs_state_ur_usual_status`, version `1.0.0+1c1b78de`
- Retrieved 2026-10-23; raw file SHA-256 `1c1b78de7d20ff7d75e40701fc3b940f0804c80032ba25bf79a78d1fb030b1a6`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Unemployment rate, usual status (ps+ss), persons aged 15+ (`ur_usual_ps_ss`, percent)
- Area: every state
- Period: 2021-22 (2021-07-01 to 2022-06-30)

## Filters and calculations (P3)
- `rk <= 1`
- `indicator_id = 'ur_usual_ps_ss'`
- `geo_level = 'state'`
- `period_type = 'survey_year'`
- `period_start = CAST('2021-07-01' AS DATE)`
- `period_end = CAST('2022-06-30' AS DATE)`
- `quality_flag <> 'implausible'`
- `NOT value IS NULL`
- `is_total_row = FALSE`
- Aggregation: `RANK()`
- Ordered by: `value DESC`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM (SELECT *, RANK() OVER (ORDER BY value DESC) AS rk FROM obs_plfs_state_ur_usual_status WHERE indicator_id = 'ur_usual_ps_ss' AND geo_level = 'state' AND (period_type = 'survey_year' AND period_start = DATE '2021-07-01' AND period_end = DATE '2022-06-30') AND quality_flag <> 'implausible' AND value IS NOT NULL AND is_total_row = false) WHERE rk <= 1 ORDER BY value DESC
```
_State or UT with the highest unemployment rate, usual status (ps+ss), persons aged 15+, in 2021-22_

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Lakshadweep | 2021-22 | ur_usual_ps_ss | 17.2 | percent | reported |

## Missing data, quality flags and limitations (P5)
- Rows used: 37; flags: missing_in_source: 1, reported: 36
- missing_in_source: The publisher shows no value (a missing-value marker such as NA).
- Flagged: Daman and Diu, 2021-22, ur_usual_ps_ss: missing_in_source (published as "NA")
- Table caveat: Survey years run July-June; a January-December figure cannot be derived from them.
- Table caveat: The All India row is a published figure, not the sum or average of the States.

## Comparison set (P6), by `geo_name`
```sql
SELECT geo_name, geo_level, period_label, indicator_id, value, quality_flag FROM obs_plfs_state_ur_usual_status WHERE indicator_id IN ('ur_usual_ps_ss') AND geo_level = 'state' AND ((period_start >= TIMESTAMP '2021-07-01' AND period_start <= TIMESTAMP '2022-06-30')) AND NOT coalesce(is_total_row, FALSE) ORDER BY value DESC NULLS LAST, geo_name LIMIT 101
```

| in answer | geo_name | geo_level | period_label | indicator_id | value | quality_flag |
|---|---|---|---|---|---|---|
| yes | Lakshadweep | state | 2021-22 | ur_usual_ps_ss | 17.2 | reported |
|  | Goa | state | 2021-22 | ur_usual_ps_ss | 12.0 | reported |
|  | Kerala | state | 2021-22 | ur_usual_ps_ss | 9.6 | reported |
|  | Nagaland | state | 2021-22 | ur_usual_ps_ss | 9.1 | reported |
|  | Haryana | state | 2021-22 | ur_usual_ps_ss | 9.0 | reported |
|  | Manipur | state | 2021-22 | ur_usual_ps_ss | 9.0 | reported |
|  | Andaman and Nicobar Islands | state | 2021-22 | ur_usual_ps_ss | 7.8 | reported |
|  | Uttarakhand | state | 2021-22 | ur_usual_ps_ss | 7.8 | reported |
|  | Arunachal Pradesh | state | 2021-22 | ur_usual_ps_ss | 7.7 | reported |
|  | Punjab | state | 2021-22 | ur_usual_ps_ss | 6.4 | reported |
|  | Chandigarh | state | 2021-22 | ur_usual_ps_ss | 6.3 | reported |
|  | Odisha | state | 2021-22 | ur_usual_ps_ss | 6.0 | reported |
|  | Bihar | state | 2021-22 | ur_usual_ps_ss | 5.9 | reported |
|  | Puducherry | state | 2021-22 | ur_usual_ps_ss | 5.8 | reported |
|  | Mizoram | state | 2021-22 | ur_usual_ps_ss | 5.4 | reported |
|  | Delhi | state | 2021-22 | ur_usual_ps_ss | 5.3 | reported |
|  | Dadra and Nagar Haveli | state | 2021-22 | ur_usual_ps_ss | 5.2 | reported |
|  | Jammu and Kashmir | state | 2021-22 | ur_usual_ps_ss | 5.2 | reported |
|  | Tamil Nadu | state | 2021-22 | ur_usual_ps_ss | 4.8 | reported |
|  | Rajasthan | state | 2021-22 | ur_usual_ps_ss | 4.7 | reported |
|  | Andhra Pradesh | state | 2021-22 | ur_usual_ps_ss | 4.2 | reported |
|  | Telangana | state | 2021-22 | ur_usual_ps_ss | 4.2 | reported |
|  | Himachal Pradesh | state | 2021-22 | ur_usual_ps_ss | 4.0 | reported |
|  | Assam | state | 2021-22 | ur_usual_ps_ss | 3.9 | reported |
|  | Maharashtra | state | 2021-22 | ur_usual_ps_ss | 3.5 | reported |
|  | West Bengal | state | 2021-22 | ur_usual_ps_ss | 3.4 | reported |
|  | Ladakh | state | 2021-22 | ur_usual_ps_ss | 3.3 | reported |
|  | Karnataka | state | 2021-22 | ur_usual_ps_ss | 3.2 | reported |
|  | Tripura | state | 2021-22 | ur_usual_ps_ss | 3.0 | reported |
|  | Uttar Pradesh | state | 2021-22 | ur_usual_ps_ss | 2.9 | reported |
|  | Meghalaya | state | 2021-22 | ur_usual_ps_ss | 2.6 | reported |
|  | Chhattisgarh | state | 2021-22 | ur_usual_ps_ss | 2.4 | reported |
|  | Madhya Pradesh | state | 2021-22 | ur_usual_ps_ss | 2.1 | reported |
|  | Gujarat | state | 2021-22 | ur_usual_ps_ss | 2.0 | reported |
|  | Jharkhand | state | 2021-22 | ur_usual_ps_ss | 2.0 | reported |
|  | Sikkim | state | 2021-22 | ur_usual_ps_ss | 1.6 | reported |
|  | Daman and Diu | state | 2021-22 | ur_usual_ps_ss |  | missing_in_source |

## Numbers in the answer (P7): 1 traced, 0 not traced
- "17.2 percent": result row 0, column `value`
