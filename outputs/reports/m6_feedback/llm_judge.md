LLM judge against two human raters (50 rows; kappa linear-weighted on 0-2 scales).

| Scale | Rows | Judge-A exact / kappa | Judge-B exact / kappa | A-B exact / kappa | Adopt |
| --- | --- | --- | --- | --- | --- |
| accuracy_0_2 | 50 | 0.74 / 0.339 | 0.74 / 0.384 | 0.78 / 0.453 | no |
| claims_supported_0_1 | 30 | 1.0 / undefined (no variation) | 0.897 / 0.0 | 0.9 / 0.0 | no |
| chart_appropriate_0_1 | 30 | 0.962 / 0.0 | 0.923 / -0.04 | 0.967 / 0.0 | no |
| usefulness_0_2 | 45 | 0.711 / 0.352 | 0.64 / 0.371 | 0.689 / 0.34 | no |

Mean accuracy by response length (verbosity check): shorter_half: judge 1.28, A 1.44, B 1.52; longer_half: judge 1.88, A 2.0, B 2.0
