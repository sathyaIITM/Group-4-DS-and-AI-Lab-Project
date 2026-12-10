# Evidence and data provenance: What share of children with diarrhoea in North Goa received ORS?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `5287382c-089e-4569-ac9f-950ddd52e28d`, built 2026-12-10 07:56 UTC.

## Source (P1)
- **NFHS-5 district factsheet indicators, 2019-2021**, IIPS and Ministry of Health and Family Welfare (via data.gov.in)
- Source table: India Districts Factsheet Data
- Dataset `nfhs5_district_indicators`, table `obs_nfhs5_district_indicators`, version `1.0.1+de06b72f`
- Retrieved 2026-10-29; raw file SHA-256 `de06b72f241fa9734676677a15941b93b890009b1c0f88be655b07e8a853a689`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Children with diarrhoea in the 2 weeks preceding the survey who received oral rehydration salts (ORS) (Children under age 5 years) (%) (`nfhs5_children_with_diarrhoea_in_the_2_weeks_preceding_the_survey_who_received_oral_rehydration__5458d6dc`, percent)
- Area: North Goa
- Period: 2019-2021 (2019-01-01 to 2021-12-31), LATEST_PERIOD

## Filters and calculations (P3)
- `indicator_id = 'nfhs5_children_with_diarrhoea_in_the_2_weeks_preceding_the_survey_who_received_oral_rehydration__5458d6dc'`
- `geo_code = 'district:goa/north_goa'`
- `period_type = 'survey_round'`
- `period_start >= '2019-01-01'`
- `period_end <= '2021-12-31'`
- `quality_flag <> 'implausible'`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_nfhs5_district_indicators WHERE indicator_id = 'nfhs5_children_with_diarrhoea_in_the_2_weeks_preceding_the_survey_who_received_oral_rehydration__5458d6dc' AND geo_code = 'district:goa/north_goa' AND period_type = 'survey_round' AND period_start >= '2019-01-01' AND period_end <= '2021-12-31' AND quality_flag <> 'implausible'
```
_Children with diarrhoea in the 2 weeks preceding the survey who received oral rehydration salts (ORS) in North Goa for the 2019-2021 period._

| geo_name | period_label | indicator_id | value | unit | quality_flag |
|---|---|---|---|---|---|
| North Goa | 2019-2021 | nfhs5_children_with_diarrhoea_in_the_2_weeks_preceding_the_survey_who_received_oral_rehydration__5458d6dc |  | percent | suppressed |

## Missing data, quality flags and limitations (P5)
- Rows used: 1; flags: suppressed: 1
- suppressed: The publisher withheld the value (marked * in NFHS-5), usually for too few cases.
- Flagged: North Goa, 2019-2021, nfhs5_children_with_diarrhoea_in_the_2_weeks_preceding_the_survey_who_received_oral_rehydration__5458d6dc: suppressed (published as "*")
- Table caveat: District estimates have wide sampling error; low-sample estimates are flagged, suppressed ones are empty.
- Table caveat: Eight district names occur in more than one State; the (State, district) pair identifies a district.
- Caveat: 1 value(s) suppressed by the publisher.
- Assumption: No period named: the latest, 2019-2021.

## Numbers in the answer (P7): 0 traced, 0 not traced
