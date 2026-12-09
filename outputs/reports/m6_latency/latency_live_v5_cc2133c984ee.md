# Latency of the deployed app (live_v5_cc2133c984ee)

20 development questions from `data/eval/e2e_dev_m5.v1.jsonl`, one at a time, measured from outside the VM on 2026-12-09T06:45:44+00:00.

| Measure | p50 (s) | p95 (s) | Max (s) | Target |
| --- | --- | --- | --- | --- |
| First streamed event | 0.416 | 0.974 | 1.639 | at most 1.5 s |
| Whole turn | 6.7 | 10.711 | 11.485 | p95 at most 20 s |

| Id | First event (s) | Answer (s) | Stages | Outcome |
| --- | --- | --- | --- | --- |
| e2e-301 | 0.237 | 7.529 | 25 | answered |
| e2e-302 | 0.463 | 7.916 | 12 | declined |
| e2e-303 | 0.483 | 6.188 | 25 | answered |
| e2e-304 | 0.361 | 6.105 | 25 | answered |
| e2e-305 | 0.749 | 6.214 | 12 | clarifying |
| e2e-306 | 0.333 | 6.987 | 25 | answered |
| e2e-307 | 1.639 | 11.484 | 25 | answered |
| e2e-308 | 0.333 | 4.375 | 12 | clarifying |
| e2e-309 | 0.318 | 3.304 | 12 | clarifying |
| e2e-310 | 0.382 | 6.483 | 12 | clarifying |
| e2e-311 | 0.335 | 7.6 | 12 | clarifying |
| e2e-312 | 0.661 | 3.503 | 8 | described |
| e2e-313 | 0.974 | 4.64 | 12 | declined |
| e2e-314 | 0.559 | 8.891 | 25 | answered |
| e2e-315 | 0.354 | 6.016 | 25 | answered |
| e2e-316 | 0.337 | 5.659 | 25 | answered |
| e2e-317 | 0.313 | 7.826 | 25 | answered |
| e2e-318 | 0.453 | 7.301 | 25 | answered |
| e2e-319 | 0.451 | 6.915 | 25 | answered |
| e2e-323 | 0.51 | 10.71 | 25 | answered |
