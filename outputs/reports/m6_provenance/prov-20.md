# Evidence and data provenance: Which mandi in Punjab had the cheapest onions?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `a29c3ce2-fed3-423f-9b60-4c032c1b2787`, built 2026-12-10 07:57 UTC.

## Source (P1)
- **Mandi daily minimum, maximum and modal commodity prices (INR per quintal)**, Directorate of Marketing and Inspection (AGMARKNET, via data.gov.in)
- Source table: AGMARKNET daily market prices
- Dataset `mandi_daily_prices`, table `obs_mandi_daily_prices`, version `1.0.0+6f5bb19d`
- Retrieved 2026-10-29; raw file SHA-256 `6f5bb19d0814247222160ea24df581c982b74ff4608a2486cca5a9d62ad1b73d`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Minimum price (`min_price_inr_per_quintal`, INR_per_quintal)
- Area: Punjab
- Period: 2026-10-29 (2026-10-29 to 2026-10-29), LATEST_PERIOD

## Filters and calculations (P3)
- `indicator_id = 'min_price_inr_per_quintal'`
- `geo_state = 'Punjab'`
- `period_type = 'date'`
- `period_start = CAST('2026-10-29' AS DATE)`
- `period_end = CAST('2026-10-29' AS DATE)`
- `quality_flag <> 'implausible'`
- `is_total_row = FALSE`
- `NOT value IS NULL`
- Ordered by: `value ASC`
- Limit: 1

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag, geo_state FROM obs_mandi_daily_prices WHERE indicator_id = 'min_price_inr_per_quintal' AND geo_state = 'Punjab' AND period_type = 'date' AND period_start = DATE '2026-10-29' AND period_end = DATE '2026-10-29' AND quality_flag <> 'implausible' AND is_total_row = false AND value IS NOT NULL ORDER BY value ASC LIMIT 1
```
_The market in Punjab with the lowest minimum price on 2026-10-29._

| geo_name | period_label | indicator_id | value | unit | quality_flag | geo_state |
|---|---|---|---|---|---|---|
| Harike APMC | 2026-10-29 | min_price_inr_per_quintal | 1.01 | INR_per_quintal | reported | Punjab |

## Missing data, quality flags and limitations (P5)
- Rows used: 0; flags: none
- Places with no rows: Punjab
- Periods with no rows: 2026-10-29
- Table caveat: Only markets that uploaded on the day appear; the feed is a rolling single-day snapshot.
- Table caveat: A minimum equal to the maximum means the market reported one price for the day.
- Assumption: No period named: the latest, 2026-10-29.
- Assumption: Minimum price is the only measure of this kind in the table, so it is used.

## Comparison set (P6), by `geo_name`
```sql
SELECT geo_name, geo_level, period_label, indicator_id, value, quality_flag FROM obs_mandi_daily_prices WHERE indicator_id IN ('min_price_inr_per_quintal') AND geo_level = 'market' AND ((period_start >= TIMESTAMP '2026-10-29' AND period_start <= TIMESTAMP '2026-10-29')) AND NOT coalesce(is_total_row, FALSE) ORDER BY value ASC NULLS LAST, geo_name LIMIT 101
```

| in answer | geo_name | geo_level | period_label | indicator_id | value | quality_flag |
|---|---|---|---|---|---|---|
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 0.01 | implausible |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 0.01 | implausible |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 0.01 | implausible |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 0.01 | implausible |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 0.01 | implausible |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 0.01 | implausible |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 0.03 | implausible |
| yes | Harike APMC | market | 2026-10-29 | min_price_inr_per_quintal | 1.01 | reported |
|  | Diglipur Vegetable Market (Subhashgram) | market | 2026-10-29 | min_price_inr_per_quintal | 2.0 | reported |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 2.3 | reported |
|  | APMC Pune | market | 2026-10-29 | min_price_inr_per_quintal | 3.0 | reported |
|  | APMC Pune | market | 2026-10-29 | min_price_inr_per_quintal | 3.0 | reported |
|  | Pamohi(Garchuk) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 3.75 | reported |
|  | Pune(Khadiki) | market | 2026-10-29 | min_price_inr_per_quintal | 5.0 | reported |
|  | Pune(Pimpri) | market | 2026-10-29 | min_price_inr_per_quintal | 6.0 | reported |
|  | APMC Pune | market | 2026-10-29 | min_price_inr_per_quintal | 7.0 | reported |
|  | Pune(Khadiki) | market | 2026-10-29 | min_price_inr_per_quintal | 7.0 | reported |
|  | Pune(Khadiki) | market | 2026-10-29 | min_price_inr_per_quintal | 8.0 | reported |
|  | Pune(Moshi) | market | 2026-10-29 | min_price_inr_per_quintal | 8.0 | reported |
|  | Pune(Pimpri) | market | 2026-10-29 | min_price_inr_per_quintal | 8.0 | reported |
|  | APMC Pune | market | 2026-10-29 | min_price_inr_per_quintal | 10.0 | reported |
|  | APMC Rahata | market | 2026-10-29 | min_price_inr_per_quintal | 10.0 | reported |
|  | APMC Shrirampur | market | 2026-10-29 | min_price_inr_per_quintal | 10.0 | reported |
|  | Mysuru APMC | market | 2026-10-29 | min_price_inr_per_quintal | 10.0 | reported |
|  | Pune(Moshi) | market | 2026-10-29 | min_price_inr_per_quintal | 10.0 | reported |
|  | Pune(Moshi) | market | 2026-10-29 | min_price_inr_per_quintal | 10.0 | reported |
|  | APMC Akluj | market | 2026-10-29 | min_price_inr_per_quintal | 11.0 | reported |
|  | APMC Vaduj | market | 2026-10-29 | min_price_inr_per_quintal | 15.0 | reported |
|  | APMC Rahata | market | 2026-10-29 | min_price_inr_per_quintal | 17.0 | reported |
|  | APMC Shrirampur | market | 2026-10-29 | min_price_inr_per_quintal | 20.0 | reported |
|  | Diglipur Vegetable Market (Subhashgram) | market | 2026-10-29 | min_price_inr_per_quintal | 20.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 20.0 | reported |
|  | Pune(Moshi) | market | 2026-10-29 | min_price_inr_per_quintal | 20.0 | reported |
|  | APMC Akluj | market | 2026-10-29 | min_price_inr_per_quintal | 22.0 | reported |
|  | Sheopurkalan APMC | market | 2026-10-29 | min_price_inr_per_quintal | 22.14 | reported |
|  | Segaon APMC | market | 2026-10-29 | min_price_inr_per_quintal | 22.25 | reported |
|  | RYTHU BAZAR ERRAGADDA | market | 2026-10-29 | min_price_inr_per_quintal | 23.0 | reported |
|  | RYTHU BAZAR ERRAGADDA | market | 2026-10-29 | min_price_inr_per_quintal | 23.0 | reported |
|  | Diglipur Vegetable Market (Subhashgram) | market | 2026-10-29 | min_price_inr_per_quintal | 25.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 30.0 | reported |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 32.2 | reported |
|  | Kundapura APMC | market | 2026-10-29 | min_price_inr_per_quintal | 36.0 | reported |
|  | RYTHU BAZAR ERRAGADDA | market | 2026-10-29 | min_price_inr_per_quintal | 38.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 50.0 | reported |
|  | Rehati APMC | market | 2026-10-29 | min_price_inr_per_quintal | 64.6 | reported |
|  | Chhindwara APMC | market | 2026-10-29 | min_price_inr_per_quintal | 82.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 100.0 | reported |
|  | Gondal(Veg.market Gondal) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 100.0 | reported |
|  | Junnar(Narayangaon) | market | 2026-10-29 | min_price_inr_per_quintal | 100.0 | reported |
|  | Naushera Pannuan APMC | market | 2026-10-29 | min_price_inr_per_quintal | 110.0 | reported |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 120.0 | reported |
|  | Khandhla APMC | market | 2026-10-29 | min_price_inr_per_quintal | 140.0 | reported |
|  | Ujjain APMC | market | 2026-10-29 | min_price_inr_per_quintal | 150.0 | reported |
|  | Malerkotla APMC | market | 2026-10-29 | min_price_inr_per_quintal | 180.0 | reported |
|  | Patti APMC | market | 2026-10-29 | min_price_inr_per_quintal | 180.0 | reported |
|  | APMC Nagpur | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Bowenpally APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Gaddiannaram APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Gudimalkapur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Junnar(Narayangaon) | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Junnar(Narayangaon) | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Khandhla APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Morena APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Neemuch APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Palitana APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | Sagar(F&V) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 200.0 | reported |
|  | UPMANDI BHANUPRATAPPUR APMC | market | 2026-10-29 | min_price_inr_per_quintal | 225.0 | reported |
|  | Bagepalli APMC | market | 2026-10-29 | min_price_inr_per_quintal | 230.0 | reported |
|  | Jagraon APMC | market | 2026-10-29 | min_price_inr_per_quintal | 230.0 | reported |
|  | APMC Hingna | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | APMC Hingna | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | APMC Pimpalgaon Baswant | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | APMC Solapur | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | Doraha APMC | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | Gohana APMC | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | Gondal(Veg.market Gondal) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | Manendragarh APMC | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | Navsari APMC | market | 2026-10-29 | min_price_inr_per_quintal | 250.0 | reported |
|  | Morena APMC | market | 2026-10-29 | min_price_inr_per_quintal | 260.0 | reported |
|  | APMC Khed | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | APMC Mangal Wedha | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | APMC Rahata | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | APMC Solapur | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | APMC Solapur | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Ahmedabad APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Ahmedabad APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Belgaum APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Bhopal APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Bowenpally APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Dewas(F&V) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Dhariwal APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Flower Market,Gazipur APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Indore(F&V) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Indore(F&V) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Indore(F&V) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |
|  | Indore(F&V) APMC | market | 2026-10-29 | min_price_inr_per_quintal | 300.0 | reported |

First 100 rows of a longer list.

## Numbers in the answer (P7): 1 traced, 0 not traced
- "1.01 INR": result row 0, column `value`
