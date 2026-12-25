#!/usr/bin/env bash
# Updates the application or switches between the production (main) and test branch.
# Started as root by lpr-importer-update.service; the web app writes the request file.
# The same unit applies web address / HTTPS changes: those come as config-request.json (scripts/configure.sh).
set -uo pipefail

#
# Security model: this script runs as root, but /opt/lpr-importer and /var/lib/lpr-importer
# belong to the app user. So root never runs or installs anything from that tree:
#  - this script itself lives in /usr/local/libexec/lpr-importer (root-owned copy);
#  - the code is fetched as root into a root-owned mirror from a pinned URL, and the
#    unit/sudoers files and root scripts are installed from that mirror's commit;
#  - log and status are written to root-owned /var/log/lpr-importer;
#  - inside the app's directories only the app user acts (runuser).

APP_DIR=/opt/lpr-importer
APP_USER=lprimporter
STATE_DIR=/var/lib/lpr-importer
LIBEXEC=/usr/local/libexec/lpr-importer
MIRROR=/var/lib/lpr-importer-updater/repo.git
LOG_DIR=/var/log/lpr-importer
REPO_URL="https://github.com/rhisijmuiden/unifi-fabric-lpr-importer.git"
# Root-owned override written by install.sh --repo.
[[ -f /etc/lpr-importer/update.conf && ! -L /etc/lpr-importer/update.conf ]] && . /etc/lpr-importer/update.conf
REQUEST="$STATE_DIR/update-request.json"
STATUS="$LOG_DIR/update-status.json"
LOG="$LOG_DIR/update.log"

install -d -o root -g root -m 0755 "$LOG_DIR" "$LIBEXEC" "$(dirname "$MIRROR")"

as_app() { runuser -u "$APP_USER" -- "$@"; }

write_status() {  # state, message (STATUS is in root-owned LOG_DIR)
  python3 - "$STATUS" "$1" "$2" "${CHANNEL:-}" "${OLD_COMMIT:-}" <<'PY'
import json, sys, datetime
path, state, message, channel, old = sys.argv[1:6]
try:
    data = json.load(open(path))
except Exception:
    data = {}
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
data.update(state=state, message=message, channel=channel, previous_commit=old, updated_at=now)
if state == "running" and message == "Starting":
    data["started_at"] = now
json.dump(data, open(path, "w"))
PY
}

if [[ -f "$STATE_DIR/config-request.json" ]]; then
  # Root-owned copy, installed by install.sh or by a previous update; never the app-writable one.
  if [[ -x "$LIBEXEC/configure.sh" ]]; then
    exec "$LIBEXEC/configure.sh" --request
  fi
  install -d -o root -g root -m 0755 "$LOG_DIR"
  echo "configure.sh is not installed in $LIBEXEC yet; run an update first" >>"$LOG_DIR/config.log"
  python3 -c 'import json,sys,datetime;json.dump({"state":"failed","message":"Update the application once before changing the web address","updated_at":datetime.datetime.now(datetime.timezone.utc).isoformat()},open(sys.argv[1],"w"))' \
    "$LOG_DIR/config-status.json"
  exit 1
fi

exec >>"$LOG" 2>&1
echo
echo "===== $(date -Is) update requested ====="

CHANNEL=$(python3 -c "import json;print(json.load(open('$REQUEST'))['channel'])" 2>/dev/null || true)
if [[ "$CHANNEL" != "main" && "$CHANNEL" != "test" ]]; then
  write_status failed "Invalid update request"
  exit 1
fi
OLD_COMMIT=$(as_app git -C "$APP_DIR" rev-parse HEAD)
write_status running "Starting"
echo "Channel: $CHANNEL, current commit: $OLD_COMMIT"

fail() {
  echo "!! $1 - rolling back to $OLD_COMMIT"
  write_status running "Rolling back"
  as_app git -C "$APP_DIR" checkout -q -B "$PREV_BRANCH" "$OLD_COMMIT" \
    && as_app env HOME="$STATE_DIR" APP_DIR="$APP_DIR" "$APP_DIR/scripts/build.sh" \
    && systemctl restart lpr-importer.service
  write_status failed "$1. The previous version was restored."
  exit 1
}

