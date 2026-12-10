# Evidence and data provenance: How does Kerala's infant mortality rate compare with Bihar's in 2019?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `c30b3c86-2643-4b93-bdfc-addc6a63c2b7`, built 2026-12-10 07:55 UTC.

## Source (P1)
- **Infant mortality rate (deaths per 1,000 live births), Sample Registration System, by State/UT, 2015-2019**, Office of the Registrar General of India (via Rajya Sabha answer on data.gov.in)
- Source table: State/UT-wise infant mortality rate (IMR), 2015-2019 (Rajya Sabha Session 256, Unstarred Question 730)
- Dataset `srs_imr_state`, table `obs_srs_imr_state`, version `1.0.0+6cd4d712`
- Retrieved 2026-11-03; raw file SHA-256 `6cd4d7123cb87a7066158de0e29516711bdf7f475c844422a9add3147812fc39`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Infant mortality rate (SRS) (`imr_srs`, per_1000_live_births)
- Area: Kerala; Bihar
- Period: 2019 (2019-01-01 to 2019-12-31)

## Filters and calculations (P3)
- `indicator_id = 'imr_srs'`
- `geo_level = 'state'`
- `geo_name IN ('Kerala', 'Bihar')`
- `period_type = 'calendar_year'`
- `period_start = CAST('2019-01-01' AS DATE)`
- `period_end = CAST('2019-12-31' AS DATE)`
- `quality_flag <> 'implausible'`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_srs_imr_state WHERE indicator_id = 'imr_srs' AND geo_level = 'state' AND geo_name IN ('Kerala', 'Bihar') AND (period_type = 'calendar_year' AND period_start = DATE '2019-01-01' AND period_end = DATE '2019-12-31') AND quality_flag <> 'implausible'
```
_Infant mortality rate in Kerala and Bihar in 2019_

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Bihar | 2019 | imr_srs | 29.0 | per_1000_live_births | reported |
| Kerala | 2019 | imr_srs | 6.0 | per_1000_live_births | reported |

## Missing data, quality flags and limitations (P5)
- Rows used: 2; flags: reported: 2
- Table caveat: Infant mortality rate: deaths of babies under one year per 1,000 live births in the year.
- Table caveat: For smaller States and UTs, the value for a year is the average of three years ending in that year.
- Table caveat: Jammu and Kashmir includes Ladakh in every year (SRS reports them together). Dadra and Nagar Haveli and Daman and Diu are shown separately, as before their 2020 merger.
- Table caveat: This is the SRS rate, measured every year; it differs from the NFHS-5 survey figure for 2019-21 by design.
- Table caveat: The All India row is a published figure, not the sum or average of the States.

## Comparison set (P6), by `geo_name`
```sql
SELECT geo_name, geo_level, period_label, indicator_id, value, quality_flag FROM obs_srs_imr_state WHERE indicator_id IN ('imr_srs') AND geo_code IN ('state:kerala', 'state:bihar') AND ((period_start >= TIMESTAMP '2019-01-01' AND period_start <= TIMESTAMP '2019-12-31')) AND NOT coalesce(is_total_row, FALSE) ORDER BY value DESC NULLS LAST, geo_name LIMIT 101
```

| in answer | geo_name | geo_level | period_label | indicator_id | value | quality_flag |
|---|---|---|---|---|---|---|
| yes | Bihar | state | 2019 | imr_srs | 29.0 | reported |
| yes | Kerala | state | 2019 | imr_srs | 6.0 | reported |

## Numbers in the answer (P7): 1 traced, 0 not traced
- "29.0": result row 0, column `value`
