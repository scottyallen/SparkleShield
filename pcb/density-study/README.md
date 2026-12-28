# LED density study

How many SK6812 MINI-E LEDs (reverse-mounted, soldered on the back) fit on the Sparkle Shield, compared with today's 7 columns x 10 rows = 70?

**Answer: 11 rows x 7 columns = 77 LEDs, one more row and no more columns. The board is routed and passes DRC with 0 violations and 0 unconnected.** That uses square pitch, hand-solder pads and a 0.5 mm pad gap. The routed board is `DensityStudy.kicad_pcb`, uniform 36.5 deg rotation, pitch 6.178 mm.

## Results

Best layout for each combination. Header plastic clearance is 0.2 mm except where noted (see Rules). "Geometric" means the placement passes every rule below but was not routed.

| Pads | Pad gap | Pitch | Best rows x cols | LEDs | vs 70 | Pitch (mm) | Rotation | Status |
|---|---|---|---|---|---|---|---|---|
| hand (4.0) | 0.5 | square | 11 x 7 | 77 | +1 row | 6.077-6.279 (built at 6.178) | uniform 36.5 | **routed, DRC clean** |
| hand (4.0) | 0.5 | non-square | 16 x 6 | 96 | +6 rows, -1 col | 7.42 x 4.275 | uniform 22.8 | geometric |
| hand (4.0) | 0.3 | square | 11 x 7 | 77 | +1 row | 6.211 | rows alternate 36.5 / 70.25 | geometric |
| hand (4.0) | 0.3 | non-square | 16 x 6 | 96 | +6 rows, -1 col | 7.42 x 4.268 | uniform 23.4 | geometric |
| hand (4.0) | 1.0 | square | 11 x 7 | 77 | +1 row | 6.076 | checkerboard 8.25 / 90 | geometric |
| hand (4.0) | 1.0 | non-square | 17 x 5 | 85 | +7 rows, -2 cols | 9.32 x 4.034 | uniform -0.5 | geometric |
| stock (3.4) | 0.5 | square | 13 x 8 | 104 | +3 rows, +1 col | 5.286 | uniform 35.6 | geometric |
| stock (3.4) | 0.5 | non-square | 14 x 8 | 112 | +4 rows, +1 col | 5.5 x 4.887 | uniform 34.5 | geometric |
| stock (3.4) | 0.3 | square | 13 x 8 | 104 | +3 rows, +1 col | 5.286 | uniform 35.6 | geometric |
| stock (3.4) | 0.3 | non-square | 14 x 8 | 112 | +4 rows, +1 col | 5.5 x 4.887 | uniform 34.5 | geometric |
| stock (3.4) | 1.0 | square | 12 x 8 | 96 | +2 rows, +1 col | 5.648 | checkerboard 126 / 126 | geometric |
| stock (3.4) | 1.0 | non-square | 9 x 11 | 99 | -1 row, +4 cols | 4.2 x 7.801 | uniform 88.9 | geometric |

Variant with the strict 1.0 mm header plastic clearance, pad gap 0.5:

| Pads | Pitch | Best | LEDs | Pitch (mm) | Rotation |
|---|---|---|---|---|---|
| hand | square | 11 x 7 | 77 | 6.072 | columns alternate 28.25 / 51 |
| hand | non-square | 9 x 10 | 90 | 4.3 x 7.627 | uniform 68.3 |
| stock | square | 13 x 8 | 104 | 5.247 | uniform 36.6 |
| stock | non-square | 15 x 7 | 105 | 6.12 x 4.567 | uniform 29.2 |

Net-aware spacing (pad gap applied only between pads on different nets) gives the same counts: 77 hand, 104 stock. Full rankings (top layouts per combination) are in `results/search-hand.json` and `results/search-stock.json`.

**Sanity check.** Today's layout comes out as expected: uniform 45 deg at 6.35 mm is legal and fits 7 x 10, while 0 deg and 90 deg at 6.35 mm break the pad gap.

## Rules

