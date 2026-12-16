## 7. Evaluation and Analysis

This section reports the final evaluation of the agent (Milestone 5 method, extended in Milestone 6)
and the objectives O1 to O8 set in Milestone 1. Every figure comes from a committed file under
`outputs/`, produced by the command named with it; the runs and commands are listed in the README,
section "Reproducing the results", and `python scripts/reproduce.py` re-scores them.

### 7.1 Evaluation design

**Test set.** 140 items written before the Milestone 6 work and validated against the written
expected-action rules (`data/eval/README.md`, rules E, D, S, F and V): 60 continuity items
(`e2e_test.v1`), 40 items added in Milestone 5 (`e2e_test_ext.v1`) and 40 items written blind by a
team member who had not built the agent (`e2e_test_t1.v1`). Each item has an expected action
(answer, clarify, decline, describe or search) and, for answers, expected values computed by
executing a gold SQL query on the published tables.

**Held-out set.** 39 items (`e2e_heldout_m6_t3.v1`, ids `e2e-701` to `e2e-739`) written on
9 December 2026, after the Milestone 6 fixes, from the tables and the rule sheet, checked for
overlap against all 472 existing evaluation questions (no duplicates, median similarity 0.68) and
sealed with its SHA-256 before the code freeze. The agent was never run on it before the freeze.
It is held out but not blind: it was written and validated by the integration track, which also
built some of the fixes. A set written fully blind to the agent is left as future work.

**Scoring.** Scorer v3 (`src/analyst/evaluation/scorer_v3.py`): an item succeeds when the action
is the expected one and, for answers, every expected value is stated within tolerance with the
right place, period, indicator and unit; a clarification must ask for the expected missing detail.
Each version is run three times on the full set with one worker; reported values are the mean of
runs, with the range. Versions are compared on the same items with McNemar's exact test.

**Error categories.** Every unsuccessful item falls in exactly one category, reported separately
(the Milestone 5 review asked for this): incorrect answer, unnecessary decline, unnecessary
clarification, wrong clarification, missed decline, abstained, wrong route and system failure.

**Development and test discipline.** Fixes were diagnosed and checked on development items only
(132 items, `e2e_dev*.jsonl`); the test and held-out sets were used only for the frozen versions.

### 7.2 Version ladder on the test set

| Version | What changed | Success (140 items) | Range of runs | Source |
| --- | --- | --- | --- | --- |
| v2 (M5) | Milestone 5 fixes to place, period and clarification handling | 0.650 | - | `outputs/reports/m5_test/` |
| v3 (M5 commit) | Intent prompt optimised by GEPA | 0.690 | 0.671-0.729 (three runs; M5 reported 0.700 for two) | `outputs/reports/m6_test/m6f4_test140_v3_scorer_v3.json` |
| v4 (M5 commit) | Kev-0.8B on the domain decision, cascade to Jev | 0.682 | 0.664-0.700 (two runs) | `outputs/reports/m6_test/m6f4_test140_v4_scorer_v3.json` |
| v5, `m6-freeze-3` | Number trace, claim check, badge, provenance, reference data, asynchronous agent | 0.781 | 0.729-0.814 | `outputs/reports/m6_test/m6f3_test_v5_scorer_v3.json` |
| **v5, `m6-freeze-4`** | Abstention-precision fixes (Section 7.4) | **0.814** | 0.793-0.829 | `outputs/reports/m6_test/m6f4_test140_v5_scorer_v3.json` |

Paired comparisons (McNemar, exact, items where only one version succeeds): v5 at `m6-freeze-3`
against v4: 20 against 7 items, p = 0.019; against v3: 16 against 7, p = 0.093. The final version
against v4: +0.132, 22 against 8 items, p = 0.016; against v3 (three runs): +0.124, 23 against 5
items, p = 0.0009 (`outputs/reports/m6_test/m6f4_compare_v5_vs_v4.json`, `..._vs_v3.json`). The
95 per cent interval of a single final run is about 0.72 to 0.86, and the success of an item changed
between runs for 12 per cent of items (17 per cent at `m6-freeze-3`).

### 7.3 Error categories

