# API reference

The agent is served by one FastAPI application (`app/api/main.py`). It takes one question per
request and returns the answer with its evidence. Limits are applied by `app/api/limits.py`.

## Base URL

| Deployment | Base URL |
| --- | --- |
| Public demonstration (Compute Engine VM, behind Caddy) | `https://35.200.220.121.sslip.io/api` |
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
| `GET /conversations/{conversation_id}` | The turns kept for a conversation (at most five, oldest first; `limits.history_turns` in `configs/agent.yaml`) |
| `GET /domains` | The data domains shown as tags on the page, with the tables, measures and units, attributes, periods and places of each (no model call, no rate limit) |
| `GET /metrics?hours=24` | Operational metrics of the served turns in the last `hours` hours (at most 744), from the run log; counts and timings only |

## Request body (`POST /ask` and `POST /stream`)

```json
{"question": "Unemployment rate in Kerala in 2021-22", "conversation_id": null}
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
| `options` | For a clarification, the options the user can choose from (send the chosen text, its number or "yes" for a single option, as the next question in the same conversation). After a decline that offers the closest table, the single offered option is held for the next turn as well |
| `badge` | Internal badge code (`verified`, `caveats`, `not_verified`); kept for the run log, not for display |
| `badge_label` | The label shown to users: `Checks passed`, `Checks passed: read the notes` or `Not verified`; `null` when no badge applies (agent versions before v5, or no answer) |
| `badge_reasons` | Plain reasons behind the label (flagged data, assumptions, unsupported claims, and so on) |
| `domain`, `tool` | The routing decision: subject domain and the tool chosen (`run_sql`, `make_chart`, `describe_table`, `search_catalog`, `ask_clarification`, `decline_not_covered` or `explain_result`) |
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
  "access_code_required": false,
  "retrieval": "hybrid"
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
| `retrieval` | Catalogue retrieval after start-up: `hybrid` (embedding model and index loaded), `lexical (<error>)` (fallback to word overlap) or `not warmed up` |

`GET /healthz` returns `{"status": "ok", "version": ..., "llm": ..., "agent": ..., "variant": ...}`.

## `GET /domains`

`{"domains": [...]}`, one entry per tag, in the order of `configs/domains.yaml`:

| Key | Meaning |
| --- | --- |
| `key`, `label`, `summary` | Tag identifier (`labour`, `agriculture`, `rainfall`, `prices_economy`, `health`, `crime`), its label and a one-line summary |
| `examples` | Example questions for the domain |
| `tables[]` | For each catalogue table of the domain: `dataset_id`, `title`, `publisher`, `caveats` (first two); `indicators` (`id`, `label`, `unit` in words); `attributes` (`name`, example `values`, `count` of distinct values); `periods` (`first`, `last`, `count`, `kind`); `geography` (`level`, `label`, `places`) |

## `GET /metrics`

| Key | Meaning |
| --- | --- |
| `window_hours`, `since`, `turns`, `last_turn_at` | The window and the number of turns served by the API in it (evaluation runs are not counted) |
| `outcomes`, `failure_rate`, `causes`, `deadline_hits` | Outcome counts, the share of `failed` turns, failure and abstention causes, turns stopped by the run deadline |
| `turn_latency_s`, `first_event_s` | p50, p95 and maximum, in seconds |
| `model_usage` | Hosted-model calls (total and per turn), tokens in and out, estimated cost (total, per turn, per answered turn) |
| `routing` | Routing decisions by decision and backend (for example `domain:jev`), escalations and fallbacks |
| `attention` | The thresholds the window breaks: failure rate above 5 per cent, turn p95 above 20 s, first event p95 above 1.5 s (objective O5) |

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
BASE=https://35.200.220.121.sslip.io/api

# One turn, JSON reply
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"question":"Unemployment rate in Kerala in 2021-22"}' "$BASE/ask"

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
curl -s "$BASE/domains"
curl -s "$BASE/metrics?hours=24"
```

### Full example reply (live)

A reply from the deployed agent (`m6-freeze`, commit `7d48bad168c0`, agent v5, live mode) on
9 December 2026. Only `provenance_markdown` is shortened here; every other key is as returned. The
reply keys are the same at `m6-freeze-4`, the evaluated and deployed version.

