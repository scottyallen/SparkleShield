#!/bin/bash
# Rebuild the density-study board: plan (optional) -> place -> route -> board + pours -> DRC.
#   scripts/build.sh [plan.py args...]     e.g. scripts/build.sh --pitch 6.2
set -eo pipefail
cd "$(dirname "$0")/.."
KPY=${KPY:-/Users/scotty/code/KiCAD-MCP-Server/venv/bin/python}
VPY=.venv/bin/python
quiet() { grep -v -i -e fontconfig -e wxApp -e swig -e Warn || true; }
mkdir -p build
python3 scripts/gen_project.py | quiet
if [ $# -gt 0 ] || [ ! -f build/layout.json ]; then (cd scripts && nice ../$VPY plan.py "$@" 2>&1 | quiet); fi
rm -f build/routes.json
nice $KPY scripts/gen_pcb.py 2>&1 | quiet          # placement only, writes build/pads.json
nice $VPY scripts/route.py 2>&1 | quiet || true
nice $KPY scripts/gen_pcb.py 2>&1 | quiet          # copper + pours
rm -f '~DensityStudy.kicad_pro.lck'
scripts/drc.sh 2>&1 | grep -v 'Trace/BPT'