| Category (mean per run, 140 items) | M5 v4 (2 runs) | v5 `m6-freeze-3` | v5 `m6-freeze-4` |
| --- | --- | --- | --- |
| Correct | 95.5 | 109.3 | 114.0 |
| Incorrect answer | 16.5 | 9.3 | 11.3 |
| Unnecessary decline | 8.5 | 8.7 | 2.7 |
| Unnecessary clarification | 9.0 | 2.7 | 4.0 |
| Wrong clarification | 2.5 | 2.0 | 1.7 |
| Missed decline | 0.0 | 1.3 | 3.3 |
| Abstained | 3.0 | 2.0 | 0.0 |
| Wrong route | 0.0 | 0.7 | 0.0 |
| System failure | 5.0 | 4.0 | 3.0 |

Against Milestone 5 (v4, the version the review assessed), the final version has 18.5 more correct items a run, 5.2 fewer incorrect answers, 5.8 fewer unnecessary declines and 5.0 fewer unnecessary clarifications; Milestone 5 counts: `outputs/reports/m6_test/m5_test_error_categories.md`. Between the two M6 freezes, the fixes removed most unnecessary declines and every deadline abstention. Part of the questions
the agent now attempts instead of declining are answered wrongly or asked about, so incorrect
answers, unnecessary clarifications and missed declines rose; the net gain is 4.7 correct items a
run. Per-run counts: `outputs/reports/m6_test/m6f4_split_error_categories.md`.

### 7.4 Closing the gap on abstention precision (O4)

At `m6-freeze-3` the agent's abstention precision on the test set was 0.764 (runs 0.829, 0.778,
0.686) against the target of 0.85: about a quarter of its non-answers were declines,
clarifications or abstentions on questions it could have answered. The causes were diagnosed on
the four development runs of the same agent (development items only):

| Cause in the development runs | Turns | Fix (`m6-freeze-4`, commit `188f864`) |
| --- | --- | --- |
| The 45 s run deadline was reached while the hosted model was slow (mostly in a night run) | 16 | Run deadline 75 s (`configs/agent.yaml`); the deployed turn's p95 is 10.7 s, so only slow turns are affected |
| A question whether data exists ("Do you have anything on road accidents?") was declined as not covered instead of searched (rule E2) | 4 | Such questions, with no year named, go to search (`control_nodes.asks_which_data_exists`) |
| Intent extraction declined with no table although a table held the measure (a State asked of the IMD sub-division table; cotton in bales) | 4 | A "no table fits" decline on a question routed to a data domain is asked once more at a higher thinking level (`model_nodes.recheck_decline`) |

On the development items (scorer v3, `outputs/reports/m6_dev_v5_r4.json` and
`outputs/reports/m6_dev_v5_o4fix_r1.json`) the fixes raised success from 0.886 to 0.924 and
abstention precision from 0.846 to 1.000, with no deadline abstention left (the message of the tag
`m6-freeze-4` gives 0.780 and 0.833, a preliminary count that did not apply scorer v3's
clarification rules); one item changed for the worse (a 2023
onion price, now a clarifying question instead of the expected decline). On the test set the
final version reaches 0.847 (runs 0.829, 0.854, 0.857): two of three runs meet the target and the
mean falls short by 0.003; on the held-out set it is 0.884 (runs 0.909, 0.909, 0.833).

### 7.5 Objectives O1 to O8

