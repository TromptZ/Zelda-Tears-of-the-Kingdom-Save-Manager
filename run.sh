#!/usr/bin/env bash
# TotK Save Manager - Linux launcher
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$HERE/TotK_Save_Manager"

if [[ -x "$APP" ]]; then
  exec "$APP" "$@"
elif command -v python3 >/dev/null 2>&1; then
  exec python3 "$HERE/totk_saves.py" "$@"
else
  echo "Unable to find a Python interpreter or the packaged executable." >&2
  exit 1
fi
