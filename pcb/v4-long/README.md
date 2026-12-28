# Sparkle Shield v4 long

This is the v4 board (see `../v4/README.md`) made 10.5 mm longer, so that nothing on its back sits over the Arduino Uno's USB-B socket or barrel jack.

![USB end, v4 vs v4 long](renders/compare-usb-end.png)

## Why

With standard male headers the shield's underside sits 11.04 mm above the Uno's board. The Uno's USB-B shell is 11.0 mm tall and its barrel jack 10.7 mm. On the base v4 the bottom row of LEDs hangs about 1.0 mm below the shield right over both of them, with bare VCC and data pads against the grounded USB shell: D10, D19, D20, D29, D30 over the USB-B shell, and D59, D60, D69, D70 and the DO pad over the barrel jack.

## What changed

- **Board:** 55.88 x 80.35 mm (was 55.88 x 69.85). The extra 10.5 mm is at the D0 end, the end away from the USB socket. Same width and corner radii.
- **LED grid:** all 70 LEDs, with the same 6.35 mm pitch, 45-degree rotation, hand-solder footprint and chain order, moved 10.5 mm toward the D0 end. So did everything routed off the grid: the data hops, the column returns, the DI pad, SJ2 and the D6 feed, and C1-C6 and C12 along the top.
- **How far:** the smallest shift that keeps every LED pad and body at least 1.0 mm (in plan view) from both jacks is 10.30 mm, binding on D70's DOUT pad against the barrel jack. It is rounded up to 10.5 mm, which leaves 1.20 mm there.
- **Unchanged:** the four Arduino headers at their real Uno positions (same as the fixed v4, so the 32 pins line up with the sockets to 0.000 mm), JP1, the netlist, and the GND (front) and VCC (back) pours.
- **The new strip at the USB end** has nothing on the back but copper and silkscreen:
  - The VCC pour runs across it, so JP1 now feeds the columns through a 10 mm wide band instead of the 0.5 mm necks along the old bottom margin.
  - Over the USB-B shell (plus 1 mm) the back has no copper at all (a B.Cu keep-out), because the grounded metal shell touches the shield in practice.
  - The barrel jack is plastic on top and keeps the masked VCC pour.
  - The front has the "Sparkle Shield" title, and the back has "Solder all the things!" and the cap value legend.
- **Parts that moved off the jacks:**
  - The DO wire pad moved to the right edge strip, above JP1. It is fed on the front from the via under D70.
  - SJ1 moved right beside the Arduino 5V pin, so `/ARD_5V` is 2 mm long instead of 33 mm.
- **Capacitors:** 14 x 100 nF + 1 x 10 uF, as on v4. None sit in the new strip or over a jack.
  - C1-C6: top margin.
  - C7: beside the analog header.
  - C8: top right, beside column 7.
  - C9 and C15: right strip, below the power header.
  - C10: left strip, below the D8-SCL header.
  - C11: left strip, above the D0 end of the header.
  - C12: top right corner.
  - C13, C14: left strip.

## Checks

| Check | Result |
|---|---|
| ERC | 0 |
| DRC (`--schematic-parity --severity-all`) | 0 violations, 0 unconnected, 0 parity issues |
| `verify.py` (chain, nets, LED positions = v3 + 10.5 mm shift, clearances, keep-outs) | all pass |
| Parts or back pads over the USB-B shell | none; nearest is D20/D30 pad 4 at 3.88 mm, nearest body D20/D30 at 4.59 mm |
| Parts or back pads over the barrel jack | no back-side part; nearest is D70 pad 4 at 1.20 mm and D70's body at 1.91 mm. JP1's body is on the front and overhangs it in plan view, as on v4, but that body sits above the shield |
| Through-hole joints below the shield (pins, solder, wire ends) | JP1's pins (1.9 mm below the shield) are 3.62 mm from the barrel jack solid. Every through-hole pad is also modelled as a cylinder of the full pad diameter, hanging 2.5 mm below the shield to allow for a soldered wire end. Nearest to the jack: JP1 at 2.66 mm, then the DO pad at 4.10 mm. Nearest to the USB-B shell: JP1 at 30.5 mm. In plan view JP1's pad edges are 1.72 mm from the jack's bounding box |
| Vertical gap | the USB-B shell top is 0.045 mm below the shield's underside, and the barrel jack top 0.345 mm (Uno model, standard headers). The shell effectively touches the shield, which is why the back has no copper over it |

The Uno clearance numbers come from `sparkleshield-assets/shield-on-uno-long` (`scripts/check.sh v4-long`). That script exports the shield plus the Uno model as a STEP file and measures the plan-view distance from every part body and back pad to the jacks.

## Renders

- `renders/usb-clearance-perspective-compare.png`: low three-quarter view of the USB end from one camera, v4 vs v4 long. The single renders are `usb-clearance-perspective.png` (v4 long, annotated with the measured clearances) and `usb-clearance-perspective-v4-original.png`. On v4, D10 and D30 overlap the shell top by 0.98 mm, hidden inside it in the render.
- `renders/compare-usb-end.png`: the USB end, v4 vs v4 long, both on the Uno.
- `renders/on-uno-*.png`: v4 long on the Uno (hero, USB end, low side view, top).
- `renders/top-3d.png`, `bottom-3d.png`, `perspective-front.png`, `perspective-back.png`: the board alone.
- `renders/layout-front.png` and `layout-back.png` (the back mirrored, as seen from the back), plus the PDF/SVG plots and the schematic.

## Build

From `pcb/v4`: `SS_VARIANT=v4-long scripts/build.sh fab`. The same generator builds both boards; see `../v4/scripts/README.md`.

## Not verified

Everything in the v4 README's "Risks and things not verified" applies here too. In addition:

- The clearance is from the 3D models: the Uno model's USB-B and barrel jack bodies, and KiCad's stock LED and cap models.
- The power study (`sparkleshield-assets/power-check`) was run on the base v4, not on this board. The wide VCC strip should only make it better, but that has not been solved numerically.
