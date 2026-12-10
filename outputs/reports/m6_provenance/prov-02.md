# Evidence and data provenance: What was the average monthly rainfall in Kerala in 2017?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `b9e67b1f-9cc6-4c50-aaec-528a909c6e5b`, built 2026-12-10 07:55 UTC.

## Source (P1)
- **IMD rainfall (mm) by month, season and year for 36 meteorological sub-divisions**, India Meteorological Department, Ministry of Earth Sciences (via data.gov.in)
- Source table: Sub-divisional monthly rainfall, 1901-2017
- Dataset `imd_subdivision_monthly_rainfall`, table `obs_imd_subdivision_monthly_rainfall`, version `1.0.0+f655f42e`
- Retrieved 2026-10-23; raw file SHA-256 `f655f42e672001c09fbd68ca14041f7299c76883d7aa9167400a1f963948bbad`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Rainfall (`rainfall_mm`, mm)
- Area: Kerala
- Period: 2017 (2017-01-01 to 2017-12-31)

## Filters and calculations (P3)
- `indicator_id = 'rainfall_mm'`
- `geo_name = 'Kerala'`
- `period_type = 'calendar_year'`
- `period_start = CAST('2017-01-01' AS DATE)`
- `period_end = CAST('2017-12-31' AS DATE)`
- `quality_flag <> 'implausible'`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_imd_subdivision_monthly_rainfall WHERE indicator_id = 'rainfall_mm' AND geo_name = 'Kerala' AND period_type = 'calendar_year' AND period_start = DATE '2017-01-01' AND period_end = DATE '2017-12-31' AND quality_flag <> 'implausible'
```
_Annual rainfall in Kerala in 2017_

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Kerala | 2017 | rainfall_mm | 2664.9 | mm | reported |

## Missing data, quality flags and limitations (P5)
- Rows used: 17; flags: reported: 17
- Table caveat: Sub-divisions are not States or districts; a State may hold several and none is aggregated.
- Table caveat: Seasons (jf, mam, jjas, ond) and the annual total are published values, stored as their own periods.

## Numbers in the answer (P7): 1 traced, 0 not traced
- "2664.9": result row 0, column `value`
