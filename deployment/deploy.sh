#!/usr/bin/env bash
# Deploy a commit of the repository on the VM: check it out, rebuild the images and restart the
# stack, then confirm that /api/status reports the new commit. Run on the VM from the checkout:
#
#   deployment/deploy.sh                       # the tip of origin/docs/milestone-6
#   deployment/deploy.sh m6-freeze             # a tag, branch or commit
#
# The GitHub Actions workflow .github/workflows/deploy.yml runs this script over SSH.
# .env and data/processed/ stay on the VM and are never part of the repository.
set -euo pipefail

# The whole script is one function, read before it runs: the checkout below may replace this
# file, and bash would otherwise go on reading the new version part-way through.
main() {
REF="${1:-docs/milestone-6}"
cd "$(dirname "$0")/.."

test -f .env || { echo "missing .env (copy .env.example and fill it in)"; exit 1; }
test -f data/processed/catalogue.json || { echo "missing data/processed (copy the frozen tables)"; exit 1; }

git fetch --tags --prune origin
if git show-ref --verify --quiet "refs/remotes/origin/${REF}"; then
  git checkout --detach "origin/${REF}"
else
  git checkout --detach "${REF}"
fi
export GIT_COMMIT
GIT_COMMIT="$(git rev-parse --short=12 HEAD)"
echo "deploying ${REF} at ${GIT_COMMIT}"

docker compose build --build-arg GIT_COMMIT="${GIT_COMMIT}" api ui
docker compose up -d --remove-orphans
docker image prune -f >/dev/null

site="$(grep -E '^SITE_ADDRESS=' .env | cut -d= -f2-)"
for _ in $(seq 1 40); do
  if status="$(curl -fsSk "https://${site:-localhost}/api/status" 2>/dev/null)"; then
    echo "${status}"
    grep -q "\"git_commit\":\"${GIT_COMMIT}\"" <<<"${status}" && { echo "deployed ${GIT_COMMIT}"; exit 0; }
  fi
  sleep 3
done
echo "the API did not report commit ${GIT_COMMIT}; see: docker compose logs api" >&2
exit 1
}

main "$@"
