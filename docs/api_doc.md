# API reference

The agent is served by one FastAPI application (`app/api/main.py`). It takes one question per
request and returns the answer with its evidence. Limits are applied by `app/api/limits.py`.

## Base URL

| Deployment | Base URL |
| --- | --- |
| Public demonstration (Compute Engine VM, behind Caddy) | `https://<external-ip>.sslip.io/api` *(address to be filled in at deployment)* |
| Local Docker Compose stack | `https://localhost/api` (Caddy's internal certificate: use `curl -k`) |
| Local development server (`uvicorn app.api.main:app --port 8000`) | `http://localhost:8000` or `http://localhost:8000/api` |

Every route is served both at `/<route>` and at `/api/<route>`. Behind Caddy, `/api/*` reaches the
API with the prefix removed, so the public paths are `/api/ask`, `/api/stream`, and so on.

## Routes

| Method and path | Purpose |
| --- | --- |
| `POST /ask` | Run one turn and return the reply as JSON |
| `POST /stream` | Run the same turn and return server-sent events: one per graph stage, then the reply |
| `GET /status` | Deployed versions, configured backends, uptime and the question count against the daily cap |
| `GET /healthz` | Liveness probe |
| `GET /conversations/{conversation_id}` | The turns kept for a conversation (at most five, oldest first) |

## Request body (`POST /ask` and `POST /stream`)

```json
{"question": "Unemployment rate in Kerala in 2022-23", "conversation_id": null}
```

| Key | Type | Meaning |
| --- | --- | --- |
| `question` | string, 1 to 2,000 characters | The question, or the reply to a clarification |
| `conversation_id` | string up to 64 characters, or `null` | Omit or set to `null` to start a new conversation; send the value from the previous reply to ask a follow-up in the same conversation |

Optional header: `X-Access-Code: <code>`, required only when the server sets `ACCESS_CODE`.

## Reply (`POST /ask`, and the `answer` event of `POST /stream`)

| Key | Meaning |
| --- | --- |
| `run_id` | Identifier of this turn in the run log |
| `conversation_id` | Identifier of the conversation; send it back for follow-ups |
| `question` | The question as received |
| `interpreted_as` | The stand-alone question the agent answered (follow-ups resolved against the history); `null` when no intent was extracted |
| `follow_up` | Whether the question was read as a follow-up to the previous turn |
| `outcome` | `answered`, `charted`, `clarifying`, `declined`, `described`, `searched`, `explained`, `abstained`, `out_of_scope` or `failed` |
| `cause` | Reason code for an abstention or a failure (for example `no_rows`, `unverified`, `deadline_exceeded`, `budget_exhausted`); `null` otherwise |
| `text` | The reply shown to the user |
| `options` | For a clarification, the options the user can choose from (send the chosen text as the next question in the same conversation) |
| `badge` | Internal badge code (`verified`, `caveats`, `not_verified`); kept for the run log, not for display |
| `badge_label` | The label shown to users: `Checks passed`, `Checks passed: read the notes` or `Not verified`; `null` when no badge applies (agent versions before v5, or no answer) |
| `badge_reasons` | Plain reasons behind the label (flagged data, assumptions, unsupported claims, and so on) |
| `domain`, `tool` | The routing decision: subject domain and the action taken (`run_sql`, `describe`, `search`, `clarify`, `decline`, ...) |
| `chart` | `type` (for example `line`, `bar`, `single_value`), `reason` (why that type), `vega_lite` (a Vega-Lite specification, or `null` when no chart is drawn) |
| `evidence` | On answered turns: `dataset_id`, `sources` (title, publisher, source table, licence, retrieval date, dataset version, raw SHA-256), `sql`, `columns`, `rows` (first 50), `row_count`, `assumptions`, `caveats`, `checks` (`name`, `passed`), `evidence_id`; `null` otherwise |
| `provenance` | The Evidence and Data Provenance Report (present on answered turns), described below |
| `llm_calls` | Number of hosted-model calls made for this turn |
| `cost_usd_est` | Estimated hosted-model cost of the turn in US dollars (an upper bound: cached input tokens are not reported by the endpoint) |
| `trace` | The graph stages the turn passed through, in order |
| `history` | The turns kept for the conversation, including this one |

The badge never carries a probability. Team decision, 8 December 2026: the badge's probability
was not calibrated on held-out runs, so only the label and its reasons are returned for display.

### Evidence and Data Provenance Report (`provenance`)

Built from the execution record and the data only; no part of it is written by a language model.

| Key | Content |
| --- | --- |
| `sources` | Source title, publisher, dataset id, `obs_<dataset>` table, version, retrieval date, raw SHA-256 |
| `indicator`, `areas`, `periods` | Indicator (id, label, unit), places and periods from the resolved plan |
| `filters`, `aggregation`, `derived` | Filters applied, the aggregation, and derived values with formula and input cells |
| `sql`, `columns`, `rows`, `row_count` | Executed SQL and its result (first 50 rows and the total count) |
| `comparison` | For rankings and superlatives, the full comparison set (title, SQL, columns, rows) |
| `quality` | Counts of quality flags in the rows used, missing places, periods or months, caveats |
| `number_trace` | Each number in the answer with its source: a result cell, a derived value or a recomputed difference, and whether it matched |

## `POST /stream`: server-sent events

| Event | Data |
| --- | --- |
| `stage` | `{"node": "<graph node>", "detail": {...}}`, one per graph node as it finishes |
| `answer` | The reply, as for `POST /ask` |
| `error` | `{"error": "<exception type>", "detail": "<message, at most 300 characters>"}` when the run fails unexpectedly |
| `done` | `{}`; always the last event |

Example start of a stream (stub mode):

```text
event: stage
data: {"node": "receive_request", "detail": {}}

event: stage
data: {"node": "screen_request", "detail": {"passes": true}}

event: stage
data: {"node": "retrieve_catalogue_candidates", "detail": {"count": 4, "method": "hybrid"}}
```

## `GET /status`

```json
{
  "status": "ok",
  "app_version": "0.0.0",
  "git_commit": "ddb3bc171145",
  "agent_mode": "stub",
  "agent_version": "v5",
  "agent_variant": "",
  "data_version": {"contract_version": "1.1", "tables": 14, "digest": "8227dc8f83d5"},
  "llm_configured": false,
  "jev_configured": false,
  "uptime_s": 9,
  "requests_today": 1,
  "daily_cap": 300,
  "rate_limit_per_min": 10,
  "access_code_required": false
}
```

| Key | Meaning |
| --- | --- |
| `app_version` | Package version |
| `git_commit` | Deployed commit (`GIT_COMMIT`, set when the image is built; otherwise `git rev-parse`) |
| `agent_mode` | `stub` (no model call) or `live` (Vertex AI) |
| `agent_version`, `agent_variant` | Agent version (for example `v5`) and variant |
| `data_version` | Catalogue contract version, number of tables, and a 12-character digest of all table versions |
| `llm_configured` | Live mode with `GOOGLE_CLOUD_PROJECT` set |
| `jev_configured` | `TYPESAFE_API_KEY` set |
| `uptime_s` | Seconds since the API process started |
| `requests_today`, `daily_cap` | Questions accepted since midnight IST, and the daily cap (0 means no cap) |
| `rate_limit_per_min` | Questions allowed per client address per 60 seconds (0 means no limit) |
| `access_code_required` | Whether `X-Access-Code` is needed |

`GET /healthz` returns `{"status": "ok", "version": ..., "llm": ..., "agent": ..., "variant": ...}`.

## Errors and limits

| Status | When | Body |
| --- | --- | --- |
| 401 | `ACCESS_CODE` is set and the `X-Access-Code` header is missing or wrong | `{"detail": "This demo needs an access code. ..."}` |
| 422 | The body is not valid: empty question, more than 2,000 characters, or `conversation_id` longer than 64 | FastAPI validation detail |
| 429 | More than `RATE_LIMIT_PER_MIN` (default 10) questions from one client address in 60 seconds; a `Retry-After` header gives the wait in seconds | `{"detail": "Too many questions: at most 10 a minute. ..."}` |
| 429 | The service has accepted `DAILY_QUESTION_CAP` (default 300) questions today; the count resets at midnight IST | `{"detail": "The daily limit of 300 questions has been reached. ..."}` |

Requests that pass these checks but are screened out by the guardrails return status 200 with
`"outcome": "out_of_scope"` and a fixed `text` (prompt injection, requests to change data,
requests for personal data, abusive or off-topic input).

## Examples

```bash
BASE=https://<external-ip>.sslip.io/api

# One turn, JSON reply
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"question":"Unemployment rate in Kerala in 2022-23"}' "$BASE/ask"

# A follow-up in the same conversation
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"question":"And in Bihar?","conversation_id":"<conversation_id from the first reply>"}' \
  "$BASE/ask"

# Streamed stages (-N turns off buffering)
curl -N -X POST -H "Content-Type: application/json" -H "Accept: text/event-stream" \
  -d '{"question":"Which State had the highest unemployment rate in 2021-22?"}' "$BASE/stream"

# With an access code
curl -s -X POST -H "Content-Type: application/json" -H "X-Access-Code: <code>" \
  -d '{"question":"MSP for black soyabean in 2021-22"}' "$BASE/ask"

# Status and health
curl -s "$BASE/status"
curl -s "$BASE/healthz"
```

### Full example reply (stub mode)

Stub mode (`AGENT_LLM=stub`) runs the whole graph without any model call; the query and the
narration are placeholders, so the value below is not a real figure. Live replies have the same
keys.

```json
{
  "run_id": "d5466c0b-9ac3-4728-afe8-98b739e1d852",
  "conversation_id": "fa93aa14-4c81-4ff8-9519-7b0129048d2b",
  "question": "Unemployment rate in Kerala in 2022-23",
  "interpreted_as": null,
  "follow_up": null,
  "outcome": "answered",
  "cause": null,
  "text": "The value is 1.",
  "options": [],
  "badge": "not_verified",
  "badge_label": "Not verified",
  "badge_reasons": [],
  "domain": "other",
  "tool": "run_sql",
  "chart": {"type": "single_value", "reason": "one value", "vega_lite": null},
  "evidence": {
    "dataset_id": "plfs_state_ur_usual_status",
    "sources": [
      {
        "dataset_id": "plfs_state_ur_usual_status",
        "title": "PLFS unemployment rate (%), usual status (ps+ss), persons aged 15+, by State/UT",
        "publisher": "Ministry of Statistics and Programme Implementation (via Rajya Sabha answer on data.gov.in)",
        "source_table": "State-wise unemployment rate (usual status), 2017-18 to 2021-22",
        "licence": "Government Open Data License - India",
        "retrieved": "2026-10-23",
        "dataset_version": "1.0.0+1c1b78de",
        "raw_sha256": "1c1b78de7d20ff7d75e40701fc3b940f0804c80032ba25bf79a78d1fb030b1a6"
      }
    ],
    "sql": "SELECT 1.0 AS value",
    "columns": ["value"],
    "rows": [[1.0]],
    "row_count": 1,
    "assumptions": [],
    "caveats": [],
    "checks": [{"name": "shape", "passed": true}],
    "evidence_id": "ev_d5466c0b-9ac3-4728-afe8-98b739e1d852"
  },
  "llm_calls": 0,
  "cost_usd_est": 0,
  "trace": [
    "receive_request", "screen_request", "retrieve_catalogue_candidates",
    "route_tool_and_domain", "escalate_to_jev", "resolve_routing_decision",
    "retrieve_context_and_examples", "extract_query_intent", "resolve_places_periods_units",
    "check_coverage", "generate_sql_with_hosted_llm", "validate_sql_with_sqlglot",
    "execute_read_only_duckdb", "compute_derivations", "deterministic_result_checks",
    "build_evidence_bundle", "narrate_from_result_only", "verify_numbers_deterministically",
    "verify_claim_support_and_intent", "calibrate_end_to_end_confidence",
    "decide_answer_or_abstain", "assemble_answer_and_evidence_panel", "select_chart_type",
    "render_chart", "finalize_response"
  ],
  "history": [
    {
      "question": "Unemployment rate in Kerala in 2022-23",
      "standalone_question": null,
      "outcome": "answered",
      "dataset_id": "plfs_state_ur_usual_status",
      "indicators": ["Stub"],
      "places": [],
      "all_places_level": null,
      "periods": ["2010"],
      "categories": {},
      "answer": "The value is 1."
    }
  ]
}
```

Generated with:

```bash
AGENT_LLM=stub AGENT_VERSION=v5 python -c "
from fastapi.testclient import TestClient; import app.api.main as api, json
print(json.dumps(TestClient(api.app).post('/api/ask',
      json={'question': 'Unemployment rate in Kerala in 2022-23'}).json(), indent=2))"
```
