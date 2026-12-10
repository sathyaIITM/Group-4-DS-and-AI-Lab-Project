# Evidence and data provenance: Which State recorded the most violent crimes in 2023?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `cead32d5-f480-496f-b28d-4bdb8c4c8dbe`, built 2026-12-10 07:56 UTC.

## Source (P1)
- **NCRB violent crimes (incidence) by State/UT, 2021-2023**, National Crime Records Bureau (via data.gov.in)
- Source table: State/UT-wise Violent Crimes (Incidence and Crime Rate) from 2021 to 2023
- Dataset `ncrb_violent_crimes_state`, table `obs_ncrb_violent_crimes_state`, version `1.0.0+a106fe32`
- Retrieved 2026-11-17; raw file SHA-256 `a106fe328b5f08b571755f540a6887cfd75ea83af509615a36b3b1828d79aa00`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Violent crimes, incidence (`violent_crime_count`, count)
- Area: every state
- Period: 2023 (2023-01-01 to 2023-12-31)

## Filters and calculations (P3)
- `rk <= 1`
- `indicator_id = 'violent_crime_count'`
- `geo_level = 'state'`
- `period_type = 'calendar_year'`
- `period_start = CAST('2023-01-01' AS DATE)`
- `period_end = CAST('2023-12-31' AS DATE)`
- `quality_flag <> 'implausible'`
- `NOT value IS NULL`
- `is_total_row = FALSE`
- Aggregation: `RANK()`
- Ordered by: `value DESC`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM (SELECT *, RANK() OVER (ORDER BY value DESC) AS rk FROM obs_ncrb_violent_crimes_state WHERE indicator_id = 'violent_crime_count' AND geo_level = 'state' AND (period_type = 'calendar_year' AND period_start = DATE '2023-01-01' AND period_end = DATE '2023-12-31') AND quality_flag <> 'implausible' AND value IS NOT NULL AND is_total_row = false) WHERE rk <= 1 ORDER BY value DESC
```
_State or UT with the highest violent crime count in 2023_

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Bihar | 2023 | violent_crime_count | 52165.0 | count | reported |

## Missing data, quality flags and limitations (P5)
- Rows used: 36; flags: reported: 36
- Table caveat: Violent crimes only (a subset of total cognizable crimes), as defined by NCRB.
- Table caveat: Counts registered cases; a change over time can reflect registration as well as crime.
- Table caveat: Counts are not adjusted for population; compare States with care.
- Table caveat: Calendar years 2021 to 2023.

## Comparison set (P6), by `geo_name`
```sql
SELECT geo_name, geo_level, period_label, indicator_id, value, quality_flag FROM obs_ncrb_violent_crimes_state WHERE indicator_id IN ('violent_crime_count') AND geo_level = 'state' AND ((period_start >= TIMESTAMP '2023-01-01' AND period_start <= TIMESTAMP '2023-12-31')) AND NOT coalesce(is_total_row, FALSE) ORDER BY value DESC NULLS LAST, geo_name LIMIT 101
```

| in answer | geo_name | geo_level | period_label | indicator_id | value | quality_flag |
|---|---|---|---|---|---|---|
| yes | Bihar | state | 2023 | violent_crime_count | 52165.0 | reported |
|  | Uttar Pradesh | state | 2023 | violent_crime_count | 49453.0 | reported |
|  | West Bengal | state | 2023 | violent_crime_count | 46838.0 | reported |
|  | Maharashtra | state | 2023 | violent_crime_count | 46249.0 | reported |
|  | Odisha | state | 2023 | violent_crime_count | 31749.0 | reported |
|  | Madhya Pradesh | state | 2023 | violent_crime_count | 27927.0 | reported |
|  | Rajasthan | state | 2023 | violent_crime_count | 24659.0 | reported |
|  | Karnataka | state | 2023 | violent_crime_count | 17902.0 | reported |
|  | Haryana | state | 2023 | violent_crime_count | 14726.0 | reported |
|  | Manipur | state | 2023 | violent_crime_count | 14427.0 | reported |
|  | Jharkhand | state | 2023 | violent_crime_count | 12374.0 | reported |
|  | Assam | state | 2023 | violent_crime_count | 11552.0 | reported |
|  | Tamil Nadu | state | 2023 | violent_crime_count | 11302.0 | reported |
|  | Delhi | state | 2023 | violent_crime_count | 11072.0 | reported |
|  | Kerala | state | 2023 | violent_crime_count | 10255.0 | reported |
|  | Telangana | state | 2023 | violent_crime_count | 10069.0 | reported |
|  | Gujarat | state | 2023 | violent_crime_count | 8976.0 | reported |
|  | Chhattisgarh | state | 2023 | violent_crime_count | 8602.0 | reported |
|  | Andhra Pradesh | state | 2023 | violent_crime_count | 6432.0 | reported |
|  | Punjab | state | 2023 | violent_crime_count | 6193.0 | reported |
|  | Uttarakhand | state | 2023 | violent_crime_count | 3570.0 | reported |
|  | Jammu and Kashmir | state | 2023 | violent_crime_count | 2446.0 | reported |
|  | Himachal Pradesh | state | 2023 | violent_crime_count | 1869.0 | reported |
|  | Tripura | state | 2023 | violent_crime_count | 1541.0 | reported |
|  | Meghalaya | state | 2023 | violent_crime_count | 483.0 | reported |
|  | Arunachal Pradesh | state | 2023 | violent_crime_count | 454.0 | reported |
|  | Chandigarh | state | 2023 | violent_crime_count | 385.0 | reported |
|  | Goa | state | 2023 | violent_crime_count | 363.0 | reported |
|  | Puducherry | state | 2023 | violent_crime_count | 247.0 | reported |
|  | Mizoram | state | 2023 | violent_crime_count | 173.0 | reported |
|  | Nagaland | state | 2023 | violent_crime_count | 146.0 | reported |
|  | Dadra and Nagar Haveli and Daman and Diu | state | 2023 | violent_crime_count | 138.0 | reported |
|  | Andaman and Nicobar Islands | state | 2023 | violent_crime_count | 122.0 | reported |
|  | Sikkim | state | 2023 | violent_crime_count | 107.0 | reported |
|  | Ladakh | state | 2023 | violent_crime_count | 16.0 | reported |
|  | Lakshadweep | state | 2023 | violent_crime_count | 5.0 | reported |

## Numbers in the answer (P7): 1 traced, 0 not traced
- "52165.0": result row 0, column `value`
