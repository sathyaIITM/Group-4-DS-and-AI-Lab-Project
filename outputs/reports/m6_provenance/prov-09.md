# Evidence and data provenance: Which State has the lowest urban labour force participation rate?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `5a1eb8dc-6f78-4129-a72d-30c5a4668a27`, built 2026-12-10 07:56 UTC.

## Source (P1)
- **PLFS labour force participation rate (%), current weekly status, urban areas, by State/UT, 2023-24**, Ministry of Statistics and Programme Implementation (via Rajya Sabha answer on data.gov.in)
- Source table: State/UT-wise LFPR according to current weekly status (CWS) for urban areas, PLFS 2023-24 (Rajya Sabha Session 267, Unstarred Question 2720, answered 24 March 2025; PLFS Annual Report 2023-24)
- Dataset `plfs_lfpr_urban_state`, table `obs_plfs_lfpr_urban_state`, version `1.0.0+3e347b0b`
- Retrieved 2026-11-05; raw file SHA-256 `3e347b0ba51f4864f331f98a358bd556d84e30cc96672a60c59aa34b694352c9`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Labour force participation rate, current weekly status, urban areas (`lfpr_cws_urban`, percent)
- Area: every state
- Period: 2023-24 (2023-07-01 to 2024-06-30), LATEST_PERIOD

## Filters and calculations (P3)
- `rk <= 1`
- `indicator_id = 'lfpr_cws_urban'`
- `geo_level = 'state'`
- `period_type = 'survey_round'`
- `period_start = CAST('2023-07-01' AS DATE)`
- `period_end = CAST('2024-06-30' AS DATE)`
- `quality_flag <> 'implausible'`
- `NOT value IS NULL`
- `is_total_row = FALSE`
- Aggregation: `RANK()`
- Ordered by: `value ASC`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM (SELECT *, RANK() OVER (ORDER BY value ASC) AS rk FROM obs_plfs_lfpr_urban_state WHERE indicator_id = 'lfpr_cws_urban' AND geo_level = 'state' AND (period_type = 'survey_round' AND period_start = DATE '2023-07-01' AND period_end = DATE '2024-06-30') AND quality_flag <> 'implausible' AND value IS NOT NULL AND is_total_row = false) WHERE rk <= 1 ORDER BY value ASC
```
_State or UT with the lowest urban labour force participation rate in 2023-24_

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Bihar | 2023-24 | lfpr_cws_urban | 30.5 | percent | reported |

## Missing data, quality flags and limitations (P5)
- Rows used: 36; flags: reported: 36
- Table caveat: Urban areas only; there is no rural or combined figure in this table.
- Table caveat: Current weekly status (CWS): a person counts as in the labour force if they worked or looked for work in the week before the survey. This differs from the usual-status unemployment table.
- Table caveat: One survey year only, July 2023 to June 2024; no trend can be drawn from this table.
- Table caveat: The All India row is a published figure, not the sum or average of the States.
- Assumption: No period named: the latest, 2023-24.

## Comparison set (P6), by `geo_name`
```sql
SELECT geo_name, geo_level, period_label, indicator_id, value, quality_flag FROM obs_plfs_lfpr_urban_state WHERE indicator_id IN ('lfpr_cws_urban') AND geo_level = 'state' AND ((period_start >= TIMESTAMP '2023-07-01' AND period_start <= TIMESTAMP '2024-06-30')) AND NOT coalesce(is_total_row, FALSE) ORDER BY value ASC NULLS LAST, geo_name LIMIT 101
```

| in answer | geo_name | geo_level | period_label | indicator_id | value | quality_flag |
|---|---|---|---|---|---|---|
| yes | Bihar | state | 2023-24 | lfpr_cws_urban | 30.5 | reported |
|  | Jharkhand | state | 2023-24 | lfpr_cws_urban | 33.0 | reported |
|  | Lakshadweep | state | 2023-24 | lfpr_cws_urban | 35.1 | reported |
|  | Uttar Pradesh | state | 2023-24 | lfpr_cws_urban | 35.3 | reported |
|  | Delhi | state | 2023-24 | lfpr_cws_urban | 35.8 | reported |
|  | Uttarakhand | state | 2023-24 | lfpr_cws_urban | 36.5 | reported |
|  | Haryana | state | 2023-24 | lfpr_cws_urban | 37.4 | reported |
|  | Goa | state | 2023-24 | lfpr_cws_urban | 38.7 | reported |
|  | Madhya Pradesh | state | 2023-24 | lfpr_cws_urban | 38.8 | reported |
|  | Puducherry | state | 2023-24 | lfpr_cws_urban | 39.1 | reported |
|  | Mizoram | state | 2023-24 | lfpr_cws_urban | 39.6 | reported |
|  | Kerala | state | 2023-24 | lfpr_cws_urban | 39.8 | reported |
|  | Rajasthan | state | 2023-24 | lfpr_cws_urban | 39.8 | reported |
|  | Tripura | state | 2023-24 | lfpr_cws_urban | 39.8 | reported |
|  | Andhra Pradesh | state | 2023-24 | lfpr_cws_urban | 40.4 | reported |
|  | Tamil Nadu | state | 2023-24 | lfpr_cws_urban | 40.6 | reported |
|  | Odisha | state | 2023-24 | lfpr_cws_urban | 40.8 | reported |
|  | Punjab | state | 2023-24 | lfpr_cws_urban | 40.9 | reported |
|  | Telangana | state | 2023-24 | lfpr_cws_urban | 41.0 | reported |
|  | Jammu and Kashmir | state | 2023-24 | lfpr_cws_urban | 41.3 | reported |
|  | Karnataka | state | 2023-24 | lfpr_cws_urban | 41.5 | reported |
|  | Maharashtra | state | 2023-24 | lfpr_cws_urban | 42.7 | reported |
|  | Gujarat | state | 2023-24 | lfpr_cws_urban | 42.9 | reported |
|  | Manipur | state | 2023-24 | lfpr_cws_urban | 43.2 | reported |
|  | Chandigarh | state | 2023-24 | lfpr_cws_urban | 43.3 | reported |
|  | Nagaland | state | 2023-24 | lfpr_cws_urban | 43.4 | reported |
|  | Assam | state | 2023-24 | lfpr_cws_urban | 43.8 | reported |
|  | West Bengal | state | 2023-24 | lfpr_cws_urban | 43.8 | reported |
|  | Chhattisgarh | state | 2023-24 | lfpr_cws_urban | 44.4 | reported |
|  | Arunachal Pradesh | state | 2023-24 | lfpr_cws_urban | 44.6 | reported |
|  | Ladakh | state | 2023-24 | lfpr_cws_urban | 45.0 | reported |
|  | Meghalaya | state | 2023-24 | lfpr_cws_urban | 45.0 | reported |
|  | Sikkim | state | 2023-24 | lfpr_cws_urban | 45.8 | reported |
|  | Andaman and Nicobar Islands | state | 2023-24 | lfpr_cws_urban | 46.1 | reported |
|  | Dadra and Nagar Haveli and Daman and Diu | state | 2023-24 | lfpr_cws_urban | 47.3 | reported |
|  | Himachal Pradesh | state | 2023-24 | lfpr_cws_urban | 50.6 | reported |

## Numbers in the answer (P7): 1 traced, 0 not traced
- "30.5 percent": result row 0, column `value`
