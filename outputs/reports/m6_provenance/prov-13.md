# Evidence and data provenance: What was the minimum support price for black soyabean in 2020-21?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `08838a9c-80f5-4e9e-8745-f6f990d223f4`, built 2026-12-10 07:56 UTC.

## Source (P1)
- **Minimum support prices (rupees per quintal) of 24 crops, India, 2013-14 to 2024-25**, Department of Agriculture and Farmers Welfare (via Rajya Sabha answer on data.gov.in)
- Source table: Commodity-wise minimum support prices (MSP) of kharif, rabi and other crops, 2013-14 to 2024-25 (Rajya Sabha Session 266, Unstarred Question 510, 29 November 2024)
- Dataset `msp_crops`, table `obs_msp_crops`, version `1.0.0+209586a3`
- Retrieved 2026-11-05; raw file SHA-256 `209586a358cf83d5922c57a0e42e15f6c3458fcde59b2c169eefbaceb6e42154`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Minimum support price (`msp`, INR_per_quintal)
- Area: India
- Period: 2020-21 (2020-07-01 to 2021-06-30)
- Groups: commodity_name = Soyabean; variety = Black

## Filters and calculations (P3)
- `indicator_id = 'msp'`
- `commodity_name = 'Soyabean'`
- `variety = 'Black'`
- `period_type = 'survey_year'`
- `period_start = CAST('2020-07-01' AS DATE)`
- `period_end = CAST('2021-06-30' AS DATE)`
- `quality_flag <> 'implausible'`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag, commodity_name, variety FROM obs_msp_crops WHERE indicator_id = 'msp' AND commodity_name = 'Soyabean' AND variety = 'Black' AND (period_type = 'survey_year' AND period_start = DATE '2020-07-01' AND period_end = DATE '2021-06-30') AND quality_flag <> 'implausible'
```
_What was the minimum support price (MSP) of Black soyabean in 2020-21?_

| geo_name | period_label | indicator_id | value | unit | quality_flag | commodity_name | variety |
|---|---|---|---|---|---|---|---|
| India | 2020-21 | msp |  | INR_per_quintal | missing_in_source | Soyabean | Black |

## Missing data, quality flags and limitations (P5)
- Rows used: 1; flags: missing_in_source: 1
- missing_in_source: The publisher shows no value (a missing-value marker such as NA).
- Flagged: India, 2020-21, msp: missing_in_source (published as "NA")
- Table caveat: Prices are the minimum support price fixed by the Government for the whole country, in rupees per quintal (100 kg); they are not market prices.
- Table caveat: For sugarcane the figure is the fair and remunerative price (FRP), not an MSP.
- Table caveat: Years are crop years, July to June: the 2023-24 wheat price is for wheat sown in late 2023 and sold in 2024.
- Table caveat: Copra and de-husked coconut are fixed for a calendar year: their 2024-25 column holds the price for January to December 2024.
- Table caveat: Black soyabean has no MSP from 2014-15 on; those years are empty because no price was fixed, not because data is missing.
- Table caveat: Some crops have one price per variety or grade (for example paddy Common and Grade A); compare like with like. Variety NA means the crop has a single price.
- Caveat: 1 value(s) not reported in the source.

## Comparison set (P6), by `geo_name`
```sql
SELECT geo_name, geo_level, period_label, indicator_id, commodity_name, variety, value, quality_flag FROM obs_msp_crops WHERE indicator_id IN ('msp') AND geo_level = 'national' AND ((period_start >= TIMESTAMP '2020-07-01' AND period_start <= TIMESTAMP '2021-06-30')) AND "commodity_name" IN ('Soyabean') AND "variety" IN ('Black') ORDER BY value DESC NULLS LAST, geo_name LIMIT 101
```

| in answer | geo_name | geo_level | period_label | indicator_id | commodity_name | variety | value | quality_flag |
|---|---|---|---|---|---|---|---|---|
| yes | India | national | 2020-21 | msp | Soyabean | Black |  | missing_in_source |

## Numbers in the answer (P7): 0 traced, 0 not traced
