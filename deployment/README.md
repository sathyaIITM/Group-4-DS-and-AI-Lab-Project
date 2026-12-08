# Deployment

The analyst agent is deployed as a Docker Compose stack on one Google Compute Engine VM, with the
hosted language model on Vertex AI. This guide covers running it locally (without and with the
hosted model), the one-time cloud set-up, the CI/CD pipeline, and day-to-day operation.

| Item | Value |
| --- | --- |
| Live URL | `https://<external-ip>.sslip.io` (filled in after step 5) |
| API base | `https://<external-ip>.sslip.io/api` (reference: [`docs/api_doc.md`](../docs/api_doc.md)) |
| Deployed version | `AGENT_VERSION=v5`, Jev on the routing decisions; commit shown at `/api/status` |
| Platform | Compute Engine `e2-medium` (2 vCPU, 4 GB), `asia-south1` (Mumbai), Debian 12, 30 GB disk |
| Hosted model | Gemini on Vertex AI (`configs/model.yaml`), called with the VM's service account |
| Not on the VM | Kev (needs a GPU or an Apple-silicon Mac); training (Kaggle and Colab GPUs) |

```
browser ──HTTPS──> caddy :443 ──/──────> ui    (static page, app/ui/static/index.html)
                              ├─/api/*──> api   (FastAPI + LangGraph agent, :8000) ──> Vertex AI
                              │                  │  DuckDB over data/processed (read-only)  └──> Jev
                              └─/admin/*> admin (health check only)
                                          db    (Postgres + pgvector)
```

---

## 1. Run locally

Python 3.12 or 3.13. From the repository root:

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -e ".[dev,retrieval,eval]"
# data/processed/: unzip the frozen data release from the team Drive, or rebuild it:
python scripts/run_pipeline.py
python -m pytest -q
```

**Stub mode** (no model call, no cost; the graph runs with deterministic stand-ins):

```bash
AGENT_LLM=stub AGENT_VERSION=v5 uvicorn app.api.main:app --port 8000
# open http://localhost:8000/
```

**Live mode** (Vertex AI; spends cloud credit, about USD 0.01 a question):

```bash
gcloud auth application-default login          # once; the token is read through gcloud
export GOOGLE_CLOUD_PROJECT=<project-id> TYPESAFE_API_KEY=<jev key>
AGENT_LLM=live AGENT_VERSION=v5 uvicorn app.api.main:app --port 8000
```

**Full stack with Docker Compose** (Caddy, UI, API, admin, database), stub mode:

```bash
cp .env.example .env            # set POSTGRES_PASSWORD; keep AGENT_LLM=stub
docker compose up --build
# open https://localhost  (Caddy's local certificate: accept the browser warning; curl -k)
```

Live mode inside Docker needs the VM's metadata server for the token, so on a laptop use
uvicorn for live runs.

## 2. Environment variables

Set in `.env` (never committed; `.env.example` lists every variable).

| Variable | Default | Meaning |
| --- | --- | --- |
| `SITE_ADDRESS` | `localhost` | Host name Caddy serves; on the VM `<external-ip>.sslip.io` (automatic certificate) |
| `POSTGRES_PASSWORD` | none (required) | Password of the Compose database |
| `AGENT_LLM` | `stub` | `stub` (free) or `live` (Vertex AI) |
| `AGENT_VERSION` | `v5` | Agent version from `configs/inference.yaml` |
| `AGENT_VARIANT` | empty | Optional variant of the version |
| `GOOGLE_CLOUD_PROJECT` | empty | Vertex AI project for live mode |
| `VERTEX_TOKEN_SOURCE` | `gcloud` locally, `metadata` in Compose | Where the access token comes from |
| `TYPESAFE_API_KEY` | empty | Jev (hosted decision model) |
| `RATE_LIMIT_PER_MIN` | `10` | Questions per client address per minute (0 = off) |
| `DAILY_QUESTION_CAP` | `300` | Questions per day for the whole service, reset at midnight IST (0 = off) |
| `ACCESS_CODE` | empty | When set, each question needs the header `X-Access-Code`; the page asks for it |
| `GIT_COMMIT` | set by `deploy.sh` | Commit shown at `/api/status` |

## 3. Inputs and outputs

Input: one JSON object per question.

```json
{"question": "Unemployment rate in Kerala in 2022-23", "conversation_id": null}
```

Output: the reply, with the outcome (`answered`, `charted`, `clarifying`, `declined`,
`abstained`, `out_of_scope`, `failed`), the answer text, the checks label
(`badge_label`, `badge_reasons`), the chart, the evidence and the Evidence and Data
Provenance Report. A follow-up sends the returned `conversation_id`.

```bash
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"question":"Unemployment rate in Kerala in 2022-23"}' https://<host>/api/ask
curl -N -X POST -H "Content-Type: application/json" \
  -d '{"question":"Unemployment rate in Kerala in 2022-23"}' https://<host>/api/stream
