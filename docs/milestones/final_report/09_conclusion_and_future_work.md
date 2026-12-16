## 9. Conclusion and Future Work

### 9.1 Conclusion

The project set out to build an analyst agent that answers questions about Indian public
statistics correctly and shows how each answer was obtained, and to measure whether a sequence of
design changes improves it. The final system answers plain-English questions over 14 frozen tables
from data.gov.in through a fixed LangGraph workflow in which a hosted language model proposes the
intent, the SQL and the narration, small decision models take the routing decisions, and code
does everything that can be checked: resolving places and periods, executing read-only SQL,
computing derived values, tracing every stated number to a result cell and checking the claims
against the result. Every answer carries an Evidence and Data Provenance Report built from the
execution record, without any text written by a model.

Measured on the same 140 frozen test items, end-to-end success rose from 0.650 (Milestone 5 fixes)
to 0.690 (optimised intent prompt) and to 0.814 for the final version, with the gain
over the Kev-routed version significant (McNemar p = 0.016). The last round of work, made
after the first final runs and diagnosed on development items only, addressed the one objective
then clearly missed, abstention precision: from 0.764 to 0.847 on the test set (two of three
runs above the 0.85 target) and 0.884 on the held-out set. The deployed application
meets the latency objective under normal provider conditions (first event p95 0.97 s, turn p95
10.7 s) at about USD 0.012 per question, and is reproducible from a tagged commit through the
continuous-deployment pipeline.

Three findings carry beyond this project. First, a code check of numbers and claims is cheap and
catches the errors that are easy to verify, but most remaining incorrect answers come from a wrong
query plan that passes every check; a confidence signal built only from the checks cannot see them,
which is why the badge is shown as a label with reasons and not as a probability. Second, a small
fine-tuned decision model (Kev-0.8B) can replace a hosted classifier on a narrow decision at equal
accuracy and good calibration, but it needs a GPU to serve interactively, which a free-tier
deployment does not provide. Third, the largest reliability gains came from the evaluation
discipline itself: written expected-action rules, validated gold, error categories reported
separately and paired comparisons on frozen items.

### 9.2 Limitations

- **Coverage.** Fourteen tables, frozen at the dates of the data release; questions outside them
  are declined or answered by a search of the catalogue.
- **Plan errors.** A wrong period, place or indicator chosen by the model is not detected by the
  checks when the resulting query is valid; these are the main remaining incorrect answers.
- **Held-out evidence.** The held-out set was written after the fixes by the integration track; a
  set written fully blind to the agent is future work.
- **Deployment.** One VM, no redundancy (containers restart on failure and the API has a health
  check, but a VM or zone outage takes the site down); Kev is not hosted (no GPU quota on the
  trial account), so the deployment routes with Jev and its end-to-end accuracy is not measured
  (Section 8.1); conversation memory, the run log and the limit counters are SQLite files on the
  VM, so they survive restarts and are shared by API workers on the VM, but not across machines
  (`deployment/README.md`, Section 10).
- **Unfamiliar data and questions.** The agent covers 14 curated tables. A wrong indicator, place
  or period chosen by the model gives a wrong answer even when the SQL is valid, and robustness has
  been measured only on items written by the team (the held-out set) and not on refreshed tables.
- **Language.** English questions with Indian place names and some Hinglish; Hindi and code-mixed
  questions were not evaluated systematically.

### 9.3 Future work

1. **Plan verification.** Compare the resolved plan with the question before execution (a second
   reading by a small model, or rules for period and place words), the main source of remaining
   errors and of the badge's over-confidence. A Jev verifier for these plan errors would keep the
   rule checks first, be calibrated on 150-200 hand-labelled answers fitted on development
   answers only, and be adopted only if it raises the precision of released answers on a held-out
   set with at least 40 wrong answers (the zero-shot attempt, Section 7.10, had 15). The procedure
   and a labelling sheet of 200 development answers are prepared
   (`scripts/m6fb_jev_verifier.py`, `data/labels/verifier_m6fb/`).
2. **An LLM judge that meets the adoption rule.** Experiment E4 planned an LLM judge. One was built
   after the submission and run once on the 50 rated answers (Section 7.10); it agreed with each
   rater less than the raters agree with each other and was not adopted, so wording, interpretation
   and usefulness are judged only by the two raters. A revised judge, tuned on development answers
   only and adopted under the same rule, would allow larger rated samples (O2 and O8 were rated on
   30 rows, not the planned 100).
3. **Ablations.** One-at-a-time removal of the v5 checks, reference data and abstention fixes
   (experiment E5), to separate the effect of each mechanism (O7).
4. **Hosting Kev and extending it to the tool decision.** A GPU endpoint (one T4, or Cloud Run with
   a GPU scaling to zero) would let the deployment run the evaluated configuration; the joint
   tool-and-domain checkpoint reached 0.960 on the domain decision and is the starting point.
5. **Calibration on a refreshed split.** Refit the decision models' temperatures and the badge on a
   calibration split with code-mixed questions and follow-ups (the planned v6 procedure).
6. **More tables and fresher data.** The configuration-driven pipeline adds a table through a
   source configuration and a data contract; the catalogue, cards and evaluation items follow.
