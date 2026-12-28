#!/bin/bash
# 3D renders of the density-study board into renders/ (retries: see drc.sh).
cd "$(dirname "$0")/.."
export FONTCONFIG_FILE=/dev/null
mkdir -p renders
run() {  # out, args...
  out=$1; shift
  for i in 1 2 3 4 5 6; do
    rm -f "$out"
    nice kicad-cli pcb render --quality high -w 1600 -h 1200 "$@" -o "$out" DensityStudy.kicad_pcb >/dev/null 2>&1
    [ -s "$out" ] && return 0
    echo "kicad-cli crashed rendering $out (attempt $i), retrying" >&2
  done
  return 1
}
run renders/top.png --side top
run renders/bottom.png --side bottom
run renders/perspective.png --perspective --rotate -40,0,30 --zoom 0.9
rm -f '~DensityStudy.kicad_pro.lck'
ls -la renders
