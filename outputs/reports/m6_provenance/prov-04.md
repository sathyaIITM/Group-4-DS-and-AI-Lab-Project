# Evidence and data provenance: How many violent crimes were recorded in the five southern States in 2023?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `692c73b3-0ab7-4021-bc16-f58a54804113`, built 2026-12-10 07:55 UTC.

## Source (P1)
- **NCRB violent crimes (incidence) by State/UT, 2021-2023**, National Crime Records Bureau (via data.gov.in)
- Source table: State/UT-wise Violent Crimes (Incidence and Crime Rate) from 2021 to 2023
- Dataset `ncrb_violent_crimes_state`, table `obs_ncrb_violent_crimes_state`, version `1.0.0+a106fe32`
- Retrieved 2026-11-17; raw file SHA-256 `a106fe328b5f08b571755f540a6887cfd75ea83af509615a36b3b1828d79aa00`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Violent crimes, incidence (`violent_crime_count`, count)
- Area: Andhra Pradesh; Karnataka; Kerala; Tamil Nadu; Telangana
- Period: 2023 (2023-01-01 to 2023-12-31)

## Filters and calculations (P3)
- `indicator_id = 'violent_crime_count'`
- `geo_level = 'state'`
- `geo_name IN ('Andhra Pradesh', 'Karnataka', 'Kerala', 'Tamil Nadu', 'Telangana')`
- `period_type = 'calendar_year'`
- `period_start = CAST('2023-01-01' AS DATE)`
- `period_end = CAST('2023-12-31' AS DATE)`
- `quality_flag <> 'implausible'`
- `is_total_row = FALSE`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_ncrb_violent_crimes_state WHERE indicator_id = 'violent_crime_count' AND geo_level = 'state' AND geo_name IN ('Andhra Pradesh', 'Karnataka', 'Kerala', 'Tamil Nadu', 'Telangana') AND (period_type = 'calendar_year' AND period_start = DATE '2023-01-01' AND period_end = DATE '2023-12-31') AND quality_flag <> 'implausible' AND is_total_row = false
```
_Violent crime count for Andhra Pradesh, Karnataka, Kerala, Tamil Nadu, and Telangana in 2023_

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Andhra Pradesh | 2023 | violent_crime_count | 6432.0 | count | reported |
| Karnataka | 2023 | violent_crime_count | 17902.0 | count | reported |
| Kerala | 2023 | violent_crime_count | 10255.0 | count | reported |
| Tamil Nadu | 2023 | violent_crime_count | 11302.0 | count | reported |
| Telangana | 2023 | violent_crime_count | 10069.0 | count | reported |

## Missing data, quality flags and limitations (P5)
- Rows used: 5; flags: reported: 5
- Table caveat: Violent crimes only (a subset of total cognizable crimes), as defined by NCRB.
- Table caveat: Counts registered cases; a change over time can reflect registration as well as crime.
- Table caveat: Counts are not adjusted for population; compare States with care.
- Table caveat: Calendar years 2021 to 2023.
- Assumption: the five southern States is read as Five southern States: Andhra Pradesh, Karnataka, Kerala, Tamil Nadu, Telangana.

## Numbers in the answer (P7): 5 traced, 0 not traced
- "6,432.0": result row 0, column `value`
- "17,902.0": result row 1, column `value`
- "10,255.0": result row 2, column `value`
- "11,302.0": result row 3, column `value`
- "10,069.0": result row 4, column `value`
