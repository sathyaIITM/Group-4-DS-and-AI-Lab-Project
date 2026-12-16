#!/usr/bin/env bash
# Health and metrics check for the deployed agent (final review, 15 Dec 2026: monitoring).
#
#   deployment/check_health.sh [base-url] [hours]
#
# Calls /api/healthz and /api/metrics?hours=<hours> (default: the local API through Caddy, one
# hour) and prints one line: OK, or ALERT with the reason (service down, or the thresholds the
# window breaks: failure rate above 5 per cent, turn p95 above 20 s, first event p95 above 1.5 s).
# Exit status 0 for OK, 1 for ALERT. On the VM, run it from cron every 5 minutes and keep the
# lines in the system log, for example:
#   */5 * * * * cd ~/analyst && deployment/check_health.sh 2>&1 | logger -t analyst-health
set -euo pipefail
BASE="${1:-https://localhost}"
HOURS="${2:-1}"
CURL=(curl -fsS --max-time 15 -k)
if ! "${CURL[@]}" "$BASE/api/healthz" > /dev/null; then
  echo "ALERT $(date -u +%FT%TZ) $BASE/api/healthz did not answer"
  exit 1
fi
METRICS="$("${CURL[@]}" "$BASE/api/metrics?hours=$HOURS")"
python3 - "$METRICS" <<'PY'
import json, sys
from datetime import datetime, timezone
m = json.loads(sys.argv[1])
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
usage = m.get("model_usage", {})
line = (f"turns={m.get('turns', 0)} failure_rate={m.get('failure_rate')} "
        f"turn_p95_s={m.get('turn_latency_s', {}).get('p95')} "
        f"cost_usd={usage.get('cost_usd_est')}")
if m.get("attention"):
    print(f"ALERT {now} {line} :: {'; '.join(m['attention'])}")
    sys.exit(1)
print(f"OK {now} {line}")
PY
