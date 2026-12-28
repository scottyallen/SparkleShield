#!/bin/bash
# Regenerate everything in pcb/v4 from the scripts, then check it.
#   scripts/build.sh          footprints, schematic, project, board, ERC, DRC
#   scripts/build.sh fab      ... plus gerbers, drill, zip, renders, plots, BOM
set -euo pipefail
cd "$(dirname "$0")/.."
KPY=${KPY:-/Users/scotty/code/KiCAD-MCP-Server/venv/bin/python}
mkdir -p build
quiet() { grep -v -i -e fontconfig -e wxApp || true; }
python3 scripts/gen_footprints.py
python3 scripts/gen_schematic.py
python3 scripts/gen_project.py
kicad-cli sch export netlist --format kicadxml -o build/netlist.xml SparkleShield.kicad_sch 2>&1 | quiet
nice "$KPY" scripts/gen_pcb.py build/netlist.xml 2>&1 | quiet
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
python3 scripts/drc_summary.py build/drc.json 3
nice "$KPY" scripts/verify.py 2>&1 | quiet
if [ "${1:-}" = fab ]; then bash scripts/fab.sh; fi
