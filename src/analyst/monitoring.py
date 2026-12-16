"""Operational metrics of the deployed agent, read from its run log (final review, 15 Dec 2026).

The review asked for "more systematic monitoring of failures, response times, model usage and
application behaviour". Every turn already writes a record to the run log (`runs`, `decisions`
tables of `outputs/runs/runs.sqlite`); this module summarises a time window of it:

- turns, outcomes, and the causes of failures and abstentions; deadline hits;
- whole-turn latency and time to the first streamed event (p50, p95, maximum);
- hosted-model calls, tokens and estimated cost (per turn and per answered turn);
- routing backends (Kev, Jev, LLM), escalations and fallbacks;
- `attention`: the objectives' thresholds that the window breaks (failure rate above 5 per cent,
  turn p95 above 20 s, first event p95 above 1.5 s).

Only counts and timings are returned, never questions or answers. Only turns served by the API
(`eval_set` "ui") are counted unless evaluation runs are asked for.
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from analyst.agents.runlog import DEFAULT_PATH

FAILURE_RATE_LIMIT = 0.05
TURN_P95_LIMIT_S = 20.0  # objective O5
FIRST_EVENT_P95_LIMIT_S = 1.5  # objective O5
ANSWERED = {"answered", "charted"}


def _percentile(values: list[float], q: float) -> float | None:
    """Nearest-rank percentile; None for no values."""
    if not values:
        return None
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, round(q * len(ordered) + 0.5) - 1))
    return ordered[k]


def _seconds(values: list[float]) -> dict[str, float | None]:
    secs = [v / 1000 for v in values]
    p50, p95 = _percentile(secs, 0.50), _percentile(secs, 0.95)
    return {
        "p50": round(p50, 2) if p50 is not None else None,
        "p95": round(p95, 2) if p95 is not None else None,
        "max": round(max(secs), 2) if secs else None,
    }


def operational_metrics(
    path: str | Path = DEFAULT_PATH, hours: float = 24.0, include_evaluation: bool = False
) -> dict[str, Any]:
    """Summary of the turns that ended in the last `hours` hours."""
    since = (datetime.now(UTC) - timedelta(hours=hours)).isoformat()
    report: dict[str, Any] = {"window_hours": hours, "since": since, "turns": 0}
    path = Path(path)
    if not path.exists():
        report["note"] = "no run log yet"
        return report
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        runs = db.execute(
            "SELECT run_id, outcome, cause, duration_ms, first_event_ms, llm_calls, tokens_in, "
            "tokens_out, cost_usd_est, deadline_hit, version, ended_at FROM runs "
            "WHERE ended_at >= ? AND (? OR eval_set = 'ui') "
            "ORDER BY ended_at",
            (since, int(include_evaluation)),
        ).fetchall()
        ids = [r["run_id"] for r in runs]
        decisions = (
            db.execute(
                "SELECT decision, backend, escalated, fallback FROM decisions WHERE run_id IN "
                "(SELECT run_id FROM runs WHERE ended_at >= ? "
                "AND (? OR eval_set = 'ui'))",
                (since, int(include_evaluation)),
            ).fetchall()
            if ids
            else []
        )
    n = len(runs)
    report["turns"] = n
    if not n:
        return report
    outcomes = Counter(str(r["outcome"]) for r in runs)
    answered = sum(outcomes[o] for o in ANSWERED)
    cost = sum(float(r["cost_usd_est"] or 0) for r in runs)
    calls = sum(int(r["llm_calls"] or 0) for r in runs)
    failure_rate = outcomes["failed"] / n
    turn = _seconds([float(r["duration_ms"]) for r in runs if r["duration_ms"] is not None])
    first = _seconds([float(r["first_event_ms"]) for r in runs if r["first_event_ms"] is not None])
    report.update(
        {
            "last_turn_at": runs[-1]["ended_at"],
            "versions": dict(Counter(str(r["version"]) for r in runs)),
            "outcomes": dict(outcomes),
            "failure_rate": round(failure_rate, 4),
            "causes": dict(Counter(str(r["cause"]) for r in runs if r["cause"])),
            "deadline_hits": sum(int(r["deadline_hit"] or 0) for r in runs),
            "turn_latency_s": turn,
            "first_event_s": first,
            "model_usage": {
                "llm_calls": calls,
                "llm_calls_per_turn": round(calls / n, 2),
                "tokens_in": sum(int(r["tokens_in"] or 0) for r in runs),
                "tokens_out": sum(int(r["tokens_out"] or 0) for r in runs),
                "cost_usd_est": round(cost, 4),
                "cost_per_turn_usd_est": round(cost / n, 5),
                "cost_per_answer_usd_est": round(cost / answered, 5) if answered else None,
            },
            "routing": {
                "backends": dict(Counter(f"{d['decision']}:{d['backend']}" for d in decisions)),
                "escalated": sum(int(d["escalated"] or 0) for d in decisions),
                "fallback": sum(int(d["fallback"] or 0) for d in decisions),
            },
        }
    )
    attention = []
    if failure_rate > FAILURE_RATE_LIMIT:
        attention.append(f"failure rate {failure_rate:.1%} above {FAILURE_RATE_LIMIT:.0%}")
    if turn["p95"] is not None and turn["p95"] > TURN_P95_LIMIT_S:
        attention.append(f"turn p95 {turn['p95']} s above {TURN_P95_LIMIT_S:g} s")
    if first["p95"] is not None and first["p95"] > FIRST_EVENT_P95_LIMIT_S:
        attention.append(f"first event p95 {first['p95']} s above {FIRST_EVENT_P95_LIMIT_S:g} s")
    report["attention"] = attention
    return report


def main() -> int:
    """Print the metrics of a run log (for a cron job or a shell on the VM)."""
    import argparse

    parser = argparse.ArgumentParser(description="Operational metrics from the run log")
    parser.add_argument("--db", default=DEFAULT_PATH)
    parser.add_argument("--hours", type=float, default=24.0)
    parser.add_argument("--include-evaluation", action="store_true")
    args = parser.parse_args()
    print(json.dumps(operational_metrics(args.db, args.hours, args.include_evaluation), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
