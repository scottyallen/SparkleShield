# LED lead-bending jig

A squeeze die that bends the four legs of a 5mm through-hole addressable LED (WS2812D-F5, APA106) into a zigzag. Legs 1 and 3 go one way and legs 2 and 4 the other, so the board pads can sit 2.54mm apart in place of 1.27mm. Meant for use while packing kits.

Why and how it was designed: [docs/design.md](docs/design.md). Picture of the idea: [docs/diagram.html](docs/diagram.html).

**Status (2026-12-28): designed and checked in CAD, not printed, never tried on a real LED.** The LED dimensions are datasheet numbers, not measurements.

![One jaw, as printed](docs/renders/jaw-print-orientation.png)

![Jaws open with an LED loaded](docs/renders/jig-open.png)

## What to print

| File | How many | How |
|---|---|---|
| `STL/jaw.stl` | 2 | As exported: lying on its back, working face up. No supports. |
| `STL/gauge.stl` | 1 | Flat. The four holes will likely need clearing with a 1mm drill. |

The two jaws are the same part. Turn one half a turn and its fingers fit the pocket of the other.

Also needed: two 3mm pins about 30mm long (dowel pins or M3 screws). Each jaw has one tight hole and one loose hole. Push a pin into the tight hole of each jaw; it slides in the loose hole of the other.

## How to use it

1. Open the jaws about 4.5mm.
2. Drop an LED in legs-down, between the two cheeks on top. Either way round is fine.
3. Squeeze until the jaws touch.
4. Open, lift the LED out, and check that it drops into the gauge.

## What to measure before trusting it

- Leg thickness, leg length and flange diameter of a real LED, with calipers. Put the numbers into the parameters at the top of `src/lead_bender.py`.
- Whether the legs have wider stop bumps near the body. The top groove assumes they do not.
- Whether the flange has a flat. If it does, the LED can sit up to about 0.4mm off-centre between the cheeks.

## What the first prints should tell us

- **Spring-back.** The tool bends 0.3mm past 1.27mm (`overbend`). If legs come out short of the gauge holes, raise it; if past, lower it.
- **Whether the fingers print.** They are 0.9mm wide with 0.37mm gaps to the other jaw's fingers. If they fuse or break, try a resin print before changing the design.
- **Wear.** How many LEDs the printed fingers last.

## Rebuild and check

Uses the `cad` tool (text-to-cad, build123d).

```bash
cad run jig/lead-bender/src/lead_bender.py         # build the models
cad run jig/lead-bender/src/check_lead_bender.py   # 10 geometry checks
```

The checks cover: closed jaws do not collide, bent legs fit the closed jaws with clearance, an LED with straight legs drops into the open jaws, bent legs pass the gauge, and the hole pattern fits the v3 board's 6.35mm LED grid with 1.8mm pads. Two of them are deliberate failures (unbent legs must collide) to prove the checks can fail.

They do not cover: anything about how the metal actually bends, or print tolerances.
