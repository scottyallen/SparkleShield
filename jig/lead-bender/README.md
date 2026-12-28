# LED lead-bending jig

A jig that bends the four legs of a 5mm through-hole addressable LED (WS2812D-F5, APA106) into a zigzag. Legs 1 and 3 go one way and legs 2 and 4 the other, so the board pads can sit 2.54mm apart in place of 1.27mm. Meant for use while packing kits.

Why and how it was designed: [docs/design.md](docs/design.md). Picture of the idea: [docs/diagram.html](docs/diagram.html).

**Status (2026-12-28): designed and checked in CAD, not printed, never tried on a real LED.** The LED dimensions are datasheet numbers, not measurements.

![Jaws open with an LED loaded](docs/renders/jig-open.png)

![One jaw, as printed](docs/renders/jaw-print-orientation.png)

## How it works

Two jaws slide together on two guide pins. They are the same part: turn one half a turn and it mates with the other. Each jaw carries:

- **Fingers** that push two of the four legs across to the other side.
- **Half of a well** on top. Up to the top of the LED's flange it is flange-sized. Above that it narrows to the LED's body, and that step is a lip that holds the flange down once the jaws are closed.
- **A groove** that grips the top 1mm of the legs once the jaws are closed, so that part stays straight.
- **A guide wall** beside the well that sticks out past the jaw's face. With one from each jaw, the LED sits between two walls and lines up with the fingers even while the jaws are open.

A bent LED sits about 2.6mm above the board (1mm straight plus 1.6mm of slope).

**The known weak point:** the lip and the groove only close around the LED at the very end of the squeeze, but the fingers reach the legs when the jaws are still about 3mm apart. So the LED is loose for most of the stroke and may ride up, and the lip then has to push it back down as the jaws meet. If the LED has lifted more than about 0.3mm by then, the lip will catch the side of the flange and the jaws will not close. Resting a finger on the dome while squeezing avoids that.

## What to print

| File | How many | How |
|---|---|---|
| `STL/jaw.stl` | 2 | As exported: lying on its back, working face up. No supports. |
| `STL/gauge.stl` | 1 | Flat. The four holes will likely need clearing with a 1mm drill. |

Also needed: two 3mm pins about 30mm long (dowel pins or M3 screws). Each jaw has one tight hole and one loose hole. Push a pin into the tight hole of each jaw; it slides in the loose hole of the other.

## How to use it

1. Open the jaws about 4.5mm.
2. Drop an LED in from above, legs down, between the two guide walls. Either way round is fine.
3. Squeeze until the jaws touch.
4. Open, lift the LED out, and check that it drops into the gauge.

## What to measure before trusting it

- Leg thickness, leg length, flange diameter, flange thickness and body diameter of a real LED, with calipers. Put the numbers into the parameters at the top of `src/lead_bender.py`.
- Whether the legs have wider stop bumps near the body. The groove assumes they do not.
- Whether the flange has a flat. If it does, the LED can sit up to about 0.4mm off-centre between the guide walls.

## What the first prints should tell us

- **Whether the LED seats at the end of the squeeze.** This is the weak point described above, and the main thing to find out. If it jams or the lip wears, the fallback is the fixed-holder version (see below).
- **Spring-back.** The tool bends 0.3mm past 1.27mm (`overbend`). If legs come out short of the gauge holes, raise it; if past, lower it.
- **Whether the fingers print.** They are 0.9mm wide with 0.37mm gaps to the other jaw's fingers. If they fuse or break, try a resin print before changing the design.
- **Whether legs slide off the fingers.** The finger faces are flat, so nothing centres a leg on its finger. The guide walls, and the other jaw's fingers acting as side walls, limit how far it can slide. Wider fingers (`land_width`) hold the leg better but leave less room between the jaws' fingers. Print pairs at 1.0mm and 1.1mm as well as 0.9mm and compare:

  | Finger width | Gap to neighbouring finger | Worst case still on the finger (of a 0.5mm leg) |
  |---|---|---|
  | 0.9mm (default) | 0.37mm | 0.13mm |
  | 1.0mm | 0.27mm | 0.23mm |
  | 1.1mm | 0.17mm | 0.33mm |
- **Hold-down play.** The lip leaves about 0.2mm of up-and-down play above the flange when closed. That number depends on the real flange thickness.
- **Wear.** How many LEDs the printed fingers and lip last.

## Rebuild and check

Uses the `cad` tool (text-to-cad, build123d).

```bash
cad run jig/lead-bender/src/lead_bender.py         # build the models
cad run jig/lead-bender/src/check_lead_bender.py   # 18 geometry checks
```

The checks cover: closed jaws do not collide, bent legs and the LED body fit the closed jaws, an LED with straight legs drops into the open jaws from above, the open jaws stop an LED shifted 0.3mm along the row, the closed jaws stop an LED lifted 0.3mm, bent legs pass the gauge, and the hole pattern fits the v3 board's 6.35mm LED grid with 1.8mm pads. Two are deliberate failures (unbent legs must collide) to prove the checks can fail.

They do not cover: anything about how the metal actually bends, what happens to the LED part-way through the squeeze, or print tolerances.

## Fallback: fixed-holder version

Commit `810f4b5` on this branch has a different design: the LED slides sideways into a fixed plate that holds it for the whole squeeze, with two sliders under the plate and a tray. It is four printed parts in place of two. Scotty preferred to try this two-jaw version first because it is simpler.
