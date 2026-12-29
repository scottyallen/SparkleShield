#!/bin/bash
# Fab outputs, renders and plots for pcb/v5 (headless kicad-cli only).
set -euo pipefail
SCRIPTS=$(cd "$(dirname "$0")" && pwd)
cd "$SCRIPTS/.."
quiet() { grep -v -i -e fontconfig -e wxApp || true; }
PCB=SparkleShield.kicad_pcb
SCH=SparkleShield.kicad_sch
rm -rf fab && mkdir -p fab renders build

# Gerbers + drill (JLCPCB: Protel extensions, excellon, mm), then one zip.
# No paste layers: v5 is all through-hole except the two solder jumpers, which
# are bridged in copper and never get paste.
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts \
  --use-drill-file-origin -o fab/ $PCB 2>&1 | quiet
kicad-cli pcb export drill --format excellon --excellon-units mm --generate-map --map-format pdf -o fab/ $PCB 2>&1 | quiet
(cd fab && zip -q -r ../SparkleShield-v5-gerbers.zip . && mv ../SparkleShield-v5-gerbers.zip .)

# BOM (grouped by value + footprint; solder jumpers are excluded in the schematic).
# The capacitors are optional: the BOM lists all 15, a board works with none.
kicad-cli sch export bom --fields 'Reference,Value,Footprint,${QUANTITY},LCSC,Datasheet' \
  --labels 'Refs,Value,Footprint,Qty,LCSC,Datasheet' --group-by 'Value,Footprint' --ref-range-delimiter '' \
  -o bom.csv $SCH 2>&1 | quiet

# Schematic.
kicad-cli sch export pdf -o renders/schematic.pdf $SCH 2>&1 | quiet
kicad-cli sch export svg -o renders/ $SCH 2>&1 | quiet

# 1:1 fit test: the front, where every part goes in, with the LED outlines on F.Fab.
kicad-cli pcb export pdf --layers F.Cu,F.Silkscreen,F.Fab,Edge.Cuts --mode-single --include-border-title \
  -o fit-test.pdf $PCB 2>&1 | quiet

# 2D layout plots (copper + silkscreen + edge cuts); back plot mirrored = viewed from the back.
kicad-cli pcb export pdf --layers F.Cu,F.Silkscreen,Edge.Cuts --mode-single --include-border-title \
  -o renders/layout-front.pdf $PCB 2>&1 | quiet
kicad-cli pcb export pdf --layers B.Cu,B.Silkscreen,Edge.Cuts --mode-single --mirror --include-border-title \
  -o renders/layout-back.pdf $PCB 2>&1 | quiet
for side in front back; do
  layers=$([ $side = front ] && echo F.Cu,F.Silkscreen,Edge.Cuts || echo B.Cu,B.Silkscreen,Edge.Cuts)
  mirror=$([ $side = back ] && echo --mirror || true)
  kicad-cli pcb export svg --layers $layers --mode-single $mirror --fit-page-to-board --exclude-drawing-sheet \
    -o renders/layout-$side.svg $PCB 2>&1 | quiet
  # Board-only 2000 px image of the same layers, cropped to the outline.
  kicad-cli pcb export svg --layers $layers --mode-single $mirror --page-size-mode 2 --exclude-drawing-sheet \
    -o build/layout-$side-board.svg $PCB 2>&1 | quiet
  rsvg-convert -w 2000 -b white -o renders/layout-$side.png build/layout-$side-board.svg
done

# 3D renders: every part carries a model (the bent LEDs, XFCN PZ254V-21 tall
# double-insulator headers, terminal).
r() { nice kicad-cli pcb render --quality high "$@" $PCB 2>&1 | grep -i -e error -e fail || true; }
r --side top -w 2400 -h 1800 -o renders/top-3d.png
r --side bottom -w 2400 -h 1800 -o renders/bottom-3d.png
r --side top --perspective --rotate '-35,0,25' --zoom 0.9 -w 2400 -h 1800 -o renders/perspective-front.png
# Low side view along the rows: shows the legs' zigzag and the LEDs standing on them.
r --side top --perspective --rotate '-82,0,12' --zoom 1.5 -w 2400 -h 1800 -o renders/perspective-low.png
# Edge-on view from just below the board: shows the tall headers' two stacked insulators.
r --side top --perspective --rotate '-97,0,80' --zoom 1.1 -w 2400 -h 1800 -o renders/perspective-headers.png
ls fab renders
