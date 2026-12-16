"""Single entry point that reproduces the reported results from a fresh clone.

    python scripts/reproduce.py                 # check, tests, results (no model call, no cost)
    python scripts/reproduce.py --steps results # only re-score the committed runs
    python scripts/reproduce.py --steps data    # rebuild data/processed/ (needs an API key)
    python scripts/reproduce.py --steps live    # print the paid commands that re-run the agent

Steps, in order:

1. ``check``: the packages the pipeline imports; if ``data/processed/`` is empty, unpacks the
   frozen data release ``data/release/data_processed_m6.zip`` (SHA-256 checked), the tables
   behind every reported result.
2. ``data`` (optional): download the raw tables, run the preparation pipeline and rebuild the
   manifest (``scripts/download_raw.py``, ``scripts/run_pipeline.py``,
   ``scripts/build_manifest.py``).
3. ``tests``: the test suite (``python -m pytest -q``). Tests that need the git-ignored tables skip
   when ``data/processed/`` is empty.
4. ``results``: re-scores the committed agent runs in ``outputs/predictions/`` with the scorer and
   analysis scripts used in the final report, writes the new reports to ``outputs/reproduce/``,
   and compares every number with the committed reports in ``outputs/reports/``. Scoring is
   deterministic and calls no model, so every number must match.
5. ``live`` (optional): prints the commands that re-run the agent on the test sets. They call
   Gemini on Vertex AI (about USD 2.3 per run of 140 items) and Kev, and are not run by this script.

Exit status 0 means every step run passed and every compared number matched.
"""

# ruff: noqa: D103, S603
from __future__ import annotations

import argparse
import importlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import zipfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRED = Path("outputs/predictions")
REPORTS = Path("outputs/reports/m6_test")
OUT = Path("outputs/reproduce")
TEST_SETS = [
    "data/eval/e2e_test.v1.jsonl",
    "data/eval/e2e_test_ext.v1.jsonl",
    "data/eval/e2e_test_t1.v1.jsonl",
]
HELDOUT = ["data/eval/e2e_heldout_m6_t3.v1.jsonl"]
# Keys that record when or where a report was written, not what it measured.
VOLATILE = {
    "scored_at",
    "fitted",
    "compared_at",
    "generated_at",
    "created_at",
    "path",
    "out",
    "table",
}
DATA_RELEASE = Path("data/release/data_processed_m6.zip")
DATA_RELEASE_SHA256 = "d8320b152f0d3b0cbccb3e4a79e59de28d763768081fccf6bc633a531a393180"
PACKAGES = ["duckdb", "pydantic", "langgraph", "sqlglot", "fastapi", "pytest", "yaml"]


def runs(pattern: str) -> list[str]:
    files = sorted(str(p) for p in PRED.glob(pattern))
    if not files:
        raise SystemExit(f"no committed run files match {PRED / pattern}")
    return files


def sh(args: list[str], env: dict[str, str] | None = None) -> None:
    print("  $", " ".join(args), flush=True)
    full_env = {**os.environ, "PYTHONPATH": f"src{os.pathsep}.", **(env or {})}
    subprocess.run(args, cwd=ROOT, env=full_env, check=True)


def py(*args: str) -> list[str]:
    return [sys.executable, *args]


def step_check() -> None:
    print(f"  Python {sys.version.split()[0]} at {sys.executable}")
    missing = []
    for name in PACKAGES:
        try:
            importlib.import_module(name)
        except ImportError:
            missing.append(name)
    if missing:
        raise SystemExit(
            f"missing packages {missing}: run "
            'python -m pip install -e ".[dev,retrieval,eval,optimise]" -c requirements.lock.txt'
        )
    tables = sorted((ROOT / "data" / "processed").glob("obs_*.parquet"))
    if not tables:
        unpack_data_release()
        tables = sorted((ROOT / "data" / "processed").glob("obs_*.parquet"))
    print(f"  data/processed/: {len(tables)} observation tables")


def unpack_data_release() -> None:
    """Unzip the frozen data release (the tables behind the reported results) after checking it."""
    release = ROOT / DATA_RELEASE
    digest = sha256(release.read_bytes()).hexdigest()
    if digest != DATA_RELEASE_SHA256:
        raise SystemExit(f"{DATA_RELEASE} has SHA-256 {digest}, expected {DATA_RELEASE_SHA256}")
    with zipfile.ZipFile(release) as archive:
        archive.extractall(ROOT)
    print(f"  unpacked {DATA_RELEASE} (SHA-256 verified) into data/processed/")


def step_data() -> None:
    if not os.environ.get("DATA_GOV_IN_API_KEY"):
        raise SystemExit("set DATA_GOV_IN_API_KEY (free key from data.gov.in) in .env or the shell")
    sh(py("scripts/download_raw.py"))
    sh(py("scripts/run_pipeline.py"))
    sh(py("scripts/build_manifest.py"))
    print("  compare the hashes with data/MANIFEST.md")


def step_tests() -> None:
    sh(py("-m", "pytest", "-q", "-p", "no:cacheprovider"))


