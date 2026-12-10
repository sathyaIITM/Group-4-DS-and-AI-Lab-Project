"""Parity of the asynchronous agent with the synchronous one: the same questions through the stub
graph (`invoke_graph`) of two checkouts, final states compared field by field.

    git worktree add --detach ../base 7d48bad          # m6-freeze, the synchronous agent
    python scripts/m6_async_parity.py --base ../base   # writes outputs/reports/m6_async/

Each checkout runs in its own process and empty working directory (configs and data linked in),
so conversation memory and run logs start empty for both. Run and conversation ids, timestamps
and latencies are left out, and random ids (UUIDs, e.g. `ev_<uuid>`) are masked: they differ on
every run of the same code. Questions: development, provenance-demonstration and guardrail items
(never test items). Free: no model call.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETS = (
    "e2e_dev.v1.jsonl",
    "e2e_dev_extra.v1.jsonl",
    "e2e_dev_m5.v1.jsonl",
    "e2e_dev_m6.v1.jsonl",
    "provenance_demo.v1.jsonl",
    "guardrails_v1.jsonl",
)
VOLATILE = {
    "run_id",
    "conversation_id",
    "started_at",
    "created_at",
    "built_at",
    "latency_ms",
    "exec_ms",
    "evidence_id",
    "report_id",
    "at",  # event timestamps
}
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def _clean(value: object) -> object:
    """The state without volatile fields."""
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in sorted(value.items()) if k not in VOLATILE}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    return value


def dump(repo: Path, out: Path, version: str, files: list[Path]) -> None:
    """Run every question through the stub graph of `repo`; write one normalised state a line."""
    for name in ("configs", "data"):
        if not Path(name).exists():
            Path(name).symlink_to(repo / name)
    sys.path[:0] = [str(repo / "src"), str(repo)]
    os.environ["AGENT_LLM"] = "stub"
    from analyst.agents.graph import invoke_graph
    from analyst.agents.state import AnalystState, RunConfig

    config = RunConfig.from_files(version)
    with out.open("w", encoding="utf-8") as handle:
        for path in files:
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                item = json.loads(line)
                conversation = str(uuid.uuid5(uuid.NAMESPACE_URL, item["id"]))
                for turn in [*(item.get("prior_turns") or []), item["question"]]:
                    state = invoke_graph(
                        AnalystState(
                            run_id=str(uuid.uuid4()),
                            conversation_id=conversation,
                            question=turn,
                            config=config,
                            meta={},
                        )
                    )
                text = json.dumps(_clean(state.model_dump(mode="json")), sort_keys=True)
                record = {"id": item["id"], "outcome": state.outcome, "state": text}
                handle.write(json.dumps(record) + "\n")


def compare(base: Path, new: Path) -> dict[str, object]:
    """Identical, different (with ids) and the outcomes covered."""
    a = {r["id"]: r for r in map(json.loads, base.read_text().splitlines())}
    b = {r["id"]: r for r in map(json.loads, new.read_text().splitlines())}
    different = [
        q for q in a if UUID.sub("<uuid>", a[q]["state"]) != UUID.sub("<uuid>", b[q]["state"])
    ]
    outcomes: dict[str, int] = {}
    for record in a.values():
        outcomes[str(record["outcome"])] = outcomes.get(str(record["outcome"]), 0) + 1
    return {
        "questions": len(a),
        "identical": len(a) - len(different),
        "different": different,
        "outcomes": outcomes,
    }


def main() -> int:
    """Dump both checkouts for each version and write the comparison."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", type=Path, required=True, help="checkout of the sync agent")
    parser.add_argument("--versions", nargs="+", default=["v0", "v5"])
    parser.add_argument("--out", type=Path, default=Path("outputs/reports/m6_async"))
    parser.add_argument(
        "--dump", nargs=3, metavar=("REPO", "OUT", "VERSION"), help=argparse.SUPPRESS
    )
    args = parser.parse_args()
    files = [ROOT / "data" / "eval" / name for name in SETS]
    if args.dump:
        dump(Path(args.dump[0]).resolve(), Path(args.dump[1]).resolve(), args.dump[2], files)
        return 0

    args.out.mkdir(parents=True, exist_ok=True)
    commits = {
        name: subprocess.run(  # noqa: S603
            ["git", "-C", str(path), "rev-parse", "--short=12", "HEAD"],  # noqa: S607
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        for name, path in (("base", args.base.resolve()), ("new", ROOT))
    }
    report: dict[str, object] = {"commits": commits, "sets": list(SETS), "versions": {}}
    for version in args.versions:
        outputs = {}
        for name, repo in (("base", args.base.resolve()), ("new", ROOT)):
            out = Path(tempfile.mkdtemp()) / f"{name}_{version}.jsonl"
            work = tempfile.mkdtemp()
            subprocess.run(  # noqa: S603
                [
                    sys.executable,
                    "-I",
                    __file__,
                    "--base",
                    ".",
                    "--dump",
                    str(repo),
                    str(out),
                    version,
                ],
                cwd=work,
                check=True,
                stderr=subprocess.DEVNULL,
            )
            outputs[name] = out
        report["versions"][version] = compare(outputs["base"], outputs["new"])  # type: ignore[index]
    (args.out / "parity.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Async agent parity (stub graph, final states)",
        "",
        f"Base (synchronous) `{commits['base']}`, new (asynchronous) `{commits['new']}`; "
        f"questions from {', '.join(f'`{s}`' for s in SETS)}.",
        "",
        "| Version | Questions | Identical | Different | Outcomes covered |",
        "| --- | --- | --- | --- | --- |",
    ]
    for version, result in report["versions"].items():  # type: ignore[attr-defined]
        lines.append(
            f"| {version} | {result['questions']} | {result['identical']} | "
            f"{len(result['different'])} | {result['outcomes']} |"
        )
    (args.out / "parity.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if all(not r["different"] for r in report["versions"].values()) else 1  # type: ignore[attr-defined]


if __name__ == "__main__":
    raise SystemExit(main())
