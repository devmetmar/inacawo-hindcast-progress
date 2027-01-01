#!/usr/bin/env bash
# Collect, rebuild and push the dashboard from a dedicated clone. Run from cron.
#   */5 * * * * $HOME/inacawo-dashboard-live/scripts/live/publish.sh
# Pushes on every 5-minute run. MIN_PUSH_S only stops back-to-back pushes. This can\n# reach 12 an hour; GitHub Pages' soft limit for branch builds is about 10.
# --dry-run collects and builds, then shows what would be committed.
set -euo pipefail
export PATH="/usr/bin:/bin:${PATH:-}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK_BASE="${WORK_BASE:-$HOME/inacawo-iht}"
KEY="${IHT_BOT_KEY:-$HOME/.ssh/inacawo_dashboard_bot}"
PY="${IHT_LIVE_PYTHON:-$HOME/inacawo-deps/miniforge3/envs/hindcast/bin/python3}"
MIN_PUSH_S="${MIN_PUSH_S:-240}"
LOG="${WORK_BASE}/logs/live_dashboard.log"
DRY=0; [[ "${1:-}" == "--dry-run" ]] && DRY=1

if [[ "${DRY}" -eq 0 ]]; then
  # Only the dedicated clone is reset below; never run this in a working copy.
  [[ -f "${REPO}/.git/live-publisher" ]] || { echo "ERROR: ${REPO} is not marked as the publisher clone" >&2; exit 1; }
  mkdir -p "$(dirname "${LOG}")"
  exec >>"${LOG}" 2>&1
fi
exec 9>"${REPO}/.git/publish.lock"
flock -n 9 || exit 0

export CAWO_INPUT="${CAWO_INPUT:-/scratch/${USER:-$(id -un)}/inacawo-iht/cawo_input}"
export CAWO_POST="${CAWO_POST:-/scratch/${USER:-$(id -un)}/inacawo-iht/cawo_post}"
export USER="${USER:-$(id -un)}"
export GIT_SSH_COMMAND="ssh -i ${KEY} -o IdentitiesOnly=yes -o BatchMode=yes"
cd "${REPO}"

if [[ "${DRY}" -eq 0 ]]; then
  last="$(git log -1 --author=inacawo-dashboard-bot --format=%ct origin/main || true)"
  (( $(date +%s) - ${last:-0} >= MIN_PUSH_S )) || exit 0
  git fetch -q origin main
  git reset -q --hard origin/main
  git clean -qfd data dashboard
fi

[[ "$("${PY}" scripts/live/collect.py)" == "changed" ]] || exit 0
"${PY}" scripts/validate_data.py >/dev/null || { echo "$(date -u +%FT%TZ) validation failed; not published"; exit 1; }
"${PY}" dashboard/generate.py >/dev/null

if [[ "${DRY}" -eq 1 ]]; then git status --short data dashboard | head -20; exit 0; fi
git add data/live data/manifests dashboard/public
git -c user.name=inacawo-dashboard-bot -c user.email=inacawo-dashboard-bot@users.noreply.github.com \
  commit -q -m "Update live progress $(date -u +%FT%H:%MZ)"
git push -q origin HEAD:main
echo "$(date -u +%FT%TZ) published $(git rev-parse --short HEAD)"