def score_all() -> list[tuple[Path, Path]]:
    """Re-run the final-report scoring into outputs/reproduce/; return (committed, new) pairs."""
    out = ROOT / OUT
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    pairs: list[tuple[Path, Path]] = []

    def pair(name: str) -> None:
        pairs.append((ROOT / REPORTS / name, out / name))

    # End-to-end success, abstention precision and error categories per version (scorer v3).
    for version, pattern in (
        ("v3", "m6_test140_v3_r*.jsonl"),
        ("v4", "m6_test140_v4_r*.jsonl"),
        ("v5", "m6f4_test_v5_r*.jsonl"),
    ):
        name = f"m6f4_test140_{version}_scorer_v3.json"
        sh(
            py(
                "-m",
                "analyst.evaluation.e2e_eval",
                "score",
                "--scorer",
                "v3",
                "--predictions",
                *runs(pattern),
                "--gold",
                *TEST_SETS,
                "--out",
                str(OUT / name),
            )
        )
        pair(name)
    # Paired comparisons (McNemar and bootstrap) on the 140 items.
    for base in ("v4", "v3"):
        name = f"m6f4_compare_v5_vs_{base}.json"
        sh(
            py(
                "-m",
                "analyst.evaluation.e2e_eval",
                "compare",
                "--scorer",
                "v3",
                "--a",
                *runs(f"m6_test140_{base}_r*.jsonl"),
                "--b",
                *runs("m6f4_test_v5_r*.jsonl"),
                "--gold",
                *TEST_SETS,
                "--out",
                str(OUT / name),
            )
        )
        pair(name)
    # Claim support (O2), chart appropriateness (O8), confidence badge (O3).
    v5 = runs("m6f4_test_v5_r*.jsonl")
    sh(
        py(
            "scripts/m6_claim_support.py",
            "--runs",
            *v5,
            "--out",
            str(OUT / "m6f4_test_v5_claim_support"),
        )
    )
    pair("m6f4_test_v5_claim_support.json")
    sh(
        py(
            "scripts/m6_chart_check.py",
            "--runs",
            *v5,
            "--out",
            str(OUT / "m6f4_test_v5_chart_check"),
        )
    )
    pair("m6f4_test_v5_chart_check.json")
    sh(
        py(
            "scripts/m6_fit_badge.py",
            "evaluate",
            "--runs",
            *v5,
            "--gold",
            *TEST_SETS,
            "--out",
            str(OUT / "m6f4_test_v5_badge_frozen"),
        )
    )
    pair("m6f4_test_v5_badge_frozen.json")
    # Held-out set: success and the badge with the frozen and the recalibrated table.
    held = runs("m6f4_heldout_t3_v5_r*.jsonl")
    name = "m6f4_heldout_t3_v5_scorer_v3.json"
    sh(
        py(
            "-m",
            "analyst.evaluation.e2e_eval",
            "score",
            "--scorer",
            "v3",
            "--predictions",
            *held,
            "--gold",
            *HELDOUT,
            "--out",
            str(OUT / name),
        )
    )
    pair(name)
    sh(
        py(
            "scripts/m6_fit_badge.py",
            "evaluate",
            "--runs",
            *held,
            "--gold",
            *HELDOUT,
            "--out",
            str(OUT / "m6f4_heldout_t3_v5_badge_frozen"),
        )
    )
    pair("m6f4_heldout_t3_v5_badge_frozen.json")
    table = OUT / "m6f4_badge_table_recalibrated_on_test140.json"
    shutil.copy(ROOT / "configs" / "confidence_badge.json", ROOT / table)
    sh(
        py(
            "scripts/m6_fit_badge.py",
            "fit",
            "--runs",
            *v5,
            "--gold",
            *TEST_SETS,
            "--table",
            str(table),
        )
    )
    pair(table.name)
    sh(
        py(
            "scripts/m6_fit_badge.py",
            "evaluate",
            "--runs",
            *held,
            "--gold",
            *HELDOUT,
            "--table",
            str(table),
            "--out",
            str(OUT / "m6f4_heldout_t3_v5_badge_recalibrated"),
        )
    )
    pair("m6f4_heldout_t3_v5_badge_recalibrated.json")
    # Scripts that write to a fixed folder: keep the committed copy, run, compare, restore.
    fixed = [
        (
            ["scripts/m6_error_categories.py", "--prefix", "m6f4_split", "--versions", "v5"],
            ROOT / REPORTS / "m6f4_split_error_categories.json",
        ),
        (["scripts/m6_rating.py", "score"], ROOT / "outputs/reports/m6_rating/rating_m6.json"),
        # After the submission: objectives in the form of the Milestone 1 plan (final report,
        # Section 7.10) and the effect of the later chart-rule change on the recorded charts.
        (
            ["scripts/m6fb_objectives_vs_m1.py"],
            ROOT / "outputs/reports/m6_feedback/objectives_vs_m1.json",
        ),
        (
            ["scripts/m6fb_chart_rule_impact.py"],
            ROOT / "outputs/reports/m6_feedback/chart_rule_impact.json",
        ),
        (
            ["scripts/m6fb_regression.py"],
            ROOT / "outputs/reports/m6_feedback/regression.json",
        ),
    ]
    for args, target in fixed:
        if not target.exists():
            print(f"  skip {args[0]}: {target.relative_to(ROOT)} not committed")
            continue
        kept = out / "committed" / target.name
        kept.parent.mkdir(exist_ok=True)
        siblings = [target, target.with_suffix(".md")]
        for f in siblings:
            if f.exists():
                shutil.copy(f, kept.parent / f.name)
        sh(py(*args))
        shutil.copy(target, out / target.name)
        for f in siblings:
            if (kept.parent / f.name).exists():
                shutil.copy(kept.parent / f.name, f)
        pairs.append((kept, out / target.name))
    return pairs


