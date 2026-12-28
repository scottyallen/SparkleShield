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
    closed = lb.sliders(0.0)
    opened = lb.sliders(lb.OPEN_GAP)
    holder = lb.holder_working()
    tray = lb.tray_working()
    fixed = {"holder": holder, "tray": tray}
    tool_jog = lb.JOG + lb.OVERBEND
    formed = [lb.formed_leg(i, tool_jog) for i in range(4)]
    straight = [lb.straight_leg(i) for i in range(4)]
    led = lb.led_body()

    for label, pair in (("closed", closed), ("open", opened)):
        parts = {"slider_a": pair[0], "slider_b": pair[1], **fixed}
        worst = max(shared(parts[m], parts[n]) for m, n in itertools.combinations(parts, 2))
        check(f"jig parts do not collide, sliders {label}", worst < TOL, f"worst overlap {worst:.5f} mm^3")

    tool = [*closed, holder, tray]
    worst = max(shared(part, leg) for part in tool for leg in formed)
    check("formed legs fit the closed jig", worst < TOL, f"worst overlap {worst:.5f} mm^3")

    # Planted fault: unbent legs must NOT fit the closed sliders, or the check above proves nothing.
    planted = sum(shared(part, leg) for part in closed for leg in straight)
    check("unbent legs collide with closed sliders", planted > 0.5, f"{planted:.2f} mm^3 shared")

    gap = min(part.distance_to(leg) for part in closed for leg in formed)
    want = lb.LEG_CLEAR / 2
    check("clearance around a formed leg", gap >= want - 1e-3, f"{gap:.3f} mm, want {want:.3f} mm")

    loaded = bd.Compound(children=[*straight, led])
    loading = [*opened, holder, tray]
    for slide in (0.0, -2.0, -5.0, -9.0, -14.0):
        moved = bd.Pos(slide, 0, 0) * loaded
        worst = max(shared(part, moved) for part in loading)
        check(f"LED slides in freely, {-slide:.0f} mm from home", worst < TOL, f"worst overlap {worst:.5f} mm^3")

    room = min(part.distance_to(leg) for part in opened for leg in straight)
    check("room around straight legs when open", room >= 0.5, f"{room:.2f} mm")

    # The holder must actually hold: lifted, pushed past home, or pushed sideways, the LED hits it.
    for name, move in (("lifted 0.3 mm", (0, 0, 0.3)), ("pushed 0.3 mm past home", (0.3, 0, 0)), ("pushed 0.5 mm sideways", (0, 0.5, 0))):
        hit = shared(holder, bd.Pos(*move) * loaded)
        check(f"holder stops an LED {name}", hit > 1e-3, f"{hit:.3f} mm^3 shared")

    standoff = lb.STRAIGHT + lb.JOG_LEN
    check("LED height above the board", standoff <= 3.0, f"{standoff:.1f} mm")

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
