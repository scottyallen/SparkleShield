"""Geometry checks for the lead-bending jig.

Run:  cad run jig/lead-bender/src/check_lead_bender.py
Exits non-zero on the first failed check.
"""

import itertools
import math

import build123d as bd

import lead_bender as lb

GRID = 6.35  # LED spacing on the v3 board, both directions (pcb/v3/APA106_uno_shield.brd)
PAD_D = 1.8  # pad diameter the new footprint is expected to use
TOL = 1e-4  # mm^3, below this two solids do not overlap


def shared(a, b):
    """Volume two solids have in common, in mm^3."""
    common = a & b
    if common is None:
        return 0.0
    if isinstance(common, (list, tuple)):
        return sum(part.volume for part in common)
    return common.volume


def check(name, ok, detail):
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {detail}")
    if not ok:
        raise SystemExit(1)


def main():
    jaw_a = lb.jaw_working()
    jaw_b = bd.Rot(0, 0, 180) * lb.jaw_working()
    jaws = (jaw_a, jaw_b)
    tool_jog = lb.JOG + lb.OVERBEND
    formed = [lb.formed_leg(i, tool_jog) for i in range(4)]
    straight = [lb.straight_leg(i) for i in range(4)]

    overlap = shared(jaw_a, jaw_b)
    check("closed jaws do not collide", overlap < TOL, f"{overlap:.5f} mm^3 shared")

    worst = max(shared(jaw, leg) for jaw in jaws for leg in formed)
    check("formed legs fit the closed jaws", worst < TOL, f"worst overlap {worst:.5f} mm^3")

    worst = max(shared(jaw, lb.led_body()) for jaw in jaws)
    check("LED body fits the closed well", worst < TOL, f"worst overlap {worst:.5f} mm^3")

    # Planted fault: unbent legs must NOT fit the closed jaws, or the check above proves nothing.
    planted = sum(shared(jaw, leg) for jaw in jaws for leg in straight)
    check("unbent legs collide with closed jaws", planted > 0.5, f"{planted:.2f} mm^3 shared")

    gap = min(jaw.distance_to(leg) for jaw in jaws for leg in formed)
    want = lb.LEG_CLEAR / 2
    check("clearance around a formed leg", gap >= want - 1e-3, f"{gap:.3f} mm, want {want:.3f} mm")

    open_a = bd.Pos(0, lb.OPEN_GAP / 2, 0) * jaw_a
    open_b = bd.Pos(0, -lb.OPEN_GAP / 2, 0) * jaw_b
    loading = [*straight, lb.led_body()]
    worst = max(shared(jaw, part) for jaw in (open_a, open_b) for part in loading)
    check("LED with straight legs drops into the open jaws", worst < TOL, f"worst overlap {worst:.5f} mm^3")

    loaded = bd.Compound(children=[*straight, lb.led_body()])
    for lift in (2.0, 5.0, 10.0, 15.0):
        worst = max(shared(jaw, bd.Pos(0, 0, lift) * loaded) for jaw in (open_a, open_b))
        check(f"LED drops in from above, {lift:.0f} mm up", worst < TOL, f"worst overlap {worst:.5f} mm^3")

    # The jaws must actually hold the LED: these moves have to run it into something.
    for name, move in (("0.3 mm along the row", (0.3, 0, 0)), ("0.3 mm the other way", (-0.3, 0, 0))):
        hit = sum(shared(jaw, bd.Pos(*move) * loaded) for jaw in (open_a, open_b))
        check(f"open jaws stop an LED shifted {name}", hit > 1e-3, f"{hit:.3f} mm^3 shared")
    hit = sum(shared(jaw, bd.Pos(0, 0, 0.3) * lb.led_body()) for jaw in jaws)
    check("closed jaws stop an LED lifted 0.3 mm", hit > 1e-3, f"{hit:.3f} mm^3 shared")

    # The roof must push a lifted LED down early: by the time the fingers
    # first touch the legs (jaws about 3.2 mm apart) an LED sitting 1 mm high
    # already runs into it, while one sitting at the right height does not.
    part_a = bd.Pos(0, 1.6, 0) * jaw_a
    part_b = bd.Pos(0, -1.6, 0) * jaw_b
    seated = sum(shared(jaw, lb.led_body()) for jaw in (part_a, part_b))
    check("seated LED clears the jaws when the fingers first touch", seated < TOL, f"{seated:.5f} mm^3 shared")
    hit = sum(shared(jaw, bd.Pos(0, 0, 1.0) * lb.led_body()) for jaw in (part_a, part_b))
    check("roof catches an LED 1 mm high when the fingers first touch", hit > 1e-3, f"{hit:.3f} mm^3 shared")

    standoff = lb.STRAIGHT + lb.JOG_LEN
    check("LED height above the board", standoff <= 3.0, f"{standoff:.1f} mm")

    room = min(jaw.distance_to(leg) for jaw in (open_a, open_b) for leg in straight)
    check("room around straight legs when open", room >= 0.5, f"{room:.2f} mm")

    plate = bd.Pos(0, 0, -8) * lb.gauge_plate()
    nominal = [lb.formed_leg(i, lb.JOG) for i in range(4)]
    worst = max(shared(plate, leg) for leg in nominal)
    check("correctly bent legs pass the gauge", worst < TOL, f"worst overlap {worst:.5f} mm^3")
    planted = sum(shared(plate, leg) for leg in straight)
    check("unbent legs are stopped by the gauge", planted > 0.5, f"{planted:.2f} mm^3 shared")

    holes = lb.gauge_holes()
    inside = min(math.dist(p, q) for p, q in itertools.combinations(holes, 2))
    check("hole spacing within one LED", inside >= 2.54 - 1e-6, f"{inside:.3f} mm centre to centre")

    neighbours = [(dx * GRID, dy * GRID) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]
    between = min(
        math.dist(p, (q[0] + ox, q[1] + oy)) for p in holes for q in holes for ox, oy in neighbours
    ) - PAD_D
    check(f"gap between pads of neighbouring LEDs on the {GRID} mm grid", between >= 1.0, f"{between:.2f} mm")

    print("all checks passed")


if __name__ == "__main__":
    main()
