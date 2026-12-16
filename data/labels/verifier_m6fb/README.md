# Labels for the Jev verifier (after Milestone 6)

`label_sheet.csv` holds 200 answers that agent v5 released in its development runs
(`outputs/predictions/m6_dev_v5_*.jsonl`; no test or held-out answer), spread over 88 development
items, written by `python scripts/m6fb_jev_verifier.py sheet`. The labels fit the calibration of a
Jev verifier for plan errors (final report, Sections 7.10 and 9.3).

Copy the sheet to `label_sheet_labelled.csv` and fill in, for every row, on your own:

| Column | Scale |
| --- | --- |
| `correct_0_1` | 1: the answer is right for the question, with the place, period and measure the question asks for and every value a comparison, ranking or series needs; 0: it is not |
| `plan_error` | For a 0: `place`, `period`, `measure`, `incomplete` or `other` |
| `note` | Anything unclear |

The `plan` column shows how the agent read the question; the gold answer is not shown. Check
against the result preview and, where needed, the published table. `label_key.csv` maps each row to
its run and item and is not needed for labelling.

Status: sheet written on 15 December 2026; not yet labelled.
