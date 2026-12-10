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
to 0.700 (optimised intent prompt) and to 0.814 for the final version, with the gain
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
  blind set written by a team member who did not build the agent was planned and not delivered.
- **Deployment.** One VM, no redundancy; Kev is not hosted (no GPU quota on the trial account), so
  the deployment routes with Jev; limits are counted in memory (`deployment/README.md`, Section 10).
- **Language.** English questions with Indian place names and some Hinglish; Hindi and code-mixed
  questions were not evaluated systematically.

### 9.3 Future work

1. **Plan verification.** Compare the resolved plan with the question before execution (a second
   reading by a small model, or rules for period and place words), the main source of remaining
   errors and of the badge's over-confidence.
2. **Hosting Kev and extending it to the tool decision.** A GPU endpoint (one T4, or Cloud Run with
   a GPU scaling to zero) would let the deployment run the evaluated configuration; the joint
   tool-and-domain checkpoint reached 0.960 on the domain decision and is the starting point.
3. **Calibration on a refreshed split.** Refit the decision models' temperatures and the badge on a
   calibration split with code-mixed questions and follow-ups (the planned v6 procedure).
4. **More tables and fresher data.** The configuration-driven pipeline adds a table through a
   source configuration and a data contract; the catalogue, cards and evaluation items follow.
5. **Operations.** A shared store for limits and conversation memory, more API workers behind the
   same proxy, and tracing of production turns for drift (the run log already records every node).