7. **Operations.** For more than one machine: conversation memory, run log and limit counters in a
   shared database (Postgres is already in the stack) instead of SQLite files, and two VMs or a
   managed instance group behind a load balancer; alerts from `GET /api/metrics` sent to a
   notification channel instead of the system log; tracing of production turns for drift.
8. **Unfamiliar questions and refreshed data.** A test set written fully blind to the agent, by
   people outside the team, and a re-run of the evaluation after the tables are refreshed from
   data.gov.in, to measure robustness beyond the curated catalogue.

### 9.4 Changes after submission

Three faults found after the code freeze were fixed on the branch `feature/m6-feedback-backlog`;
they are not part of the evaluated system, whose results all come from `m6-freeze-4`
(`CHANGELOG.md`, "Unreleased"). A comparison of one place over several years drew no chart (the
single-valued place column was taken as the category); it is now drawn by period, which changes 7
of 605 recorded chart decisions, all from a table to a bar the chart rubric accepts
(`scripts/m6fb_chart_rule_impact.py`). On follow-up turns the routing models were shown no
earlier request or tool; the context is now filled in the format of Kev's training data. A request
for a measure the catalogue does not hold, where a close but different measure is held (an
employment rate against the unemployment rate), was declined without an offer; the decline now
says the measures differ and offers the held table, which a "yes" selects.

One live run of v5 with these changes (and the five-turn window of Section 9.5) was compared with the
three frozen runs (`python scripts/m6fb_regression.py`, output
`outputs/reports/m6_feedback/regression.md`; USD 2.71). It stays inside their range: success 0.800
on the 140 test items (frozen runs 0.793-0.829) and 0.795 on the 39 held-out items (0.795-0.846);
abstention precision 0.854 and 0.833; follow-up items 13 of 15 right (13 in every frozen run);
expected declines 13 of 16 (12-13); answers with a chart 29 of 34 right (29-31). One run cannot show
a difference of the size the changes could make, so the run shows no regression, not an
improvement. Across both sets, 13 declines now offer a table (12 on the test items, 1 held-out). About half are
close measures (murders against violent crimes; deaths before the first birthday against the
infant mortality rate; jobless persons against the unemployment rate; a State crime rate against
the national rates); the rest are loose (the water table or tomorrow's rain against rainfall
history, wages against the unemployment rate, hospital beds against NFHS indicators). The reply
says the measures differ in each case, so no answer is replaced, but the rule for offering a table
should be made stricter (only the same measure at another place, period or level, or a measure
that contains the asked one) and checked on development items.

### 9.5 Response to the final project review

The final review (December 2026) found that the application does what it is meant to do and asked
for two improvements and named five remaining gaps. The changes are on the branch
`feature/m6-feedback-backlog`, after the evaluated code freeze (`CHANGELOG.md`, "Unreleased").

| # | Review point | Response | Evidence |
| --- | --- | --- | --- |
| 1 | Conversations limited to two turns; increase to five | The memory kept five turns and the intent model saw them, but descriptions and explanations were given only the last two. The window is now one setting (`limits.history_turns: 5`, `configs/agent.yaml`) used for memory, intent, descriptions and explanations; the page numbers the turns and says how many are used | `tests/test_review_feedback.py` (a sixth turn sees the five before it) |
| 2 | Clickable domain tags with what each domain holds | Tags Labour, Agriculture, Rainfall, Prices and Economy, Health and Crime at the top of the page; each opens the tables of the domain with their measures and units, the attributes that split them (crop, season, sector ...), the periods covered and the places at each level, plus example questions. The description is built by code from the published tables (`tools/domain_guide.py`, `GET /api/domains`, `configs/domains.yaml`), so it always matches the data | `docs/figures/m6/09_domain_tags.png`; tests: all 14 tables are under a tag |
| 3 | Evaluated (Kev) and deployed (Jev) configurations differ | Stated in Sections 8.1 and 9.2 with the component-level evidence (domain decision: equal on human labels, Jev slightly better inside the agent and on hard messages); the end-to-end accuracy of the deployed configuration is stated as not measured | Sections 6.3, 8.1 |
| 4 | One VM without redundancy | Containers restart on failure; the API now has a Docker health check that covers the warm-up; recovery is a restart or a redeployment of a commit, with the local stack as fallback. Redundancy (a second VM or a managed instance group) remains future work | `docker-compose.yml`, `deployment/README.md` Sections 6 and 10 |
| 5 | Conversation state and rate limits in memory | Conversation memory and the run log were already SQLite files on the API's volume (kept across restarts); the rate-limit and daily-cap counters, which lived in process memory, are now in a SQLite file too, shared by every API worker on the VM and kept across restarts. A database shared across machines remains future work | `app/api/limits.py`; tests: two workers share one count, a restart keeps it |
| 6 | Monitoring of failures, response times and model usage | `GET /api/metrics?hours=N` summarises the run log: outcomes and failure causes, deadline hits, turn and first-event latency (p50, p95), model calls, tokens and cost, routing backends, and which objective thresholds the window breaks; `deployment/check_health.sh` checks liveness and these thresholds from cron and writes OK or ALERT lines to the system log | `src/analyst/monitoring.py`; tests |
| 7 | Unfamiliar data and questions; plan errors with valid SQL | Stated as a limitation (Section 9.2); future work 1 (plan verification) and 8 (a blind test set and refreshed tables) | Section 9.3 |
