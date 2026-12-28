# LED lead-bending jig

A jig that bends the four legs of a 5mm through-hole addressable LED (WS2812D-F5, APA106) into a zigzag. Legs 1 and 3 go one way and legs 2 and 4 the other, so the board pads can sit 2.54mm apart in place of 1.27mm. Meant for use while packing kits.

Why and how it was designed: [docs/design.md](docs/design.md). Picture of the idea: [docs/diagram.html](docs/diagram.html).

**Status (2026-12-28): designed and checked in CAD, not printed, never tried on a real LED.** The LED dimensions are datasheet numbers, not measurements.

![Jig with the sliders open and an LED loaded](docs/renders/jig-open-end.png)

## How it works

- **Holder (green).** A fixed plate. The LED slides in sideways from the open end. A lip over the LED's flange stops it lifting, a slot grips the top 1mm of the legs, and the end of the slot sets where the LED stops.
- **Sliders (orange and blue).** Two copies of the same part. They slide toward each other under the holder, and their fingers push alternate legs to opposite sides.
- **Tray (grey).** Rails the sliders run on, a centre stop both sliders close against, and the post the holder screws to.

The bend starts at the underside of the holder plate, so it is at the same height on every LED. A bent LED sits about 2.6mm above the board (1mm straight plus 1.6mm of slope).

## What to print

| File | How many | How |
|---|---|---|
| `STL/slider.stl` | 2 | As exported: lying on its back, working face up. No supports. |
| `STL/holder.stl` | 1 | As exported: flat side down. No supports. |
| `STL/tray.stl` | 1 | As exported: floor down. No supports. |
| `STL/gauge.stl` | 1 | Flat. The four holes will likely need clearing with a 1mm drill. |

Also needed: two M3 screws about 10mm long. They go down through the holder into the top of the post and cut their own thread in the plastic.

## How to use it

1. Set both sliders on the rails and screw the holder to the post.
2. Pull the sliders about 4.5mm apart.
3. Slide an LED into the holder from the open end, legs in the slot, until it stops. Either way round is fine.
4. Pinch the two sliders together until they stop.
5. Pull them apart, slide the LED out, and check that it drops into the gauge.

## What to measure before trusting it

- Leg thickness, leg length, flange diameter, flange thickness and body diameter of a real LED, with calipers. Put the numbers into the parameters at the top of `src/lead_bender.py`.
- Whether the legs have wider stop bumps near the body. The slot in the holder assumes they do not.

## What the first prints should tell us

- **The leg slot.** It is 0.7mm wide for a 0.5mm leg, in a plate 1mm thick. It is the finest feature in the jig and may print closed, or the plate may flex. If so, raise `straight_below_body`, which thickens the plate and makes the LED sit higher.
- **Spring-back.** The tool bends 0.3mm past 1.27mm (`overbend`). If legs come out short of the gauge holes, raise it; if past, lower it.
- **Whether the fingers print.** They are 0.9mm wide with 0.37mm gaps to the other slider's fingers. If they fuse or break, try a resin print before changing the design.
- **Whether legs slide off the fingers.** The finger faces are flat, so nothing centres a leg on its finger. The holder's slot, and the other slider's fingers acting as side walls, limit how far it can slide. Wider fingers (`land_width`) hold the leg better but leave less room between the sliders' fingers. Print pairs at 1.0mm and 1.1mm as well as 0.9mm and compare:

  | Finger width | Gap to neighbouring finger | Worst case still on the finger (of a 0.5mm leg) |
  |---|---|---|
  | 0.9mm (default) | 0.37mm | 0.13mm |
  | 1.0mm | 0.27mm | 0.23mm |
  | 1.1mm | 0.17mm | 0.33mm |
- **Whether the sliders tip.** They are tall (about 32mm) and run on low rails. If they rock when pinched, they need a taller guide.
- **Hold-down play.** The lip leaves about 0.2mm of up-and-down play above the flange. That number depends on the real flange thickness.
- **Wear.** How many LEDs the printed fingers and slot last.

## Rebuild and check

Uses the `cad` tool (text-to-cad, build123d).

```bash
cad run jig/lead-bender/src/lead_bender.py         # build the models
cad run jig/lead-bender/src/check_lead_bender.py   # 19 geometry checks
```

The checks cover: no two jig parts collide with the sliders open or closed, bent legs fit the closed jig with clearance, an LED with straight legs slides in from the open end without hitting anything, the holder stops an LED that is lifted, pushed past its stop or pushed sideways, bent legs pass the gauge, and the hole pattern fits the v3 board's 6.35mm LED grid with 1.8mm pads. Two are deliberate failures (unbent legs must collide) to prove the checks can fail.

They do not cover: anything about how the metal actually bends, print tolerances, or how the jig feels in the hand.

## Earlier version

The first version (two identical jaws on guide pins, LED dropped in from above) is in this branch's history. It was replaced because nothing held the LED down or in line while the jaws closed.
