"""Latency of the deployed app (objective O5, task C6): time to the first streamed event, and
total time per question, p50 and p95.

    python scripts/m6_latency.py --base https://<host> --n 20 --yes

Questions are the first `--n` single-turn development items of `data/eval/e2e_dev_m5.v1.jsonl`
(never test items), sent one at a time to `POST /api/stream`. Against a live deployment each
question calls the hosted model (about USD 0.01 a question), so `--yes` is required unless
`/api/status` reports stub mode. The run reads `/api/status` first and records the deployed
commit, version and mode with the results in `outputs/reports/m6_latency/`.

Targets (O5): first event at most 1.5 s; p95 of the whole turn at most 20 s.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

FIRST_EVENT_TARGET_S = 1.5
P95_TARGET_S = 20.0


def percentile(values: list[float], q: float) -> float:
    """Nearest-rank percentile (q in 0-100) of a non-empty list."""
    ordered = sorted(values)
    rank = max(1, round(q / 100 * len(ordered) + 0.5 - 1e-9))
    return ordered[min(rank, len(ordered)) - 1]


def questions(path: Path, n: int) -> list[dict[str, str]]:
    """The first n single-turn development questions."""
    items = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return [{"id": i["id"], "question": i["question"]} for i in items if not i.get("prior_turns")][
        :n
    ]


def one(client: httpx.Client, base: str, question: str, headers: dict[str, str]) -> dict:
    """Stream one question; return first-event, answer and total times and the outcome."""
    start = time.perf_counter()
    first = answer_at = None
    outcome, stages, event = None, 0, ""
    with client.stream(
        "POST", f"{base}/api/stream", json={"question": question}, headers=headers
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line.startswith("event:"):
                event = line[6:].strip()
                if first is None:
                    first = time.perf_counter() - start
                stages += event == "stage"
            elif line.startswith("data:") and event == "answer":
                answer_at = time.perf_counter() - start
                outcome = (json.loads(line[5:]) or {}).get("outcome")
    total = time.perf_counter() - start
    return {
        "first_event_s": round(first or total, 3),
        "answer_s": round(answer_at or total, 3),
        "total_s": round(total, 3),
        "stages": stages,
        "outcome": outcome,
    }


def main() -> int:
    """Measure, summarise and write JSON and Markdown."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True, help="e.g. https://34.93.10.20.sslip.io")
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--items", type=Path, default=Path("data/eval/e2e_dev_m5.v1.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("outputs/reports/m6_latency"))
    parser.add_argument("--access-code", default="")
    parser.add_argument("--yes", action="store_true", help="confirm spend in live mode")
    parser.add_argument("--insecure", action="store_true", help="local Caddy certificate")
    parser.add_argument("--pause", type=float, default=6.5, help="seconds between questions")
    args = parser.parse_args()

    base = args.base.rstrip("/")
    headers = {"X-Access-Code": args.access_code} if args.access_code else {}
    with httpx.Client(timeout=90, verify=not args.insecure) as client:
        status = client.get(f"{base}/api/status").json()
        if status.get("agent_mode") == "live" and not args.yes:
            print(f"live mode: {args.n} questions, about USD {0.012 * args.n:.2f}; add --yes")
            return 2
        rows = []
        for item in questions(args.items, args.n):
            result = one(client, base, item["question"], headers)
            rows.append({"id": item["id"], **result})
            print(item["id"], result)
            time.sleep(args.pause)  # default 6.5 s keeps under 10 questions a minute

    firsts = [r["first_event_s"] for r in rows]
    totals = [r["total_s"] for r in rows]
    summary = {
        "n": len(rows),
        "first_event_p50_s": round(statistics.median(firsts), 3),
        "first_event_p95_s": round(percentile(firsts, 95), 3),
        "first_event_max_s": round(max(firsts), 3),
        "total_p50_s": round(statistics.median(totals), 3),
        "total_p95_s": round(percentile(totals, 95), 3),
        "total_max_s": round(max(totals), 3),
        "first_event_target_met": max(firsts) <= FIRST_EVENT_TARGET_S,
        "p95_target_met": percentile(totals, 95) <= P95_TARGET_S,
    }
    meta = {
        "base": base,
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "status": status,
        "items": str(args.items),
    }
    tag = f"{status.get('agent_mode')}_{status.get('agent_version')}_{status.get('git_commit')}"
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"meta": meta, "summary": summary, "rows": rows}
    (args.out / f"latency_{tag}.json").write_text(json.dumps(report, indent=2) + "\n")
    md = [
        f"# Latency of the deployed app ({tag})",
        "",
        f"{summary['n']} development questions from `{args.items}`, one at a time, "
        f"measured from outside the VM on {meta['measured_at']}.",
        "",
        "| Measure | p50 (s) | p95 (s) | Max (s) | Target |",
        "| --- | --- | --- | --- | --- |",
        f"| First streamed event | {summary['first_event_p50_s']} | "
        f"{summary['first_event_p95_s']} | {summary['first_event_max_s']} | at most 1.5 s |",
        f"| Whole turn | {summary['total_p50_s']} | {summary['total_p95_s']} | "
        f"{summary['total_max_s']} | p95 at most 20 s |",
        "",
        "| Id | First event (s) | Answer (s) | Stages | Outcome |",
        "| --- | --- | --- | --- | --- |",
    ]
    md += [
        f"| {r['id']} | {r['first_event_s']} | {r['answer_s']} | {r['stages']} | {r['outcome']} |"
        for r in rows
    ]
    (args.out / f"latency_{tag}.md").write_text("\n".join(md) + "\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
