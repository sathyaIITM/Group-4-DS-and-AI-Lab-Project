# Evidence and data provenance: What was Gujarat's per capita GSDP in 2023-24?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `4c207d1d-8e74-4c51-b7fb-cc437c8fb16e`, built 2026-12-10 07:56 UTC.

## Source (P1)
- **Per capita GSDP (rupees) at current prices, 28 States, 2019-20 to 2023-24**, Rajya Sabha answer on data.gov.in
- Source table: State-wise per capita gross state domestic product (GSDP) at current prices, 2019-20 to 2023-24
- Dataset `gsdp_per_capita_state`, table `obs_gsdp_per_capita_state`, version `1.0.0+6d28ac4c`
- Retrieved 2026-11-05; raw file SHA-256 `6d28ac4c1aa8b5c4fd1433ff6a431a04b3a21a24c0eba6517f9f7f3d9a7f2fa7`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Per capita GSDP at current prices (`gsdp_per_capita_current`, INR)
- Area: Gujarat
- Period: 2023-24 (2023-04-01 to 2024-03-31)

## Filters and calculations (P3)
- `indicator_id = 'gsdp_per_capita_current'`
- `geo_name = 'Gujarat'`
- `period_type = 'survey_year'`
- `period_start = CAST('2023-04-01' AS DATE)`
- `period_end = CAST('2024-03-31' AS DATE)`
- `quality_flag <> 'implausible'`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_gsdp_per_capita_state WHERE indicator_id = 'gsdp_per_capita_current' AND geo_name = 'Gujarat' AND (period_type = 'survey_year' AND period_start = DATE '2023-04-01' AND period_end = DATE '2024-03-31') AND quality_flag <> 'implausible'
```
_Per capita GSDP at current prices for Gujarat in 2023-24_

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| Gujarat | 2023-24 | gsdp_per_capita_current |  | INR | missing_in_source |

## Missing data, quality flags and limitations (P5)
- Rows used: 1; flags: missing_in_source: 1
- missing_in_source: The publisher shows no value (a missing-value marker such as NA).
- Flagged: Gujarat, 2023-24, gsdp_per_capita_current: missing_in_source (published as "NA")
- Table caveat: Gross State Domestic Product per person, in rupees, at current prices: not adjusted for inflation, so a rise between years is partly price rise.
- Table caveat: Fiscal years, April to March (2023-24 is April 2023 to March 2024).
- Table caveat: 28 States only; Union Territories, including Delhi, are not in this table, and there is no All India figure.
- Table caveat: 2023-24 is not available for Arunachal Pradesh, Goa, Gujarat, Manipur, Mizoram and Nagaland.
- Caveat: 1 value(s) not reported in the source.

## Numbers in the answer (P7): 0 traced, 0 not traced
