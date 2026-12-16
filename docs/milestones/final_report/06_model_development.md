## 6. Model Development and Hyperparameter Tuning

The agent uses three kinds of model, and each is developed differently:

| Model | Role | How it was developed |
| --- | --- | --- |
| Gemini `gemini-3.5-flash-lite` (hosted) | Intent, SQL, narration, clarifying questions | Used as provided; prompts versioned, and the intent prompt optimised with GEPA (Section 6.4) |
| Jev (hosted decision model) | Tool selection; reference for the domain decision | Used zero-shot with the team's calibration |
| Kev-0.8B (open decision model) | Domain decision | Fine-tuned with LoRA on the team's routing data, calibrated, gated against Jev (Sections 6.1-6.3) |

The decision to fine-tune a small decision model rather than a text-to-SQL model was taken in
Milestone 1: compute was limited to free T4 GPUs, and errors in the system arise more often in
reading the question and routing it than in writing SQL.

### 6.1 Training setup

| Item | Value |
| --- | --- |
| Model | `Qwen/Qwen3.5-0.8B-Base` with a rank-16 LoRA adapter (alpha 32, dropout 0.05, all linear modules) and a pointer head over the options; warm start from the released Kev-0.8B |
| Data | Routing data v2: 1,876 training, 322 calibration and 355 development records (written rules, paraphrases and a teacher model; split by template group with leakage checks) |
| Test set | `dev_human`: 198 messages labelled by two team members and adjudicated (Cohen's kappa 0.88 for domain); never used for training, selection or calibration |
| Optimiser | AdamW, weight decay 0.01; OneCycle schedule with 10% warm-up; gradient clipping at norm 1.0 |
| Loss | Cross-entropy over the options |
| Regularisation | LoRA (frozen base), dropout, weight decay; on-the-fly augmentation (option order shuffled, distractor options added); 324 paraphrased records |
| Hardware | Kaggle and Colab Tesla T4, fp32 (the T4 has no bf16) |
| Calibration | One temperature per run, fitted by NLL on the calibration split |

### 6.2 Hyperparameter search and selection

The search varied one factor at a time from a default recipe (B0: learning rate 2e-5, two epochs,
warm start), with three B0 seeds to measure the noise floor. The selection rule was fixed in
advance: lowest development NLL after temperature, and a setting other than B0 only if it beats
the mean of the B0 seeds by more than their range.

| Run | Change from B0 | Development NLL | Development accuracy |
| --- | --- | --- | --- |
| B0, seeds 0/1/2 | - | 0.035 / 0.037 / 0.053 | 0.992 |
| `lr1e-05` | Learning rate 1e-5 | 0.076 | 0.986 |
| `lr4e-05` | Learning rate 4e-5 | 0.025 | 0.994 |
| `ep1` | One epoch | 0.140 | 0.966 |
| `ep3` | Three epochs | 0.024 | 0.994 |
| `base_r16` | No warm start | 0.034 | 0.989 |
| `ep3`, seeds 1 and 2 (Milestone 5) | Three epochs | 0.024, 0.019 | 0.997 |

A lower learning rate and a shorter horizon under-train; three epochs was the only setting below
the B0 noise threshold, and among its three seeds seed 2 (`ep3_s2`) has the lowest NLL and is
served. Training took 53.9 minutes on one T4 (705 optimiser steps; peak memory 6.8 GB). Records:
`outputs/reports/kev_runs_table.md`, `outputs/reports/kev_selection.json`; Milestone 4 report,
Part B.

### 6.3 Results of the decision models

| Model (`dev_human`, 198 messages) | Domain accuracy | ECE | Tool accuracy |
| --- | --- | --- | --- |
| Kev-0.8B zero-shot | 0.783 | 0.081 | 0.369 |
| **Kev-0.8B `ep3_s2` (served)** | **0.975** | **0.024** | - |
| Kev-0.8B joint (tool and domain) | 0.960 | 0.021 | 0.798 |
| Laya, matched protocol | 0.955-0.965 | 0.030-0.035 | 0.641 |
| Jev (hosted reference) | 0.970 | 0.034 | 0.763 |

- **Gate.** `ep3_s2` passes the gate fixed in advance (within 3 points of Jev, ECE at most 0.10) and
  serves the domain decision from v4, with a cascade to Jev below a calibrated confidence of 0.408,
  set on the calibration split at a 5% error budget.
- **Tool selection.** A joint model trained on both decisions, combined with a cascade to Jev, scores
  0.833 against Jev's 0.763 on tool selection (p = 0.016), but shows no measurable gain inside the
  agent; tool selection therefore stays on Jev.
- **Matched comparison.** Under one protocol (same data, augmentation, search, seeds, selection and
  hardware; 27 runs, 19.3 T4-hours), Kev matches or exceeds Laya on both decisions and holds its
  accuracy on a table withheld from training (14 of 15), where Laya drops (13 to 10).
- **Hard cases.** On 80 hard messages (`stress_v1`: Hindi, Hinglish, typos, unfamiliar measures) Kev
  scores 0.838 against Jev's 0.925 and its calibration degrades (ECE 0.117). The recalibration
  on a calibration split with such messages (the planned v6 procedure) was not carried out in
  Milestone 6; hard cases remain a known weakness (Section 9).

### 6.4 Prompt optimisation (GEPA)

The intent prompt, the step where most errors began in Milestone 4, was optimised with GEPA
(reflective prompt evolution, DSPy 3.5): 66 development items (43 for training, 23 for
validation), a metric that checks the action and the places, periods and indicators against the
structured gold, the hosted model as task model and a larger model for reflection, and a budget of
300 metric calls. The validation score rose from 0.812 to 0.899 (USD 3.35, 16 minutes); the chosen
prompt keeps the original rules and adds five. On the test set it adds 3.5 points over v2 on 100
items and 8.7 points on the blind items (indicative). Record: `outputs/reports/gepa_v3.json`.

### 6.5 Milestone 6 components

Milestone 6 adds no trained model. Its verification components are deterministic and were built
and calibrated on development items only:

- a number check that accepts rounding to the stated precision, scale words and converted mass
  units (bales of 170 and 180 kg, quintals, tonnes), and recomputes changes and shares from the
  result;
- a claim and intent check of superlatives, directions, comparisons, places and periods;
- a confidence badge whose levels are set by rules. Its probabilities are fitted on development
  runs and evaluated on the test and held-out runs (ECE 0.067 and 0.033; the Milestone 5 badge had
  0.13-0.14). The top level is over-confident on the test set, so the interface shows the badge as
  a label with its reasons and no probability (Section 7.6).