| Objective | Target | Final measurement | Result |
| --- | --- | --- | --- |
| O1 Execution accuracy | Execution accuracy (EX) above v0; provisional target at least 10 points over v0 (Milestone 1) | EX on the 60 items every version ran: v0 0.417, v5 0.625, +0.208 (95% interval +0.025 to +0.383; Section 7.10). Primary measure since Milestone 3: end-to-end success 0.814 on 140 test items (v3 0.690); 0.829 on the 39 held-out items; precision of released answers 0.852-0.884 | Met (EX +21 points over v0; the lower end of the interval is below 10 points) |
| O2 Claim support | At least 0.95 | Human rating 0.95 on 30 answered rows, two raters, no adjudicator (Section 7.8; Milestone 1 planned 100 answers and a third rater); deterministic check 1.000 of released answers in each run (intent aligned 0.988-0.989), which is not independent evidence: the same check gates release in v5 | Met at the threshold (human rating) |
| O3 Calibration | ECE of the confidence badge at most 0.10, with a bootstrap interval | Confidence badge 0.067 on the test runs (95% interval 0.027-0.135) and 0.033 on the held-out set (0.008-0.127); levels out of order (Section 7.6). Kev domain decision 0.024 on human labels (0.023 before temperature scaling) and 0.080 inside the agent (Milestone 5, 140 test questions) | Met for the point estimates; the intervals reach above 0.10 |
| O4 Abstention precision | At least 0.85 | 0.847 on the test set (runs 0.829, 0.854, 0.857; `m6-freeze-3`: 0.764); 0.884 on the held-out set | Partly met: two of three test runs and the held-out mean |
| O5 Latency | First event at most 1.5 s; p95 at most 20 s | Deployed: first event p95 0.97 s (one of 20 at 1.64 s); turn p95 10.7 s | Met (first event at the 95th percentile) |
| O6 Cost per answer | Cost per answered question and model calls per answer lower than v0 | On the 60 items every version ran: model calls per answered question 8.75 (v0) to 5.13 (v5); cost per answered question USD 0.0269 to 0.0250 (Section 7.10). Deployed: USD 0.0119 per question (58 live questions); final evaluation runs USD 0.025-0.026 per answered question (M5: 0.024-0.027) | Met for calls (41 per cent fewer); cost 7 per cent lower, within the range of runs |
| O7 Measured improvement | Every version and mechanism reported: change in EX, ECE, calls and cost (Milestone 1); a significant gain on a frozen test set | Every version v0 to v5 on one common item set (Section 7.10); v5 against v4: +0.132, p = 0.016; against v3: +0.124, p = 0.0009 (McNemar, 140 items). Mechanisms were added cumulatively; no one-at-a-time ablation was run | Met for versions; not met for mechanisms |
| O8 Chart appropriateness | At least 0.90, two raters on 100 answers with a third to adjudicate (Milestone 1) | Human rating 0.98 on 30 rows, two raters, no adjudicator (Section 7.8); independent rubric 1.000 (260 of 260 released answers) | Met, on a smaller sample than planned |

### 7.6 Calibration of the confidence badge (O3)

