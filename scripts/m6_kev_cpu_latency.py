"""Latency of one Kev domain decision on a given Kev server (CPU feasibility check, Milestone 6).

Builds the router states of the first 63 development questions (``e2e_dev_m5`` and
``e2e_dev_m6``; no test items) with the agent's own retrieval, sends each to the Kev server as a
domain decision, discards three warm-up calls and records p50, p95, maximum and the labels.

    DEVICE=cpu PORT=8019 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 \\
        scripts/serve_kev.sh models/checkpoints/ep3_s2
    PYTHONPATH=src:. python scripts/m6_kev_cpu_latency.py http://127.0.0.1:8019 \\
        outputs/reports/m6_kev_cpu/kev_cpu_2threads.json

Results and verdict: ``outputs/reports/m6_kev_cpu/README.md``.
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

import yaml

from analyst.agents.control_nodes import retrieve_catalogue_candidates
from analyst.agents.model_nodes import _lines
from analyst.agents.state import AnalystState
from analyst.decisions.router import RouterContext, _question, build_state
from analyst.decisions.system_one import SystemOneClient

DEV_SETS = ("data/eval/e2e_dev_m5.v1.jsonl", "data/eval/e2e_dev_m6.v1.jsonl")
QUESTIONS = 63
WARM_UP = 3


def main() -> None:
    """Measure and write the latency record."""
    base, out = sys.argv[1], Path(sys.argv[2])
    config = yaml.safe_load(Path("configs/model.yaml").read_text(encoding="utf-8"))
    model = config["kev"]["serve"].get("model", "kev-latest")
    questions = [
        json.loads(line)["question"]
        for name in DEV_SETS
        for line in Path(name).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ][:QUESTIONS]
    states, method = [], None
    for question in questions:
        state = AnalystState(question=question)
        update = retrieve_catalogue_candidates(state)
        state = state.model_copy(update={k: v for k, v in update.items() if k != "events"})
        method = method or (update.get("events") or [None])[-1]
        states.append(build_state(question, RouterContext(has_result=False), _lines(state)))
    client = SystemOneClient(base, model, timeout_s=60)
    latencies, labels = [], []
    for i, router_state in enumerate(states):
        start = time.perf_counter()
        answer = client.ask_choice(router_state.model_dump(), {"domain": _question("domain")})
        elapsed = time.perf_counter() - start
        probabilities = answer.answers["domain"].probabilities
        labels.append(max(probabilities, key=probabilities.get))
        if i >= WARM_UP:
            latencies.append(elapsed)
    ordered = sorted(latencies)
    p95 = ordered[max(0, round(0.95 * len(ordered)) - 1)]
    record = {
        "n": len(latencies),
        "p50": round(statistics.median(latencies), 3),
        "p95": round(p95, 3),
        "max": round(max(latencies), 3),
        "mean": round(statistics.mean(latencies), 3),
        "labels": labels,
        "retrieval": str(getattr(method, "payload", method))[:120],
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1), encoding="utf-8")
    print({k: v for k, v in record.items() if k != "labels"})


if __name__ == "__main__":
    main()