PREV_BRANCH=$(as_app git -C "$APP_DIR" rev-parse --abbrev-ref HEAD)

echo "==> Database snapshot before update"
as_app mkdir -p "$STATE_DIR/pre-update"
SNAP="$STATE_DIR/pre-update/$(date +%Y%m%d-%H%M%S)-$OLD_COMMIT.dump"
as_app pg_dump -Fc -f "$SNAP" lprimporter || fail "Database snapshot failed"
ls -1t "$STATE_DIR"/pre-update/*.dump 2>/dev/null | tail -n +6 | xargs -r rm -f

echo "==> Fetching $CHANNEL from $REPO_URL"
[[ -d "$MIRROR" ]] || git init --quiet --bare "$MIRROR" || fail "Could not prepare the update mirror"
git --git-dir="$MIRROR" fetch --quiet --force "$REPO_URL" "+refs/heads/$CHANNEL:refs/heads/$CHANNEL" || fail "Could not download the update"
COMMIT=$(git --git-dir="$MIRROR" rev-parse --verify "refs/heads/$CHANNEL^{commit}") || fail "Could not download the update"
as_app git -C "$APP_DIR" fetch --quiet "$MIRROR" "+refs/heads/$CHANNEL:refs/remotes/origin/$CHANNEL" || fail "Could not download the update"
as_app git -C "$APP_DIR" checkout -q -f -B "$CHANNEL" "$COMMIT" || fail "Checkout failed"
as_app git -C "$APP_DIR" remote set-url origin "$REPO_URL" || true
as_app git -C "$APP_DIR" branch -q --set-upstream-to="origin/$CHANNEL" "$CHANNEL" || true

# Install the systemd/sudoers files and root scripts from the verified commit, never from the app tree.
from_commit() {  # path, mode, destination
  local tmp
  tmp=$(mktemp) || return 1
  if git --git-dir="$MIRROR" show "$COMMIT:$1" >"$tmp"; then
    install -o root -g root -m "$2" "$tmp" "$3"; local rc=$?
  else
    local rc=1
  fi
  rm -f "$tmp"; return $rc
}
from_commit deploy/lpr-importer.service 0644 /etc/systemd/system/lpr-importer.service || fail "Could not install the service files"
from_commit deploy/lpr-importer-update.service 0644 /etc/systemd/system/lpr-importer-update.service || fail "Could not install the service files"
SUDOERS_TMP=$(mktemp)
if git --git-dir="$MIRROR" show "$COMMIT:deploy/sudoers" >"$SUDOERS_TMP" && visudo -cqf "$SUDOERS_TMP"; then
  install -o root -g root -m 0440 "$SUDOERS_TMP" /etc/sudoers.d/lpr-importer
fi
rm -f "$SUDOERS_TMP"
for script in update.sh configure.sh; do
  if git --git-dir="$MIRROR" cat-file -e "$COMMIT:scripts/$script" 2>/dev/null; then
    from_commit "scripts/$script" 0755 "$LIBEXEC/$script" || fail "Could not install $script"
  fi
done
systemctl daemon-reload

write_status running "Building"
as_app env HOME="$STATE_DIR" APP_DIR="$APP_DIR" "$APP_DIR/scripts/build.sh" || fail "Build failed"

write_status running "Restarting"
systemctl restart lpr-importer.service || fail "Restart failed"
sleep 3
HEALTH=http://127.0.0.1:8080/api/health
grep -qE '^LPR_TLS_CERT=.+' /etc/lpr-importer/lpr-importer.env 2>/dev/null && HEALTH=https://127.0.0.1:8080/api/health
for _ in $(seq 1 20); do
  if curl -fsSk "$HEALTH" >/dev/null 2>&1; then
    NEW=$(as_app git -C "$APP_DIR" rev-parse --short=10 HEAD)
    echo "Update finished: now on $CHANNEL @ $NEW"
    write_status success "Now on $CHANNEL ($(cat "$APP_DIR/VERSION"), $NEW)"
    exit 0
  fi
  sleep 2
done
fail "The application did not come back after the update"