```json
{
  "run_id": "1c926727-e210-4c68-8dbb-13c0f69f532b",
  "conversation_id": "8fb14fea-db25-4a4b-ba51-c459f5643dbb",
  "question": "Unemployment rate in Kerala in 2021-22",
  "interpreted_as": "Unemployment rate in Kerala in 2021-22",
  "follow_up": false,
  "outcome": "answered",
  "cause": null,
  "text": "The unemployment rate, usual status (ps+ss), for persons aged 15+ in Kerala in July-June survey year 2021-22 was 9.6 percent according to the Ministry of Statistics and Programme Implementation (via Rajya Sabha answer on data.gov.in).",
  "options": [],
  "badge": "verified",
  "badge_label": "Checks passed",
  "badge_reasons": [
    "every check passed; no flagged data, assumption or uncertain decision"
  ],
  "domain": "labour",
  "tool": "run_sql",
  "chart": {
    "type": "single_value",
    "reason": "one value",
    "vega_lite": null
  },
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
    "sql": "SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_plfs_state_ur_usual_status WHERE geo_code = 'state:kerala' AND period_type = 'survey_year' AND period_start >= '2021-07-01' AND period_end <= '2022-06-30' AND indicator_id = 'ur_usual_ps_ss' AND quality_flag != 'implausible' AND is_total_row = false",
    "columns": [
      "geo_name",
      "period_label",
      "indicator_id",
      "value",
      "unit",
      "quality_flag"
    ],
    "rows": [
      [
        "Kerala",
        "2021-22",
        "ur_usual_ps_ss",
        9.6,
        "percent",
        "reported"
      ]
    ],
    "row_count": 1,
    "assumptions": [],
    "caveats": [],
    "checks": [
      {
        "name": "non_empty",
        "passed": true
      },
      {
        "name": "requested_indicators",
        "passed": true
      },
      {
        "name": "requested_places",
        "passed": true
      },
      {
        "name": "requested_periods",
        "passed": true
      },
      {
        "name": "value_quality",
        "passed": true
      },
      {
        "name": "derived_values",
        "passed": true
      }
    ],
    "evidence_id": "ev_1c926727-e210-4c68-8dbb-13c0f69f532b"
  },
  "provenance": {
    "report_id": "prov_1c926727-e210-4c68-8dbb-13c0f69f532b",
    "run_id": "1c926727-e210-4c68-8dbb-13c0f69f532b",
    "question": "Unemployment rate in Kerala in 2021-22",
    "built_at": "2026-12-09T04:49:09.409107Z",
    "method": "Built by code from the catalogue, the resolved plan, the executed query, its result rows, the derivations, the number check and the data; no language model writes any part of it.",
    "source": {
      "dataset_id": "plfs_state_ur_usual_status",
      "title": "PLFS unemployment rate (%), usual status (ps+ss), persons aged 15+, by State/UT",
      "publisher": "Ministry of Statistics and Programme Implementation (via Rajya Sabha answer on data.gov.in)",
      "source_table": "State-wise unemployment rate (usual status), 2017-18 to 2021-22",
      "obs_table": "obs_plfs_state_ur_usual_status",
      "dataset_version": "1.0.0+1c1b78de",
      "retrieved": "2026-10-23",
      "raw_sha256": "1c1b78de7d20ff7d75e40701fc3b940f0804c80032ba25bf79a78d1fb030b1a6",
      "licence": "Government Open Data License - India"
    },
    "scope": {
      "indicators": [
        {
          "indicator_id": "ur_usual_ps_ss",
          "label": "Unemployment rate, usual status (ps+ss), persons aged 15+",
          "unit": "percent"
        }
      ],
      "places": [
        {
          "requested": "Kerala",
          "name": "Kerala",
          "level": "state",
          "code": "state:kerala"
        }
      ],
      "all_places_level": null,
      "periods": [
        {
          "requested": "2021-22",
          "label": "2021-22",
          "type": "survey_year",
          "start": "2021-07-01",
          "end": "2022-06-30",
          "default_applied": null
        }
      ],
      "categories": {},
      "operation": "lookup"
    },
    "filters": [
      {
        "column": "geo_code",
        "operator": "=",
        "values": [
          "state:kerala"
        ],
        "text": "geo_code = 'state:kerala'"
      },
      {
        "column": "period_type",
        "operator": "=",
        "values": [
          "survey_year"
        ],
        "text": "period_type = 'survey_year'"
      },
      {
        "column": "period_start",
        "operator": ">=",
        "values": [
          "2021-07-01"
        ],
        "text": "period_start >= '2021-07-01'"
      },
      {
        "column": "period_end",
        "operator": "<=",
        "values": [
          "2022-06-30"
        ],
        "text": "period_end <= '2022-06-30'"
      },
      {
        "column": "indicator_id",
        "operator": "=",
        "values": [
          "ur_usual_ps_ss"
        ],
        "text": "indicator_id = 'ur_usual_ps_ss'"
      },
      {
        "column": "quality_flag",
        "operator": "!=",
        "values": [
          "implausible"
        ],
        "text": "quality_flag <> 'implausible'"
      },
      {
        "column": "is_total_row",
        "operator": "=",
        "values": [
          "FALSE"
        ],
        "text": "is_total_row = FALSE"
      }
    ],
    "calculation": {
      "aggregations": [],
      "group_by": [],
      "order_by": [],
      "limit": null,
      "excludes_total_rows": true,
      "derived": []
    },
    "result": {
      "sql": "SELECT geo_name, period_label, indicator_id, value, unit, quality_flag FROM obs_plfs_state_ur_usual_status WHERE geo_code = 'state:kerala' AND period_type = 'survey_year' AND period_start >= '2021-07-01' AND period_end <= '2022-06-30' AND indicator_id = 'ur_usual_ps_ss' AND quality_flag != 'implausible' AND is_total_row = false",
      "statement": "Unemployment rate, usual status (ps+ss), persons aged 15+, for Kerala in 2021-22.",
      "columns": [
        "geo_name",
        "period_label",
        "indicator_id",
        "value",
        "unit",
        "quality_flag"
      ],
      "rows": [
        [
          "Kerala",
          "2021-22",
          "ur_usual_ps_ss",
          9.6,
          "percent",
          "reported"
        ]
      ],
      "row_count": 1,
      "rows_shown": 1,
      "exec_ms": 50
    },
    "quality": {
      "summary": {
        "dataset_id": "plfs_state_ur_usual_status",
        "rows_used": 1,
        "flag_counts": {
          "reported": 1
        },
        "non_reported": 0,
        "flagged_rows": [],
        "flagged_rows_truncated": false,
        "missing_places": [],
        "missing_periods": [],
        "missing_months": [],
        "flag_explanations": {},
        "table_caveats": [
          "Survey years run July-June; a January-December figure cannot be derived from them.",
          "The All India row is a published figure, not the sum or average of the States."
        ]
      },
      "caveats": [],
      "assumptions": []
    },
    "comparison": null,
    "numbers": {
      "traced": 1,
      "untraced": 0,
      "all_traced": true,
      "items": [
        {
          "text": "9.6 percent",
          "value": "9.6",
          "matched": true,
          "source": "cell",
          "cell": {
            "row": 0,
            "column": "value"
          },
          "derived_id": null,
          "formula": null,
          "inputs": [],
          "conversion": null,
          "evidence_value": "9.6",
          "tolerance": "0.05"
        }
      ]
    },
    "gaps": []
  },
  "provenance_markdown": "# Evidence and data provenance: Unemployment rate in Kerala in 2021-22\n\n_Built by code from the catalogue, the resolved plan, the executed query, its result row ... (2309 characters in all)",
  "llm_calls": 3,
  "cost_usd_est": 0.01316,
  "trace": [
    "receive_request",
    "screen_request",
    "retrieve_catalogue_candidates",
    "route_tool_and_domain",
    "escalate_to_jev",
    "resolve_routing_decision",
    "retrieve_context_and_examples",
    "extract_query_intent",
    "resolve_places_periods_units",
    "check_coverage",
    "generate_sql_with_hosted_llm",
    "validate_sql_with_sqlglot",
    "execute_read_only_duckdb",
    "compute_derivations",
    "deterministic_result_checks",
    "build_evidence_bundle",
    "narrate_from_result_only",
    "verify_numbers_deterministically",
    "verify_claim_support_and_intent",
    "calibrate_end_to_end_confidence",
    "decide_answer_or_abstain",
    "assemble_answer_and_evidence_panel",
    "select_chart_type",
    "render_chart",
    "finalize_response"
  ],
  "history": [
    {
      "question": "Unemployment rate in Kerala in 2021-22",
      "standalone_question": "Unemployment rate in Kerala in 2021-22",
      "outcome": "answered",
      "dataset_id": "plfs_state_ur_usual_status",
      "indicators": [
        "Unemployment rate, usual status (ps+ss), persons aged 15+"
      ],
      "places": [
        "Kerala"
      ],
      "all_places_level": null,
      "periods": [
        "2021-22"
      ],
      "categories": {},
      "answer": "The unemployment rate, usual status (ps+ss), for persons aged 15+ in Kerala in July-June survey year 2021-22 was 9.6 percent according to the Ministry of Statistics and Programme Implementation (via Rajya Sabha answer on data.gov.in)."
    }
  ]
}
```

Produced with:

```bash
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"question":"Unemployment rate in Kerala in 2021-22"}' https://35.200.220.121.sslip.io/api/ask
```

In stub mode (`AGENT_LLM=stub`) the reply has the same keys, but the query and the narration are
placeholders and no model is called.