The badge shown with each answer ("Checks passed", "Checks passed: read the notes", "Not
verified") is assigned by rules from the checks; its probability, used only for evaluation and not
shown to users, was fitted on development runs. On the test runs of `m6-freeze-3` its expected
calibration error was 0.052, but the levels are not in order: "Checks passed" answers were right 80
per cent of the time against a stated 0.98, and "read the notes" answers 92 per cent against 0.93.
The badge cannot see an error in the query plan (a wrong period or place chosen by the model), which
is the main cause of incorrect answers that pass every check. The probabilities were therefore
refitted on the 140-item test runs of the final version and evaluated on the held-out set, which
neither fitting nor development used. At `m6-freeze-4` the frozen table gives an expected
calibration error of 0.067 on the test runs ("Checks passed" right 78 per cent of the time against
0.98) and 0.033 on the held-out set (100 per cent against 0.98). The table refitted on the test
runs (0.78, 0.91, 0.35) is better ordered on the test set but gives 0.103 on the held-out set, where
"Checks passed" answers were all right; it was therefore not adopted, and the frozen table stays
(`outputs/reports/m6_test/m6f4_heldout_t3_v5_badge_*.json`). O3 is met on both sets with the frozen
table, but the over-confidence of the top level on the test set is the visible sign of the plan errors
the badge cannot see.

### 7.7 Evidence and Data Provenance Report (P9 demonstration)

The provenance report is built by code from the execution record for every answered turn
(`src/analyst/evidence/provenance.py`): source table, version and raw-file SHA-256; indicator,
places and periods; filters and calculations; the executed SQL and its result; the full comparison
set for rankings; quality flags and missing data; and the trace of every number in the answer. On
the 20-question demonstration set (`data/eval/provenance_demo.v1.jsonl`, covering aggregation,
comparison, missing data and quality issues), run once on
`m6-freeze-4` (`scripts/m6_run_provenance_demo.py`, summary by `scripts/m6_provenance_demo.py`,
reports and summary in `outputs/reports/m6_provenance/`):

| Category | Items | Action as expected | Reports built | Numbers traced | Expected flags shown | Expected gaps named |
| --- | --- | --- | --- | --- | --- | --- |
| Aggregation | 5 | 5 | 5 of 5 | 16 of 16 | - | - |
| Comparison and ranking | 5 | 4 | 4 of 4 | 4 of 4 | 1 of 1 | 0 of 1 |
| Missing data | 5 | 4 | 3 of 3 | - | 3 of 3 | 1 of 3 |
| Quality issue | 5 | 4 | 4 of 4 | 3 of 3 | 3 of 5 | - |
| **All** | **20** | **17** | **16 of 16** | **23 of 23** | **7 of 9** | **1 of 4** |

Every number in every answer was traced to a result cell or a derived value (P7), and every
answered question carried a report. The weaker parts are the missing-data reporting: two expected
quality flags were not shown in the report, and three of four expected gaps (a period or place the
table lacks) were not named as gaps, although the answers themselves state the coverage.

### 7.8 Human evaluation

Two raters scored the same 50 answers of the final version's first test run independently
(stratified by outcome and domain; `data/labels/rating_m6/`), on accuracy, claim support, chart
appropriateness and usefulness, with written scales (`scripts/m6_rating.py score`, output in
`outputs/reports/m6_rating/`). The rating key that maps each row to its item was kept from the
raters and is committed with the ratings.

| Scale | Rated by both | Exact agreement | Cohen's kappa | Mean (A, B) | Mean |
| --- | --- | --- | --- | --- | --- |
| Accuracy (0-2) | 50 | 0.78 | 0.45 | 1.72, 1.76 | 1.74 |
| Claims supported (0-1) | 30 | 0.90 | 0.00 | 1.00, 0.90 | **0.95** |
| Chart appropriate (0-1) | 30 | 0.97 | 0.00 | 1.00, 0.97 | **0.98** |
| Usefulness (0-2) | 45 | 0.69 | 0.34 | 1.69, 1.67 | 1.68 |

Human raters confirm both objectives: claim support 0.95 (target 0.95, met at the threshold) and
chart appropriateness 0.98 (target 0.90). Agreement on accuracy is moderate (weighted kappa 0.45)
and on usefulness fair (0.34). The kappa of 0.00 on the two binary scales is the known effect of a
skewed distribution: rater A marked every answered row 1, so kappa is zero although the raters
agree on 90 and 97 per cent of rows. The three answers rater B marked as unsupported state wording
not in the result rows (a "default applied" label, a corrected sub-division spelling, and a ranking
claim over one returned row). Rater A left usefulness empty on five declines, which are excluded
from the usefulness figures. The raters noted two plan-level problems the checks do not catch: a
cotton answer that does not name the crop, and an ambiguous district (two Aurangabads) for which the
agent asked about the measure instead of the place, consistent with Section 7.7.

### 7.9 What improved, and what remains

**Response to the Milestone 5 review.**

| # | Review point | Response in Milestone 6 | Measured effect | Section |
| --- | --- | --- | --- | --- |
| 1 | Overall gain limited (68-70%); Kev no clear gain over GEPA | v5: number trace, claim check, reference data, abstention fixes; three runs per version and paired tests | Success 0.814 (v3 0.690, v4 0.682); +0.124 over v3 (p = 0.0009), +0.132 over v4 (p = 0.016); 0.829 on held-out items. Kev matches Jev on the domain decision (0.975 against 0.970), it does not add accuracy | 6.3, 7.2 |
| 2 | Unnecessary declines and clarifications | Places, periods and slots resolved before the coverage decision; decline only after resolution fails | Unnecessary declines 8.5 to 2.7 a run; unnecessary clarifications 9.0 to 4.0 | 5, 7.3, 7.4 |
| 3 | Abbreviations, regions, place mappings; missing period or group taken as unavailable | Reference files for abbreviations, regions and aliases (rules D6c, D6d); a missing year convention or group is a clarification (E10); 42 development items, one group per failure class; tests | Included in the counts of row 2; development items `e2e-501`-`542` | 5 |
| 4 | Units (bales) and derived values (inflation) not verified | Number trace with unit conversion (bales, quintals, tonnes, lakh, crore) and recomputed changes, differences and shares; tests | Claim and number check: 1.000 of released answers supported in each run | 5, 6.5, 7.5 |
| 5 | Unmet objectives: abstention precision, calibration on hard cases, p95 latency | Objectives table with status; abstention-precision fixes; asynchronous model calls and a run deadline | O4 0.847 (partly met: two of three runs and the held-out set at least 0.85); O5 met when deployed (p95 10.7 s); calibration on hard cases not re-done (stated as a limitation) | 6.3, 7.4, 7.5, 8.3 |
| 6 | Human evaluation preliminary (30 answers) | 50 answers of the final run, stratified by outcome and domain, two independent raters, Cohen's kappa | Accuracy 1.74 of 2 (kappa 0.45); claim support 0.95; chart appropriateness 0.98 | 7.8 |
| 7 | Claim support, chart appropriateness, verification deferred | Built and measured in v5 | O2 met (0.95 human, 1.000 rule check); O8 met (0.98 human, 1.000 rubric) | 7.5, 7.8 |


The final version answers 81 per cent of the frozen test items correctly (0.814, against 0.690 for
the best earlier version measured in the same way), and 83 per cent of the held-out items written
after the fixes, so the gain is not specific to the items used during development. The gain over
both earlier versions is significant. Two kinds of change produced it: the code checks and
reference data of v5 (numbers traced, regions and abbreviations resolved, units converted), and the
abstention-precision fixes, which turned most unnecessary declines and every deadline abstention
into attempts. What remains is mostly incorrect answers (11 a run) whose query plan is wrong in a
way the checks cannot see, and questions now asked about or answered where a decline was expected;
these set the direction of the future work (Section 9). Abstention precision reaches the target in
two of three test runs and on the held-out set, but its test mean (0.847) is 0.003 short of it.

### 7.10 Measured against the Milestone 1 plan

Some objectives above were reported in a different form from the one the Milestone 1 plan set
(`docs/milestones/Milestone1_Report.md`, Section 9). This section measures them in the planned
form from the committed runs, with no new model call
(`python scripts/m6fb_objectives_vs_m1.py`, output
`outputs/reports/m6_feedback/objectives_vs_m1.{json,md}`), and states where the work departed from
the plan.

**One ladder for every version.** Versions v0 to v2 were run only on the 60 continuity items in
Milestone 4, so the ladder is measured on those 60 items for every version, with scorer v2: the
records of v0 to v2 hold no plan or evidence fields, which scorer v3 needs. All runs are scored
against the gold as validated in Milestone 5, so the v0 to v2 values differ by up to 0.025 from the
Milestone 4 report. Mean over runs (range):

| Measure (60 items, scorer v2) | v0 | v1 | v2 | v3 | v4 | v5 |
| --- | --- | --- | --- | --- | --- | --- |
| Success | 0.683 | 0.689 | 0.694 | 0.767 | 0.758 | 0.811 (0.767-0.850) |
| Execution accuracy (EX) | 0.417 | 0.500 | 0.608 | 0.633 | 0.675 | 0.625 (0.600-0.650) |
| Abstention precision | 0.610 | 0.544 | 0.568 | 0.725 | 0.757 | 0.810 |
| Model calls per answered question | 8.75 | 8.56 | 6.05 | 5.44 | 5.39 | 5.13 |
| Cost per answered question (USD, est.) | 0.0269 | 0.0296 | 0.0190 | 0.0246 | 0.0238 | 0.0250 |
| Latency p95 (s) | 13.0 | 11.9 | 10.0 | 17.7 | 17.3 | 15.4 |
| Runs | 3 | 3 | 3 | 3 | 2 | 3 |

- **O1 (EX over v0).** On the 40 answer items, v5 against v0: +0.208 (bootstrap 95% interval
  +0.025 to +0.383); v2 against v0 +0.192 (+0.058 to +0.333); v5 against v2 +0.017 (-0.100 to
  +0.133). The provisional target of 10 points is met by the point estimate from v2 on. Execution
  accuracy stopped rising after v2: the later versions gained mainly by choosing the right action
  (answer, clarify, decline), which EX does not measure; end-to-end success, the primary measure
  since Milestone 3, captures both.
- **O3 (bootstrap interval).** The badge ECE with an item-level bootstrap (2,000 resamples, all runs
  of an item together) is 0.067 (0.027 to 0.135) on the test runs and 0.033 (0.008 to 0.127) on the
  held-out runs. Both point estimates meet the target; neither interval excludes values above 0.10,
  because only 90 and 24 items produced answers. Inside the agent Kev's domain ECE was 0.080
  (Milestone 5, 140 test questions, `outputs/reports/m5_agent_analyses.json`), against 0.024 on the
  human-labelled messages; temperature scaling improved the log loss (0.0805 to 0.0801) but not the
  ECE (0.023 before, 0.024 after).
- **O6 (against v0).** Model calls per answered question fell by 41 per cent (8.75 to 5.13); the
  estimated cost per answered question fell by 7 per cent (0.0269 to 0.0250), within the range of
  runs, because the v5 calls are longer (retrieved context, a recheck of declines).
- **O7 (every version and mechanism).** The table above reports every version; the mechanisms were
  added cumulatively and no one-at-a-time ablation (experiment E5) was run, so the effect of each
  mechanism inside a version is not separated.

**Departures from the plan.**

| Planned in Milestone 1 | Done | Reason or consequence |
| --- | --- | --- |
| Frozen test set of 200 questions, at least 20 unanswerable | 140 test items (16 expected declines, 20 expected clarifications) and 39 held-out items | Fewer items than planned, each validated against the written rules; the 95% interval of one run is about 0.72 to 0.86 (Section 7.2) |
| v4: Kev replaces the LLM for tool selection and domain | Kev takes the domain decision only; tool selection stays on Jev | The joint model gained on tool selection offline but not inside the agent (Section 6.3) |
| v5: calibrated verification by Jev (E4: 150-200 human-labelled instances, against execution-agreement voting and an LLM judge) | Deterministic number, claim and intent checks; no LLM judge in the evaluated system (one was built after the submission and not adopted, below) | A zero-shot Jev verifier separated correct from wrong answers only weakly (below) |
| v6: retraining and recalibration after drift (E6) | Not done; `configs/inference.yaml` keeps a `v6` entry equal to v5 | Section 9.3, item 5 |
| E5: one-at-a-time ablations | Not run | O7 is met for versions, not mechanisms |
| O2 and O8: two raters on 100 answers, a third to adjudicate | Two raters on 50 answers (30 answered rows for claims and charts), no adjudicator | Kappa is 0.00 on both binary scales because rater A marked every row 1 (Section 7.8) |

**The zero-shot Jev verifier (why v5 verifies with rules).** In Milestone 5 a Jev verifier was
tried as a component (`python scripts/v5_verifier_check.py`; per-answer scores
`outputs/predictions/v5_verifier_v4_r1.jsonl`; summary
`outputs/reports/v5_verifier_component.json`; Milestone 5 report, Appendix I.4). The evaluation set
was the 75 answers that v4 released in its first test runs (55 of the 100 items of
`m5_test_v4_r1` and 20 of the 40 items of `m5_test_t1_v4_r1`; declines, clarifications and other
non-answers were dropped, which is why the item ids are not consecutive). An answer was labelled
correct when it passed every scorer v3 check: 60 correct, 15 wrong. The verifier's AUROC was 0.547;
at a cut-off of 0.5 it flagged 6 of the 15 wrong answers and 19 of the 60 correct ones, raising the
precision of released answers only from 0.80 to 0.82 while withholding a third of them. The test
items had been seen before the check was written and only 15 answers were wrong, so 0.547 is an
indicative, not a held-out, figure. The verifier was therefore not adopted, and v5 and v6 verify
with rules (`configs/inference.yaml`).

**An LLM judge against the human raters (after submission).** Experiment E4 planned an LLM judge,
scored against human labels. It was built after the submission and run once on the 50 answers the
two raters scored, with the same written scales and the same view of each answer (no gold), on a
larger model than the one that wrote the answers (`gemini-3.8-flash`; prompt `judge.v1`;
`python scripts/m6fb_llm_judge.py run`, then `score`; USD 0.06; output
`outputs/reports/m6_feedback/llm_judge.{json,md}`, ratings
`outputs/predictions/llm_judge_rating_m6.jsonl`). The adoption rule, fixed before the run, was
agreement with each rater at least as high as the raters' agreement with each other.

| Scale | Judge and rater A (exact, kappa) | Judge and rater B | Rater A and rater B |
| --- | --- | --- | --- |
| Accuracy (0-2), 50 rows | 0.74, 0.34 | 0.74, 0.38 | 0.78, 0.45 |
| Claims supported (0-1), 30 rows | 1.00, undefined | 0.90, 0.00 | 0.90, 0.00 |
| Chart appropriate (0-1), 30 rows | 0.96, 0.00 | 0.92, -0.04 | 0.97, 0.00 |
| Usefulness (0-2), 45 rows | 0.71, 0.35 | 0.64, 0.37 | 0.69, 0.34 |

The judge meets the rule on no scale and is not adopted as a scorer: on accuracy it agrees with
each rater less than the raters agree with each other, and on usefulness its exact agreement with
rater B is lower. It is also stricter than both raters on the shorter half of the responses (mean
accuracy 1.28 against 1.44 and 1.52); 15 of those 25 responses are clarifications or declines. The two binary
scales cannot separate the judge from the raters, for the same reason as in Section 7.8 (almost
every row is rated 1).
