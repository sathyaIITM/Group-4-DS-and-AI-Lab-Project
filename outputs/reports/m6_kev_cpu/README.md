# Kev (ep3_s2, domain decision) on CPU: feasibility for a GPU-less VM

Hardware: Mac17,3, Apple M5, 10 cores, 16 GB. Server: `DEVICE=cpu PORT=8019 scripts/serve_kev.sh models/checkpoints/ep3_s2`
(kev.serve, torch, float32). Threads limited via OMP_NUM_THREADS / MKL_NUM_THREADS / VECLIB_MAXIMUM_THREADS.
Requests: 63 real router states (build_state) from dev items e2e_dev_m5 + e2e_dev_m6 (no test items), candidates from
retrieve_catalogue_candidates (hybrid retrieval); 3 warm-up calls, then 60 timed SystemOneClient.ask_choice calls (domain).

| Setting | Server up after | RSS | p50 | p95 | max |
| --- | --- | --- | --- | --- | --- |
| CPU, 2 threads | 12 s | 2.80 GB | 3.43 s | 3.96 s | 5.32 s |
| CPU, 4 threads | 10 s | 3.46 GB | 5.36 s | 5.49 s | 5.54 s |
| Reference: existing MPS server on :8009 (not started by this check) | — | — | 0.83 s | 1.25 s | 2.02 s |

Labels: CPU 2-thread vs 4-thread 63/63 identical; CPU vs the :8009 server 63/63 identical (the :8009 server was
already running; its checkpoint was not verified, but the labels agree on every state).
4 threads was slower than 2 threads, most likely because of other load on the Mac during the run; treat both as
"about 3.5-5.5 s per decision on an M5 CPU".

Verdict: not viable for the deployed agent. A cloud vCPU (e2-standard-4, shared-core x86) is roughly 2-3x slower per
thread than an Apple M5 performance core, so one Kev domain decision would take about 7-15 s on the VM. Each answered
question makes one domain decision (plus escalation to Jev inside the band), so the turn p95 would rise from 10.7 s
to roughly 18-26 s: at or above the O5 target (p95 <= 20 s) and leaving little margin under the 45 s run deadline
with model-call retries. Memory (about 3-3.5 GB) would fit e2-standard-4 (16 GB) but not the current e2-medium (4 GB)
alongside the API. Hosting Kev needs a GPU (T4/L4) or keeping the deployed VM on the `jev_routing` variant.

Measured 9 December 2026 (IST). Command: `scripts/m6_kev_cpu_latency.py` (docstring). Files: `kev_cpu_2threads.json`,
`kev_cpu_4threads.json`, `kev_mps_reference.json` (latency summary and the 63 labels of each setting).
