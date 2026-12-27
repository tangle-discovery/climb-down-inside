#!/usr/bin/env bash
# Recompute the headline numbers from source and fail when one has drifted. Needs python3 (numpy, scipy) and node 18 or newer. Under ten minutes.
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] && . .venv/bin/activate
if ! python3 -c 'import numpy, scipy' 2>/dev/null; then
  [ -d .venv ] || python3 -m venv .venv
  . .venv/bin/activate; pip install -q -r requirements.txt
fi
command -v node >/dev/null || { echo "check.sh needs node 18 or newer for the second code (page/src/physics)"; exit 1; }
exec python3 tools/check.py "$@"
