# Evidence and data provenance: What was the average modal price of onion across Maharashtra's mandis?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `d422f9dd-566c-4731-afa4-3ff3e007e20a`, built 2026-12-10 07:55 UTC.

## Source (P1)
- **Mandi daily minimum, maximum and modal commodity prices (INR per quintal)**, Directorate of Marketing and Inspection (AGMARKNET, via data.gov.in)
- Source table: AGMARKNET daily market prices
- Dataset `mandi_daily_prices`, table `obs_mandi_daily_prices`, version `1.0.0+6f5bb19d`
- Retrieved 2026-10-29; raw file SHA-256 `6f5bb19d0814247222160ea24df581c982b74ff4608a2486cca5a9d62ad1b73d`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Modal price (`modal_price_inr_per_quintal`, INR_per_quintal)
- Area: Maharashtra
- Period: not named
- Groups: commodity_name = Onion

## Filters and calculations (P3)
- `indicator_id = 'modal_price_inr_per_quintal'`
- `commodity_name = 'Onion'`
- `geo_state = 'Maharashtra'`
- `quality_flag <> 'implausible'`
- `is_total_row = FALSE`
- Aggregation: `AVG(value)`, `ANY_VALUE(unit)`
- Grouped by: `geo_state`, `period_label`, `indicator_id`, `commodity_name`
- Derived `d1` (mean): sum of the inputs / number of inputs; A = 3754.6363636363635 (Maharashtra, 2026-10-29, INR_per_quintal, Onion, value); result 3754.6363636363635  (ok)

## Query and result (P4)
```sql
SELECT geo_state AS geo_name, period_label, indicator_id, AVG(value) AS value, ANY_VALUE(unit) AS unit, commodity_name FROM obs_mandi_daily_prices WHERE indicator_id = 'modal_price_inr_per_quintal' AND commodity_name = 'Onion' AND geo_state = 'Maharashtra' AND quality_flag <> 'implausible' AND is_total_row = false GROUP BY geo_state, period_label, indicator_id, commodity_name
```
_Simple average of market modal prices for Onion in Maharashtra_

| geo_name | period_label | indicator_id | value | unit | commodity_name |
|---|---|---|---|---|---|
| Maharashtra | 2026-10-29 | modal_price_inr_per_quintal | 3754.6363636363635 | INR_per_quintal | Onion |

## Missing data, quality flags and limitations (P5)
- Rows used: 0; flags: none
- Places with no rows: Maharashtra
- Table caveat: Only markets that uploaded on the day appear; the feed is a rolling single-day snapshot.
- Table caveat: A minimum equal to the maximum means the market reported one price for the day.

## Numbers in the answer (P7): 1 traced, 0 not traced
- "3754.6363636363635 INR": result row 0, column `value`