| Rule | Value |
|---|---|
| LED pad to LED pad | 0.5 mm (also 0.3 and 1.0) |
| Board between cutouts | >= 0.8 mm |
| Cutout to board edge | >= 0.8 mm |
| LED pad to board edge | >= 0.3 mm |
| LED pad to cutout | >= 0.3 mm |
| LED copper to header pads | >= 0.5 mm |
| LED copper to header plastic strip (2.54 mm wide) | >= 0.2 mm primary, 1.0 mm variant |
| Track / space | 0.25 / 0.2 mm (0.2 tracks would fit; 0.25 used throughout) |
| Via | 0.6 / 0.3 mm |
| Hand pads | 1.88 x 0.82 at +-3.06 (reach 4.0) |
| Stock pads | 1.35 x 0.82 at +-2.725 (reach 3.4) |

**Why the header plastic rule is 0.2 mm and not 1.0 mm.** Today's v4 board has only 0.246 mm between LED copper and the header plastic, so a 1.0 mm rule would rule out v4 itself. Physically 0.2 mm is enough:
- The header plastic sits on the back.
- The header pins are soldered from the front.
- The LEDs go on before the headers.

So the iron never has to get between the LED and the plastic, and the only real need is that the parts don't overlap. The 1.0 mm variant is in the second table; for the hand-pad square case it gives the same count, 77.

**Cutout shape.** The cutout is the stock footprint's rectangle plus four corner reliefs. The reliefs reach 1.817 / 1.617 mm from centre, so the search uses the exact shape, split into convex pieces, not a bounding box.

## Method

1. `scripts/search.py`, the lattice search.
   - For every pair of LEDs it builds the forbidden translation set: the Minkowski difference of the two footprints, grown by the clearance.
   - For a square pitch that set gives a forbidden pitch interval along each lattice direction. For a non-square pitch it gives the forbidden row pitches for each column pitch.
   - Counts only go up as pitch goes down, so only the smallest legal pitch matters.
   - A grid is centred in the window left by the headers and edges, and counted.
   - Patterns: uniform, checkerboard, alternating rows, alternating columns.
   - Uniform is searched in 0.5 deg steps (square) or 1 deg steps (non-square). Alternating patterns are searched in 5 deg steps then refined (square), and on a 45 deg grid (non-square).
2. `scripts/rules.py` checks a whole placement exactly (shapely STRtree) and reports the worst margin for each rule.
3. `scripts/plan.py` writes `build/layout.json`.
4. `scripts/gen_pcb.py` (KiCad python) places the parts. `scripts/route.py` with `scripts/router.py` routes them: a 0.05 mm grid maze router with vias, then string-pulled. `gen_pcb.py` then adds the copper and the pours.
5. `scripts/drc.sh` runs kicad-cli DRC.
6. `scripts/render.sh` makes the renders.
7. `scripts/build.sh` runs steps 3-5 end to end.

## The routed board

- `DensityStudy.kicad_pcb`: 77 LEDs, 837 track segments, 231 vias.
- Data chain is column-major like v3: each column runs top to bottom, the last LED of a column feeds the first of the next, starting top-left.
- LED placement margins over the rules:

  | Rule | Margin |
  |---|---|
  | pad gap | +0.141 (actual 0.641 mm) |
  | pad to cutout | +0.598 |
  | pad to edge | +0.505 |
  | header plastic | +0.303 (0.503 mm) |
  | header pad | +0.335 |
  | cutout to edge | +1.018 |

- DRC: `kicad-cli pcb drc --refill-zones --severity-all` gives **0 violations, 0 unconnected**. A custom rule in `DensityStudy.kicad_dru` holds LED pad to LED pad at 0.5 mm. As a check, raising it to 0.7 mm gives 214 clearance violations, so the rule is live.

