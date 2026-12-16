Version ladder on the 60 items every version was run on (`data/eval/e2e_test.v1.jsonl`), scorer v2: mean over runs (minimum to maximum).

| Measure | v0 | v1 | v2 | v3 | v4 | v5 |
| --- | --- | --- | --- | --- | --- | --- |
| Success (scorer v2) | 0.683 (0.667-0.700) | 0.689 (0.667-0.700) | 0.694 (0.667-0.717) | 0.767 (0.750-0.800) | 0.758 (0.733-0.783) | 0.811 (0.767-0.850) |
| Execution accuracy (EX) | 0.417 (0.400-0.425) | 0.500 | 0.608 (0.600-0.625) | 0.633 (0.600-0.675) | 0.675 | 0.625 (0.600-0.650) |
| Abstention precision | 0.610 (0.591-0.619) | 0.544 (0.542-0.545) | 0.568 (0.522-0.591) | 0.725 (0.706-0.765) | 0.757 (0.750-0.765) | 0.810 (0.750-0.867) |
| Model calls per answered question | 8.75 (8.59-8.96) | 8.56 (8.48-8.63) | 6.05 (5.93-6.25) | 5.44 (5.18-5.66) | 5.39 (5.38-5.39) | 5.13 (4.94-5.35) |
| Cost per answered question (USD, est.) | 0.0269 (0.0261-0.0280) | 0.0296 (0.0295-0.0297) | 0.0190 (0.0155-0.0229) | 0.0246 (0.0235-0.0252) | 0.0238 (0.0233-0.0243) | 0.0250 (0.0233-0.0268) |
| Latency p95 (s) | 13.0 (10.5-17.1) | 11.9 (10.4-13.6) | 10.0 (9.5-10.5) | 17.7 (10.5-23.2) | 17.3 (10.7-23.9) | 15.4 (14.3-17.4) |
| Runs | 3 | 3 | 3 | 3 | 2 | 3 |

Paired difference in execution accuracy (answer items; bootstrap 95% interval):

| Comparison | Answer items | EX (a) | EX (b) | Difference | 95% interval |
| --- | --- | --- | --- | --- | --- |
| v5 against v0 | 40 | 0.417 | 0.625 | +0.208 | +0.025 to +0.383 |
| v5 against v2 | 40 | 0.608 | 0.625 | +0.017 | -0.100 to +0.133 |
| v2 against v0 | 40 | 0.417 | 0.608 | +0.192 | +0.058 to +0.333 |

Confidence badge, frozen table (v5, `m6-freeze-4`): ECE with an item bootstrap.

| Set | Released answers | Items | ECE | 95% interval |
| --- | --- | --- | --- | --- |
| test (140 items, 3 runs) | 260 | 90 | 0.067 | 0.027 to 0.135 |
| held-out (39 items, 3 runs) | 69 | 24 | 0.033 | 0.008 to 0.127 |
