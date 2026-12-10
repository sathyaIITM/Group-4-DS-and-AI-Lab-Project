# Evidence and data provenance: What share of children aged 12-23 months in urban Goa received the BCG vaccine?

_Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it._ Run `ab4080b7-51b2-4b8f-b11a-69b9e6397327`, built 2026-12-10 07:57 UTC.

## Source (P1)
- **NFHS-5 State/UT factsheet indicators (total, urban and rural), India and 36 States/UTs, 2019-2021**, IIPS and Ministry of Health and Family Welfare (via data.gov.in)
- Source table: All India and State/UT-wise factsheets of the National Family Health Survey (NFHS-5), 2019-2021
- Dataset `nfhs5_state_factsheet`, table `obs_nfhs5_state_factsheet`, version `1.1.2+03e7cb0f`
- Retrieved 2026-11-05; raw file SHA-256 `03e7cb0fff3688a03483372375cda18294433272fae3e8cf8421c6f5ffb1e3d5`; licence: Government Open Data License - India

## Indicator, area and period (P2)
- Indicator: Children age 12-23 months who have received BCG (%) (`nfhs5_state_children_age_12_23_months_who_have_received_bcg_4564c661`, percent)
- Area: Goa
- Period: 2019-2021 (2019-01-01 to 2021-12-31)
- Groups: area = Urban

## Filters and calculations (P3)
- `indicator_id = 'nfhs5_state_children_age_12_23_months_who_have_received_bcg_4564c661'`
- `geo_level = 'state'`
- `geo_name = 'Goa'`
- `area = 'Urban'`
- `quality_flag <> 'implausible'`

## Query and result (P4)
```sql
SELECT geo_name, period_label, indicator_id, value, unit, quality_flag, area FROM obs_nfhs5_state_factsheet WHERE indicator_id = 'nfhs5_state_children_age_12_23_months_who_have_received_bcg_4564c661' AND geo_level = 'state' AND geo_name = 'Goa' AND area = 'Urban' AND quality_flag <> 'implausible'
```
_Children age 12-23 months who have received BCG (%) in Urban Goa according to NFHS-5._

| geo_name | period_label | indicator_id | value | unit | quality_flag | area |
|---|---|---|---|---|---|---|
| Goa | 2019-2021 | nfhs5_state_children_age_12_23_months_who_have_received_bcg_4564c661 | 96.5 | percent | low_sample_estimate | Urban |

## Missing data, quality flags and limitations (P5)
- Rows used: 1; flags: low_sample_estimate: 1
- low_sample_estimate: Published with a caveat: the estimate rests on few survey cases (marked by NFHS-5).
- Flagged: Goa, 2019-2021, nfhs5_state_children_age_12_23_months_who_have_received_bcg_4564c661: low_sample_estimate (published as "-96.5")
- Table caveat: Survey estimates from one round, with fieldwork in 2019-2021; there is no trend in this table.
- Table caveat: Each State has three figures per indicator: Total, Urban and Rural. Compare like with like.
- Table caveat: Values in brackets in the source are based on few cases (25-49) and are flagged as low-sample estimates; values marked * are not shown by NFHS (fewer than 25 cases) and are empty.
- Table caveat: Most indicators are percentages of the group named in the indicator; sex ratios are females per 1,000 males, and mortality rates are per 1,000 live births.
- Table caveat: The NFHS-5 infant mortality rate is a survey estimate for the years before the survey; it differs from the yearly SRS rate by design.
- Table caveat: The India rows are published figures, not the sum or average of the States.
- Caveat: 1 value(s) a low-sample estimate.

## Numbers in the answer (P7): 1 traced, 0 not traced
- "96.5 percent": result row 0, column `value`