**Layer plan.** This was found by trial; earlier layer plans left power islands.
- Data links inside a column and the column returns run on the **front**, with a short back stub and via at each LED pad.
- The back carries only those stubs, so the **back VCC pour** reaches all 79 VCC pads (77 LEDs, terminal, SJ1).
- The **front GND pour** reaches each LED's GND pad through one via. Each via sits on a short back stub, placed where it lands in the main front GND region.
- The GND vias are placed *before* the column returns, so the returns route around them instead of fencing them into islands.
- Pour clearance is 0.2 mm, which is needed: 0.25 mm closes the 0.64 mm necks between neighbouring pads.
- SMD pads connect solid; through-hole pins use thermal reliefs.

Things that did not work:
- Links on the back walled the VCC pour into islands.
- Returns on the back cut off the bottom row and the right column from VCC.
- Front returns placed after the GND vias boxed 22 GND vias into islands.
- No back "hop" to break a front return fit anywhere along the column gaps.

**Where the connectors went.** All positions are board-relative, in mm from the top-left corner.

| Part | Position | Side | Notes |
|---|---|---|---|
| DI wire pad (TP1) | (1.9, 3.3) | front | top-left corner, above the left header |
| SJ2 (D6 -> DI) | (4.3, 1.9) | back | top-left corner, above the left header |
| Screw terminal (JP1) | (53.975, 54.6), rotated 270 | front | right edge, in the free strip below the right header; wire entries face outward and the body overhangs the edge like a normal edge terminal |
| SJ1 (ARD 5V -> VCC) | (53.3, 47.6) | back | right edge, in the same strip |
| DO wire pad (TP2) | (53.2, 64.6) | front | bottom-right corner |

**Renders** are in `renders/`: `top.png`, `bottom.png` and `perspective.png`. They were checked by eye:
- the stock reverse-mount MINI-E model sits in each cutout
- the header bodies are on the back with the pins coming through to the front
- the green Phoenix terminal is on the front at the right edge

## What limits each direction

Hand pads, 0.5 mm gap, square pitch, uniform rotation (`scripts/binding.py`, `results/binding-*.json`):

- **Columns.** The x window for LED copper runs from 5.28 to 50.6 mm, between the two header plastic strips. Eight columns need a pitch of 5.51 mm or less (best angle, 50 deg). The LED-to-LED rules need 5.98 mm or more, so the eighth column is 0.47 mm per pitch short.
- **Rows.** The y window is the board height minus the edge rules (pads 0.3 mm, cutouts 0.8 mm from the edge). Twelve rows need 5.68 mm or less, against 5.98 mm needed: 0.30 mm short.
- Either way the real limit is the 4.0 mm hand pad reach. Even at the best angle, the pads of neighbouring LEDs need about 6 mm of pitch.

With stock pads (reach 3.4), the minimum pitch drops to 5.24 mm. That gives 13 x 8 = 104, and the ninth column is then 0.28 mm short.

Non-square grids gain more: 16 x 6 = 96 with hand pads. They pack rows tightly (4.3 mm) and spread columns (7.4 mm), with the LEDs turned about 23 deg so their long axis lies across the row. These were not routed. With only 4.3 mm between rows, room for routing and the pour between rows is much tighter than on the built board.

## Not verified

- Only the primary layout (hand, 0.5, square, 11 x 7) was routed. Every other row of the table is geometric only.
- No schematic and no schematic parity. Nets are assigned directly in `gen_pcb.py`, and `DensityStudy.kicad_sch` is an empty stub.
- No manufacturing check against a specific fab's capabilities beyond the rules above.
- Not checked: power delivery and voltage drop across the pours, or signal integrity of the long front column returns.
- The LED footprint copy in `SparkleShield.pretty/` has its F.SilkS GND dot removed. At this pitch the dot lands on the neighbouring LED's VDD pad. **That leaves no pin-1 mark on silk**, since the two remaining silk lines are symmetric. A real board would need the mark moved, for example to the cutout corner, or left on the fab layer only.
- Capacitors were ignored, as the brief said.
- kicad-cli 10.0.5 sometimes crashes ("SwiftNativeNSArray ... index out of range"), apparently when several kicad-cli processes run at once. `drc.sh` and `render.sh` retry.
- Alternating non-square patterns were only searched on a 45 deg grid, so a finer search could beat the non-square numbers.
