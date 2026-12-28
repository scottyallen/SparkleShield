#!/bin/bash
# Fab outputs, renders and plots for pcb/v4, or pcb/$SS_VARIANT (headless kicad-cli only).
set -euo pipefail
SCRIPTS=$(cd "$(dirname "$0")" && pwd)
SS_VARIANT=${SS_VARIANT:-v4}
cd "$SCRIPTS/../../$SS_VARIANT"
quiet() { grep -v -i -e fontconfig -e wxApp || true; }
PCB=SparkleShield.kicad_pcb
SCH=SparkleShield.kicad_sch
rm -rf fab && mkdir -p fab renders

# Gerbers + drill (JLCPCB: Protel extensions, excellon, mm), then one zip.
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts \
  --use-drill-file-origin -o fab/ $PCB 2>&1 | quiet
kicad-cli pcb export drill --format excellon --excellon-units mm --generate-map --map-format pdf -o fab/ $PCB 2>&1 | quiet
(cd fab && zip -q -r ../SparkleShield-$SS_VARIANT-gerbers.zip . && mv ../SparkleShield-$SS_VARIANT-gerbers.zip .)

# BOM (grouped by value + footprint; solder jumpers are excluded in the schematic).
kicad-cli sch export bom --fields 'Reference,Value,Footprint,${QUANTITY},Datasheet' \
  --labels 'Refs,Value,Footprint,Qty,Datasheet' --group-by 'Value,Footprint' --ref-range-delimiter '' \
  -o bom.csv $SCH 2>&1 | quiet

# Schematic.
kicad-cli sch export pdf -o renders/schematic.pdf $SCH 2>&1 | quiet
kicad-cli sch export svg -o renders/ $SCH 2>&1 | quiet

# 1:1 fit test: the back is where everything is soldered, viewed from the back.
kicad-cli pcb export pdf --layers B.Cu,B.Silkscreen,Edge.Cuts --mode-single --mirror --include-border-title \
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

# 3D renders: every part carries a model (LEDs, caps, headers, terminal).
r() { nice kicad-cli pcb render --quality high "$@" $PCB 2>&1 | grep -i -e error -e fail || true; }
# The long board is 15% longer; zoom out to match so it stays in frame.
ZS=$([ "$SS_VARIANT" = v4-long ] && echo 0.87 || echo 1)
z() { python3 -c "print(round($1 * $ZS, 3))"; }
r --side top --zoom $(z 1) -w 2400 -h 1800 -o renders/top-3d.png
r --side bottom --zoom $(z 1) -w 2400 -h 1800 -o renders/bottom-3d.png
r --side top --perspective --rotate '-35,0,25' --zoom $(z 0.9) -w 2400 -h 1800 -o renders/perspective-front.png
r --side bottom --perspective --rotate '30,0,-20' --zoom $(z 0.72) -w 2400 -h 1800 -o renders/perspective-back.png
ls fab renders
