#!/usr/bin/env bash
# Rebuild everything from engine.json: numbers, CAD, drawings, page. One command from a clean clone.
#   ./build.sh            all of it (CAD is the slow part)
#   ./build.sh numbers    analysis only
#   ./build.sh cad        parts, assembly, drawings
#   ./build.sh page       page/index.html from what is already on disk
set -euo pipefail
cd "$(dirname "$0")"
what=${1:-all}
need() { command -v "$1" >/dev/null || { echo "build.sh needs $1: $2"; exit 1; }; }
modules() { [ -d page/node_modules ] || (cd page && npm ci --silent); }
say() { printf '\n== %s (%s)\n' "$1" "$(date +%H:%M:%S)"; }
need python3 "version 3.10 or newer"; need node "version 18 or newer"
[ -d .venv ] && . .venv/bin/activate
if ! python3 -c 'import numpy, scipy, matplotlib' 2>/dev/null; then
  say "Fetching numpy, scipy and matplotlib into .venv, once"
  [ -d .venv ] || python3 -m venv .venv || { echo "python3 cannot make a virtual environment. On Debian or Ubuntu: apt install python3-venv"; exit 1; }
  . .venv/bin/activate; pip install -q -r requirements.txt
fi
if [ "$what" = all ] || [ "$what" = cad ]; then
  python3 -c 'import build123d, ezdxf, manifold3d' 2>/dev/null || { say "Fetching the CAD kernel into .venv, once, about 500 MB"; [ -d .venv ] || python3 -m venv --system-site-packages .venv; . .venv/bin/activate; pip install -q -r requirements-cad.txt; }
fi
if [ "$what" = all ] || [ "$what" = numbers ]; then
  say "Numbers: cycle, second code, shaft, crank, bearings, tie rods. About a minute"; python3 tools/check.py --write; fi
if [ "$what" = all ] || [ "$what" = cad ]; then
  say "CAD: 81 parts, STEP, page model, prints. The slow part, minutes"; python3 -u cad/build.py              # solids, STEP, page model, prints, flat patterns
  python3 cad/partslist.py; python3 tolerances/stacks.py; python3 cad/check_build.py
  say "Shop drawings"; python3 cad/drawings.py              # shop drawings, PDF and SVG
  say "Four other engines, turned through a revolution"; python3 cad/check_variants.py    # nothing may touch
  say "Thinning the solids for the page"; modules; python3 page/model/pack.py | tail -1; fi    # cad/engine_light.glb to page/assets/model.bin
if [ "$what" = all ] || [ "$what" = page ]; then
  say "Page"; modules; node page/build.mjs; fi
echo "Done. Open page/index.html"
