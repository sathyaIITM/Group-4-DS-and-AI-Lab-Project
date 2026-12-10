# Evidence and data provenance: What was the total rainfall in Lakshadweep in 1903?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `6712cfb3-3ed6-425a-a3e2-83645254b3a7`, built 2026-12-10 07:56 UTC.

## Source (P1)
- **IMD rainfall (mm) by month, season and year for 36 meteorological sub-divisions**, India Meteorological Department, Ministry of Earth Sciences (via data.gov.in)
- Source table: Sub-divisional monthly rainfall, 1901-2017
- Dataset `imd_subdivision_monthly_rainfall`, table `obs_imd_subdivision_monthly_rainfall`, version `1.0.0+f655f42e`
- Retrieved 2026-10-23; raw file SHA-256 `f655f42e672001c09fbd68ca14041f7299c76883d7aa9167400a1f963948bbad`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Rainfall (`rainfall_mm`, mm)
- Area: Lakshadweep
- Period: 1903 (1903-01-01 to 1903-12-31)

## Filters and calculations (P3)
- `indicator_id = 'rainfall_mm'`
- `geo_code = 'subdivision:lakshadweep'`
- `period_type = 'calendar_year'`
- `period_start = CAST('1903-01-01' AS DATE)`
- `period_end = CAST('1903-12-31' AS DATE)`
- `quality_flag <> 'implausible'`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_imd_subdivision_monthly_rainfall WHERE indicator_id = 'rainfall_mm' AND geo_code = 'subdivision:lakshadweep' AND period_type = 'calendar_year' AND period_start = DATE '1903-01-01' AND period_end = DATE '1903-12-31' AND quality_flag <> 'implausible'
```
_Rainfall in Lakshadweep in calendar year 1903._

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Lakshadweep | 1903 | rainfall_mm |  | mm | missing_in_source |

## Missing data, quality flags and limitations (P5)
- Rows used: 17; flags: missing_in_source: 4, reported: 13
- missing_in_source: The publisher shows no value (a missing-value marker such as NA).
- Flagged: Lakshadweep, 1903-11, rainfall_mm: missing_in_source (published as "NA")
- Flagged: Lakshadweep, 1903-12, rainfall_mm: missing_in_source (published as "NA")
- Flagged: Lakshadweep, 1903, rainfall_mm: missing_in_source (published as "NA")
- Flagged: Lakshadweep, 1903-OND, rainfall_mm: missing_in_source (published as "NA")
- Table caveat: Sub-divisions are not States or districts; a State may hold several and none is aggregated.
- Table caveat: Seasons (jf, mam, jjas, ond) and the annual total are published values, stored as their own periods.
- Caveat: 1 value(s) not reported in the source.

## Numbers in the answer (P7): 0 traced, 0 not traced
