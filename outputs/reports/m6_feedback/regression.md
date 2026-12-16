Regression check: v5 after the post-freeze changes against the frozen `m6-freeze-4` runs (scorer v3).

| Set | Run | Success | Abstention precision | Follow-ups right | Expected declines right | Answers with a chart right | Declines with an offer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test (140) | m6f4_test_v5_r1.jsonl (frozen) | 0.793 | 0.829 | 13/15 | 12/16 | 31/36 | 0 |
| test (140) | m6f4_test_v5_r2.jsonl (frozen) | 0.821 | 0.854 | 13/15 | 13/16 | 29/34 | 0 |
| test (140) | m6f4_test_v5_r3.jsonl (frozen) | 0.829 | 0.857 | 13/15 | 13/16 | 31/34 | 0 |
| test (140) | m6fb_test_v5_r1.jsonl (new) | 0.800 | 0.854 | 13/15 | 13/16 | 29/34 | 12 |
| held-out (39) | m6f4_heldout_t3_v5_r1.jsonl (frozen) | 0.846 | 0.909 | 1/1 | 3/4 | 4/4 | 0 |
| held-out (39) | m6f4_heldout_t3_v5_r2.jsonl (frozen) | 0.846 | 0.909 | 1/1 | 4/4 | 4/5 | 0 |
| held-out (39) | m6f4_heldout_t3_v5_r3.jsonl (frozen) | 0.795 | 0.833 | 1/1 | 3/4 | 4/5 | 0 |
| held-out (39) | m6fb_heldout_t3_v5_r1.jsonl (new) | 0.795 | 0.833 | 1/1 | 3/4 | 4/5 | 1 |
