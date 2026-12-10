# Reproducibility

How to reproduce the reported results from a fresh copy of the repository, and the record of the
fresh-clone check made before submission.

## How to reproduce

```bash
git clone https://github.com/sathyaIITM/Group-4-DS-and-AI-Lab-Project.git
cd Group-4-DS-and-AI-Lab-Project
python3.13 -m venv .venv && source .venv/bin/activate        # Python 3.12 or 3.13
python -m pip install -e ".[dev,retrieval,eval,optimise]" -c requirements.lock.txt
python scripts/reproduce.py
```

`scripts/reproduce.py` runs three steps in sequence and needs no API key and no cloud credit:

1. **check**: the required packages are importable; if `data/processed/` is empty it unpacks the
   frozen data release `data/release/data_processed_m6.zip` (14 observation tables and the
   catalogue, GODL-India, SHA-256 `d8320b15...3180` checked before unpacking).
2. **tests**: the full test suite.
3. **results**: re-scores the committed agent runs of the final evaluation with the scorer and
   analysis scripts of the final report, writes the reports to `outputs/reproduce/` and compares
   every value with the committed reports in `outputs/reports/m6_test/` and
   `outputs/reports/m6_rating/`. It ends with `REPRODUCED` when every value matches.

Other steps: `--steps data` rebuilds the tables from data.gov.in (needs `DATA_GOV_IN_API_KEY`);
`--steps live` prints the paid commands that re-run the agent (Gemini on Vertex AI and Kev). Live
runs are not deterministic, so new runs vary within the range the report gives over three runs.
The README, section "Reproducing the results", maps every reported result to its command.

## Record of the fresh-clone checks

### Independent check

| Item | Record |
| --- | --- |
| Performed by | Shaoni Samanta (T1), who did not assemble the repository |
| Date | 10 December 2026, evening (IST) |
| Starting point | Fresh clone of the public repository on her own machine, following only the README and this file |
| Command | `python scripts/reproduce.py` |
| Key results reproduced | Yes (the run ended with `REPRODUCED`) |
| Deviations or issues | None reported |

### Check by the integrator (before the independent check)

| Item | Record |
| --- | --- |
| Performed by | Sathya Prakash (T3, who integrated the repository) |
| Date | 10 December 2026, 22:30-23:00 IST |
| Machine | macOS 27.2 on Apple silicon (arm64), Python 3.13.14 |
| Starting point | Fresh `git clone` of the public repository into a new, empty folder outside the working copy; new virtual environment; packages installed from `pyproject.toml` with `requirements.lock.txt` as constraints; no files copied from the team's working copy except as noted below |
| Commit checked | `main` at `35dbfa1`, then `docs/milestone-6` at `51a11a0` (human rating added), with `scripts/reproduce.py` as committed in this change |
| Command | `python scripts/reproduce.py` |
| Tests | 957 passed, 18 skipped, 0 failed (54 s) |
| Results | 14 committed reports re-generated; 0 differing values (152 s). Headline: v5 end-to-end success 0.814 on the 140 test items (mean of three runs); abstention precision 0.829, 0.854, 0.857 per run; 0.829 on the 39 held-out items; v5 against v3 +0.124, McNemar p = 0.0009; human rating O2 0.95, O8 0.983 |
| Key results reproduced | Yes |

### Deviations and issues found

1. **Data missing from a fresh clone (fixed).** The first run failed at the results step: the
   scorer recomputes each gold answer from the tables in `data/processed/`, which were not in git
   (only obtainable by rebuilding from data.gov.in with an API key, or from the team Drive). Fix:
   the frozen data release used for every reported result is now committed at
   `data/release/data_processed_m6.zip` (7.6 MB; GODL-India permits redistribution with
   attribution, see `docs/LICENSES.md`) and `reproduce.py` unpacks it after checking its SHA-256.
   The second run, with the release unpacked, reproduced every value.
2. **Not re-run.** Live agent runs (cost, and non-deterministic by nature), Kev training (needs a
   T4 GPU, about 54 minutes per run) and the deployed-latency measurement were not repeated; their
   committed outputs and commands are listed in the README.
