#!/bin/bash
# Regenerate everything in pcb/v4 (or a variant) from the scripts, then check it.
#   scripts/build.sh          footprints, schematic, project, board, ERC, DRC
#   scripts/build.sh fab      ... plus gerbers, drill, zip, renders, plots, BOM
#   SS_VARIANT=v4-long scripts/build.sh [fab]    the same for pcb/v4-long
set -euo pipefail
SCRIPTS=$(cd "$(dirname "$0")" && pwd)
export SS_VARIANT=${SS_VARIANT:-v4}
mkdir -p "$SCRIPTS/../../$SS_VARIANT"
cd "$SCRIPTS/../../$SS_VARIANT"
[ -f fp-lib-table ] || cp "$SCRIPTS/../fp-lib-table" .
KPY=${KPY:-/Users/scotty/code/KiCAD-MCP-Server/venv/bin/python}
mkdir -p build
quiet() { grep -v -i -e fontconfig -e wxApp || true; }
python3 "$SCRIPTS/gen_footprints.py"
python3 "$SCRIPTS/gen_schematic.py"
python3 "$SCRIPTS/gen_project.py"
kicad-cli sch export netlist --format kicadxml -o build/netlist.xml SparkleShield.kicad_sch 2>&1 | quiet
nice "$KPY" "$SCRIPTS/gen_pcb.py" build/netlist.xml 2>&1 | quiet
kicad-cli sch erc --format json --severity-all -o build/erc.json SparkleShield.kicad_sch 2>&1 | quiet
rm -f build/drc.json
nice kicad-cli pcb drc --schematic-parity --refill-zones --severity-all --format json -o build/drc.json SparkleShield.kicad_pcb 2>&1 | quiet || true
if [ ! -s build/drc.json ]; then
  # kicad-cli 10.0.5 on macOS sometimes aborts in --refill-zones (Swift array
  # index fault). gen_pcb.py has already filled the zones with the project
  # rules, so check that saved fill instead.
  echo "refill-zones DRC crashed; rerunning DRC on the fill saved by gen_pcb.py"
  nice kicad-cli pcb drc --schematic-parity --severity-all --format json -o build/drc.json SparkleShield.kicad_pcb 2>&1 | quiet
fi
python3 -c "import json; d=json.load(open('build/erc.json')); print('== ERC:', sum(len(s['violations']) for s in d['sheets']))"
python3 "$SCRIPTS/drc_summary.py" build/drc.json 3
nice "$KPY" "$SCRIPTS/verify.py" 2>&1 | quiet
if [ "${1:-}" = fab ]; then bash "$SCRIPTS/fab.sh"; fi
