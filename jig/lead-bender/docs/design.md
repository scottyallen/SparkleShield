# LED lead-bending jig - short design

2026-12-28. Status: approved by Scotty ("build it"), built in CAD. See the README for what was built.

## Why

The through-hole addressable LED (WS2812D-F5, 5mm, same shape as the APA106 on the v3 board) has four legs 1.27mm apart, which makes the pads tiny and easy to bridge. Bending the legs into a zigzag before the kit is packed gives 2.54mm between every pad, so the kit is easy to solder without giving up through-hole LEDs.

## What Scotty decided

- Zigzag bend: legs 1 and 3 one way, legs 2 and 4 the other.
- Bending happens during kitting, not by the kit buyer.
- Force on the LED body is acceptable.
- Start with a single-LED jig. A 10-LED row press may follow.

## Goals

- One LED formed per squeeze, a few seconds each, by someone packing kits.
- Every LED comes out the same: legs drop into the board holes without fiddling.
- No orientation check. The zigzag is identical after a half turn, so the LED can go in either way round.
- Printable in about an hour and easy to re-print with changed numbers.

## Not goals (for now)

- The 10-LED row press.
- The new board footprint and a soldering test board. They follow once the bend is proven.
- A jig that ships in the kit.

## Approaches considered

1. **Push-in funnel** (what I first described). Push the LED legs-first into a pocket with ramps. Rejected: every part of each leg gets dragged through the bend on the way in, so the legs come out curled and work-hardened instead of with one clean jog near the body.
2. **Squeeze die** (chosen, Claude's call). Two jaws with matching stepped faces close on the legs from the sides. Nothing slides along the leg, and both bends of the jog are formed at once.
3. **10-LED row press.** Same jaw shape repeated 10 times. Deferred until the single jaw shape is proven.

## The design

Two printed jaws that slide together on two guide pins. As built, the two jaws are the same part (one is the other turned half a turn), and a 4mm deep well on top of the jaws holds the LED upright and lines its flange up with the fingers (Scotty asked for the well).

- **Loading.** With the jaws open, drop the LED legs-down into the gap. The LED's flange rests on top of the jaws, which sets the height every time.
- **Top band of each jaw (about 2mm tall): flat.** This keeps the first 2mm of leg below the body straight.
- **Below the band: stepped faces.** One jaw has raised lands behind legs 1 and 3, the other behind legs 2 and 4, with matching recesses opposite. Closing the jaws pushes alternate legs 1.27mm to opposite sides and leaves them pointing straight down again.
- **Hard stop.** The jaws close until they touch, leaving a gap the thickness of a leg, so squeeze force does not change the result.
- **Closing.** By hand, or in a small bench vise if hand force is not enough.
- **Check gauge.** A small printed plate with the four zigzag holes. A formed LED must drop into it. This stands in for a real board until one exists.

Numbers to tune on the first prints (all parameters in the CAD script):

| Parameter | Starting value |
|---|---|
| Straight section below the body | 2.0mm |
| Jog each side | 1.27mm, plus 0.3mm extra to cover spring-back |
| Length of the sloped part of the jog | 2.0mm |
| Closed gap for the leg | leg thickness + 0.1mm |

Resulting hole pattern, relative to the LED centre: legs at -1.905, -0.635, +0.635, +1.905mm along the row, alternating +1.27 / -1.27mm across it.

## Checked against the v3 board

- The v3 grid is 6.35mm in both directions (read from `pcb/v3/APA106_uno_shield.brd`). The zigzag with 1.8mm pads leaves about 1.8mm between pads of neighbouring LEDs, so it fits the existing 7x10 grid.
- The v3 footprint already spread and staggered the legs slightly (0.3mm stagger). This is the same idea taken much further.

## Revision, later the same day: fixed holder plate

Scotty pointed out that the LED could still move up and down, and he was right: nothing held it down, and the sloped finger faces push the legs upward as the jaws close. He chose a fixed holder over holding the LED down with a finger, and a 1mm straight section over 2mm.

As built now:

- **Holder plate (fixed).** The LED slides in sideways. A lip over the flange holds it down, a slot grips the top 1mm of the legs, and the slot's end sets the LED's position along the row. The plate's underside is where the bend starts.
- **Two identical sliders** under the plate carry the stepped faces described above.
- **Tray** with rails, a centre stop both sliders close against, and a post the holder screws to.

The straight section is the plate's thickness, 1mm. With a 1.6mm slope the LED sits about 2.6mm above the board. The two-jaw version described above is superseded; the stepped-face geometry is unchanged.

## Second revision, same day: back to two jaws, with the holding built in

Scotty asked why the holder could not be built into each half. It can, with one catch: features on a jaw only reach the LED at the end of the squeeze, after the fingers have started bending. He chose to try that first because it is the simpler tool. The fixed-holder version above stays in the branch history (commit `810f4b5`) as the fallback.

As built now: two identical jaws on guide pins. Each has the fingers, half of a well with a lip over the flange, a groove for the top 1mm of the legs, and a guide wall that sticks out past its face to line the LED up while the jaws are open. Scotty then asked for a top over the LED body as well, so positioning does not rely on the lip alone: each well half now closes over the dome. At his request the cavity is a plain cylinder with a flat roof, not shaped to the dome. The README describes it and the weak point to test.

## Left to the builder

- CAD as a parametric script (Claude's call), files in the SparkleShield repo under `jig/lead-bender/`.
- Print orientation and material. The lands are about 1mm wide, which is near the limit for a 0.4mm nozzle. If they print badly, widen the tool or use a resin print.
- Guide pin type (dowel pins or M3 screws).

## Not yet known

- Real leg thickness, leg length, and whether the legs have stop bumps near the body. The first version uses datasheet numbers and has to be checked against a real LED with calipers before the final print.
- How much the legs spring back, and how long printed lands last. Both come out of the first test prints.