def leaves(value: object, prefix: str = "") -> dict[str, object]:
    """Flatten a report to {path: number or string}, without volatile keys."""
    found: dict[str, object] = {}
    if isinstance(value, dict):
        for key, item in value.items():
            if key not in VOLATILE:
                found.update(leaves(item, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            found.update(leaves(item, f"{prefix}[{i}]"))
    elif isinstance(value, (int, float, str, bool)) or value is None:
        found[prefix] = value
    return found


def same(a: object, b: object) -> bool:
    if isinstance(a, float) and isinstance(b, (int, float)) and not isinstance(b, bool):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12)
    if isinstance(a, str) and isinstance(b, str) and ("/" in a or "\\" in a):
        return Path(a).name == Path(b).name  # paths may differ between machines
    return a == b


def step_results() -> bool:
    pairs = score_all()
    print("\n  Committed report                                   values  differing")
    ok = True
    for committed, new in pairs:
        a = leaves(json.loads(committed.read_text(encoding="utf-8")))
        b = leaves(json.loads(new.read_text(encoding="utf-8")))
        diff = [k for k in a.keys() | b.keys() if k not in a or k not in b or not same(a[k], b[k])]
        ok &= not diff
        print(f"  {committed.name:<50} {len(a):>6}  {len(diff):>9}")
        for k in sorted(diff)[:5]:
            print(f"      {k}: committed {a.get(k)!r}, reproduced {b.get(k)!r}")
    headline = json.loads((ROOT / OUT / "m6f4_test140_v5_scorer_v3.json").read_text())
    held = json.loads((ROOT / OUT / "m6f4_heldout_t3_v5_scorer_v3.json").read_text())
    cmp3 = json.loads((ROOT / OUT / "m6f4_compare_v5_vs_v3.json").read_text())
    print("\n  Headline results (final report, Section 7):")
    print(
        "    v5 end-to-end success, 140 test items, mean of 3 runs: "
        f"{headline['success_rate_mean']:.3f}"
    )
    ap = [r["abstention_precision"] for r in headline["runs"]]
    print(f"    v5 abstention precision (O4), per run: {', '.join(f'{x:.3f}' for x in ap)}")
    print(f"    v5 end-to-end success, 39 held-out items: {held['success_rate_mean']:.3f}")
    print(
        f"    v5 minus v3: {cmp3['difference_b_minus_a']:+.3f}, "
        f"McNemar p = {cmp3['mcnemar']['p_value_exact']:.4f}"
    )
    return ok


def step_live() -> None:
    print(
        "  These calls spend cloud credit (about USD 2.3 per run of 140 items) and need\n"
        "  GOOGLE_CLOUD_PROJECT, Application Default Credentials, TYPESAFE_API_KEY and Kev served\n"
        "  locally (scripts/serve_kev.sh models/checkpoints/ep3_s2; KEV_BASE_URL). Not run here.\n"
    )
    for r in (1, 2, 3):
        print(
            "  python -m analyst.evaluation.e2e_eval run --live --yes --workers 1 --version v5 "
            f"--experiment m6f4_test_v5_r{r} --set {' '.join(TEST_SETS)} "
            f"--out outputs/predictions/m6f4_test_v5_r{r}.jsonl"
        )
    print(
        "  Live runs differ from run to run (the hosted model is not deterministic); the report\n"
        "  gives the range of three runs. Re-score new runs with --steps results."
    )


STEPS = {
    "check": step_check,
    "data": step_data,
    "tests": step_tests,
    "results": step_results,
    "live": step_live,
}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--steps", nargs="+", choices=list(STEPS), default=["check", "tests", "results"]
    )
    args = parser.parse_args()
    os.chdir(ROOT)
    passed = True
    for name in [s for s in STEPS if s in args.steps]:
        start = time.time()
        print(f"\n== {name}", flush=True)
        try:
            result = STEPS[name]()
            passed &= result is not False
            status = "ok" if result is not False else "NUMBERS DIFFER"
        except subprocess.CalledProcessError as exc:
            passed, status = False, f"FAILED ({exc.returncode})"
        print(f"== {name}: {status} in {time.time() - start:.0f} s", flush=True)
    print("\nREPRODUCED" if passed else "\nNOT REPRODUCED: see the lines above")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