curl -s https://<host>/api/status
```

Every key, a full example reply and the error codes are in [`docs/api_doc.md`](../docs/api_doc.md).

---

## 4. One-time cloud set-up

All steps run from a laptop with the Google Cloud CLI, as a project owner. Costs are list prices
for `asia-south1` in December 2026; check them in the
[pricing calculator](https://cloud.google.com/products/calculator) before creating anything.
Every resource below can be removed with the commands in Section 7.

| Step | What | Cost |
| --- | --- | --- |
| 1 | Select the project and enable the Compute Engine API | Free |
| 2 | Service account for the VM with the Vertex AI User role | Free |
| 3 | Static external IP address | About USD 0.005 an hour while attached (USD 0.12 a day) |
| 4 | Firewall rule for HTTP and HTTPS | Free |
| 5 | The VM (`e2-medium`, 30 GB balanced disk) | About USD 0.04 an hour plus USD 0.12 a day for the disk |
| 6 | Docker and the repository on the VM | Free |
| 7 | Data and `.env` on the VM | Free (11 MB upload; ingress is free) |
| 8 | Start in stub mode, then live mode | Live: about USD 0.01 a question on Vertex AI |

Total while running: about USD 1.2 a day plus questions. A stopped VM costs only its disk and
reserved address (about USD 0.35 a day).

```bash
# Variables used below (set them in your shell)
PROJECT=<project-id>; REGION=asia-south1; ZONE=asia-south1-a; VM=analyst-vm
SA=analyst-vm-sa@${PROJECT}.iam.gserviceaccount.com
```

**Step 1. Project and API.**

```bash
gcloud config set project "$PROJECT"
gcloud services enable compute.googleapis.com
```

**Step 2. Service account for the VM.** The VM calls Vertex AI as this account; no key file is
created anywhere.

```bash
gcloud iam service-accounts create analyst-vm-sa --display-name="Analyst agent VM"
gcloud projects add-iam-policy-binding "$PROJECT" \
  --member="serviceAccount:${SA}" --role="roles/aiplatform.user"
gcloud projects add-iam-policy-binding "$PROJECT" \
  --member="serviceAccount:${SA}" --role="roles/logging.logWriter"
```

**Step 3. Static IP address** (the `sslip.io` host name, and so the certificate, stay the same
across restarts).

```bash
gcloud compute addresses create analyst-ip --region="$REGION"
IP=$(gcloud compute addresses describe analyst-ip --region="$REGION" --format='value(address)')
echo "$IP  ->  https://${IP}.sslip.io"
```

**Step 4. Firewall** (ports 80 and 443 to VMs tagged `web`; port 22 is open by the default
network's `default-allow-ssh` rule).

```bash
gcloud compute firewall-rules create analyst-allow-web \
  --network=default --allow=tcp:80,tcp:443 --target-tags=web
```

**Step 5. The VM.**

```bash
gcloud compute instances create "$VM" --zone="$ZONE" \
  --machine-type=e2-medium --image-family=debian-12 --image-project=debian-cloud \
  --boot-disk-size=30GB --boot-disk-type=pd-balanced \
  --service-account="$SA" --scopes=cloud-platform \
  --address=analyst-ip --tags=web
```

**Step 6. Docker and the repository.**

```bash
gcloud compute scp deployment/vm_setup.sh "$VM":~ --zone="$ZONE"
gcloud compute ssh "$VM" --zone="$ZONE" -- \
  bash vm_setup.sh https://github.com/sathyaIITM/Group-4-DS-and-AI-Lab-Project.git
