# Evidence and data provenance: What was the total wheat production of Punjab's districts in 2014-15?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `65413741-997e-4edc-990d-670c8a7cc7ea`, built 2026-12-10 07:54 UTC.

## Source (P1)
- **Area (hectares) and production of crops by district, season and crop year, 1997-98 to 2015-16**, Ministry of Agriculture and Farmers Welfare (via data.gov.in)
- Source table: District-wise, season-wise crop production statistics from 1997
- Dataset `crop_production_district`, table `obs_crop_production_district`, version `1.0.0+c0b2e3b0`
- Retrieved 2026-11-17; raw file SHA-256 `c0b2e3b0fb669c0a3fe88aebd1fe80a58abd4500151688e383df7e9e6fa95985`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Production of the crop (`crop_production`, tonne)
- Area: Punjab
- Period: 2014-15 (2014-07-01 to 2015-06-30)
- Groups: crop = Wheat

## Filters and calculations (P3)
- `indicator_id = 'crop_production'`
- `crop = 'Wheat'`
- `geo_state = 'Punjab'`
- `period_type = 'survey_year'`
- `period_start = CAST('2014-07-01' AS DATE)`
- `period_end = CAST('2015-06-30' AS DATE)`
- `quality_flag <> 'implausible'`
- Aggregation: `SUM(value)`, `ANY_VALUE(unit)`
- Grouped by: `geo_state`, `period_label`, `indicator_id`, `crop`

## Query and result (P4)
```sql
SELECT geo_state AS geo_name, period_label, indicator_id, SUM(value) AS value, ANY_VALUE(unit) AS unit, crop FROM obs_crop_production_district WHERE indicator_id = 'crop_production' AND crop = 'Wheat' AND geo_state = 'Punjab' AND (period_type = 'survey_year' AND period_start = DATE '2014-07-01' AND period_end = DATE '2015-06-30') AND quality_flag <> 'implausible' GROUP BY geo_state, period_label, indicator_id, crop
```
_Total wheat production in Punjab in 2014-15_

| geo_name | period_label | indicator_id | value | unit | crop |
|---|---|---|---|---|---|
| Punjab | 2014-15 | crop_production | 15050000.0 | tonne | Wheat |

## Missing data, quality flags and limitations (P5)
- Rows used: 0; flags: none
- Places with no rows: Punjab
- Periods with no rows: 2014-15
- Table caveat: Years are crop (agricultural) years, July to June: crop year 2000 is 2000-01, so its rabi crop is harvested in early 2001.
- Table caveat: Production is in tonnes for most crops, but cotton (lint) is in bales of 170 kg and jute, mesta and sunn hemp are in bales of 180 kg. Each unit is a separate indicator: crop_production (tonnes), crop_production_bales_170kg and crop_production_bales_180kg. Do not add production across these indicators.
- Table caveat: Coconut production is in nuts for some States (for example Kerala, Andhra Pradesh, Assam) and appears to be in tonnes for others (for example Karnataka, Tamil Nadu, West Bengal); the source does not say which. It is the separate indicator crop_production_coconut with a mixed unit: compare a State only with itself, never across States.
- Table caveat: Area is in hectares for every crop.
- Table caveat: Production is missing (NA in the source) for 3,730 rows; the area is still given. Production of 0 is recorded for 3,523 rows, mostly vegetables and fruit in a few States, and may mean not reported rather than no harvest.
- Table caveat: Crop year 2015 has only 562 rows (a few States) and crop year 2014 is incomplete; totals for those years are not comparable with earlier years.
- Table caveat: Seasons are Kharif, Rabi, Autumn, Summer, Winter and Whole Year. A crop's annual total is the sum over its seasons; Whole Year rows are crops not split by season.
- Table caveat: Some crops are also totals of others in the same file (Total foodgrain, Pulses total, Oilseeds total, Jute & mesta); do not add them to their members.
- Table caveat: District names are as published (upper case) and follow the boundaries of each year; districts created after 1997 appear only from their first year, and the parent district shrinks.
- Table caveat: Telangana appears separately for all years, including those before its formation in 2014; Andhra Pradesh is the residual State throughout.
- Table caveat: Crop names are as published, including spellings such as Arcanut, Atcanut, Pome Granet and Redish; they are not corrected.

## Numbers in the answer (P7): 1 traced, 0 not traced
- "15050000.0 tonne": result row 0, column `value`