```

If the repository is private: on the VM run `ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519`,
add `~/.ssh/id_ed25519.pub` as a read-only deploy key (GitHub > Settings > Deploy keys), and use
the SSH clone URL `git@github.com:sathyaIITM/Group-4-DS-and-AI-Lab-Project.git`.

**Step 7. Data and settings.** From the laptop's repository root:

```bash
gcloud compute scp --recurse data/processed/* "$VM":~/analyst/data/processed/ --zone="$ZONE"
gcloud compute ssh "$VM" --zone="$ZONE"
# on the VM:
cd ~/analyst && cp .env.example .env && nano .env
#   SITE_ADDRESS=<IP>.sslip.io   POSTGRES_PASSWORD=<random>   AGENT_LLM=stub
#   AGENT_VERSION=v5   GOOGLE_CLOUD_PROJECT=<project-id>   TYPESAFE_API_KEY=<jev key>
#   DAILY_QUESTION_CAP=300   RATE_LIMIT_PER_MIN=10   ACCESS_CODE=<optional>
chmod 600 .env
```

**Step 8. Start.** Stub mode first; open `https://<IP>.sslip.io` (the certificate is issued on the
first request, which takes a few seconds).

```bash
deployment/deploy.sh docs/milestone-6        # builds the images (about 10 minutes the first time)
```

Then switch to live mode on the frozen commit: set `AGENT_LLM=live` in `.env` and run
`deployment/deploy.sh m6-freeze`. Check `/api/status`: `agent_mode` is `live` and
`llm_configured` is `true`. Ask one question and confirm that `llm_calls` is above zero.

## 5. CI/CD pipeline

Two GitHub Actions workflows in `.github/workflows/`:

| Workflow | Trigger | What it does |
| --- | --- | --- |
| `ci.yml` | Every push and pull request | Installs the package (CPU-only PyTorch), runs `ruff check src app` and `pytest` (stub agent; tests that need the git-ignored Parquet tables skip themselves). On pull requests it also builds the API and UI images and smoke-tests the API image in stub mode (`/healthz`, `/status`) |
| `deploy.yml` | Manual (Actions > Deploy > Run workflow), with the ref to deploy | Runs the tests on that ref, connects to the VM over SSH, runs `deployment/deploy.sh <ref>` (fetch, check out, rebuild, restart, wait until `/api/status` reports the new commit), then checks the public URL from outside |

Deployment is manual on purpose: every deployment restarts a VM that spends cloud credit, and the
milestone deploys a frozen commit, not every push.

**One-time set-up of the deploy workflow.**

```bash
# 1. A key pair used only by the workflow (laptop):
ssh-keygen -t ed25519 -N "" -C github-deploy -f ~/.ssh/analyst_deploy
# 2. Allow it to log in to the VM as your VM user (free):
gcloud compute instances add-metadata "$VM" --zone="$ZONE" \
  --metadata=ssh-keys="<vm-user>:$(cat ~/.ssh/analyst_deploy.pub)"
#    (this replaces the instance-level ssh-keys; gcloud compute ssh keeps working through
#     project-level keys)
# 3. Pin the VM's host key:
ssh-keyscan -t ed25519 "$IP"
```

Then add five repository secrets (GitHub > Settings > Secrets and variables > Actions):
`VM_HOST` (the IP), `VM_USER` (the VM user that owns `~/analyst`), `VM_SSH_KEY` (contents of
`~/.ssh/analyst_deploy`), `VM_KNOWN_HOSTS` (the `ssh-keyscan` line), `SITE_ADDRESS`
(`<IP>.sslip.io`). Optionally add required reviewers to the `production` environment
(Settings > Environments) so that each deployment needs an approval.

## 6. Operation

| Task | Command (on the VM, in `~/analyst`) |
| --- | --- |
| Status | `curl -s https://<IP>.sslip.io/api/status` |
| Logs | `docker compose logs -f api` (Caddy: `docker compose logs caddy`) |
| Run log | `docker compose exec api python -c "import sqlite3; print(sqlite3.connect('outputs/runs/runs.sqlite').execute('select count(*) from runs').fetchone())"` |
| Restart | `docker compose restart api` |
| Change a limit | edit `.env`, then `docker compose up -d api` |
| Switch to stub mode (stop spending) | `AGENT_LLM=stub` in `.env`, then `docker compose up -d api` |
| Roll back | `deployment/deploy.sh <previous commit>` |

Cost guards: the per-client rate limit and the daily cap (`/api/status` shows the count), the
per-turn model-call budget and run deadline (`configs/agent.yaml`), output-token caps per call
(`configs/model.yaml`), and the project's budget alerts.

## 7. Stop or remove

```bash
gcloud compute instances stop "$VM" --zone="$ZONE"        # pause: disk and address still billed
gcloud compute instances start "$VM" --zone="$ZONE"       # the stack restarts by itself
# remove everything after the milestone:
gcloud compute instances delete "$VM" --zone="$ZONE"
gcloud compute addresses delete analyst-ip --region="$REGION"
gcloud compute firewall-rules delete analyst-allow-web
gcloud iam service-accounts delete "$SA"
```

## 8. Fallback

If the VM is not available, the deployment is the local Docker Compose stack (Section 1) with the
demonstration video linked from the root `README.md`.

## 9. Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| Browser warns about the certificate on `sslip.io` | Ports 80/443 closed or `SITE_ADDRESS` wrong; check step 4 and `docker compose logs caddy` |
| `/api/status` shows `llm_configured: false` | `AGENT_LLM` is not `live` or `GOOGLE_CLOUD_PROJECT` is empty in `.env` |
| Answers fail with "An internal service did not respond correctly" | The service account lacks `roles/aiplatform.user`, or the VM was created without `--scopes=cloud-platform` |
| `429` replies | Rate limit or daily cap reached (see `/api/status`); raise it in `.env` if intended |
| Image build stops with "Killed" | Out of memory; `vm_setup.sh` adds 2 GB swap, check `swapon --show` |
| `deploy.sh` says the API did not report the commit | `docker compose logs api`; most often `.env` or `data/processed` is missing |
