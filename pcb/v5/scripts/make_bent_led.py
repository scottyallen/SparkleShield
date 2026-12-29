"""3D model of a WS2812D-F5 after its legs have been bent into the zigzag, seated
in the board the way the footprint expects.

Model coordinates are KiCad's for a 3D model: X to the right, Y up the screen
(the opposite of the footprint's Y), Z up from the top face of the board. The
origin is the footprint's origin, the centre of the LED.

Run from pcb/v5:
    cad run scripts/make_bent_led.py
It writes SparkleShield.3dshapes/LED_WS2812D-F5_Zigzag.step.
"""

import math
import os

import build123d as bd
from cad import model

import led_geometry as g

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SparkleShield.3dshapes", "LED_WS2812D-F5_Zigzag.step")


def _leg(pin):
    x, footprint_y = g.pad_positions()[pin]
    y = -footprint_y  # model Y is the footprint's Y turned over
    top = g.STANDOFF
    path = [(0.0, top), (0.0, top - g.STRAIGHT), (y, 0.0), (y, -(g.BOARD_T + g.LEG_BELOW))]
    half = g.LEG_T / 2
    # A constant-thickness strip along the path: offset it half a thickness each way.
    def offset(points, d):
        normals = []
        for (y0, z0), (y1, z1) in zip(points, points[1:]):
            length = math.hypot(y1 - y0, z1 - z0)
            normals.append((-(z1 - z0) / length, (y1 - y0) / length))
        out = [(points[0][0] + normals[0][0] * d, points[0][1] + normals[0][1] * d)]
        for i in range(1, len(points) - 1):
            (ax, az), (bx, bz) = normals[i - 1], normals[i]
            scale = d / (1 + ax * bx + az * bz)
            out.append((points[i][0] + (ax + bx) * scale, points[i][1] + (az + bz) * scale))
        out.append((points[-1][0] + normals[-1][0] * d, points[-1][1] + normals[-1][1] * d))
        return out

    outline = offset(path, half) + offset(path, -half)[::-1]
    face = bd.Plane.YZ * bd.Polygon(*outline, align=None)
    leg = bd.Pos(x - half, 0, 0) * bd.extrude(face, g.LEG_T, dir=(1, 0, 0))
    leg.label = f"pin_{pin}_{g.PINS[pin]}"
    leg.color = "#c9ccd1"
    return leg


def _body():
    base = g.STANDOFF
    barrel_top = base + g.BODY_H - g.BODY_D / 2
    flange = bd.Pos(0, 0, base + g.FLANGE_T / 2) * bd.Cylinder(g.FLANGE_D / 2, g.FLANGE_T)
    # The flat on the flange, next to pin 1 (the -X side), flush with the body.
    flange -= bd.Pos(-g.FLANGE_D / 2 - g.BODY_D / 2, 0, base + g.FLANGE_T / 2) * bd.Box(g.FLANGE_D, g.FLANGE_D + 1, g.FLANGE_T + 1)
    barrel_h = barrel_top - base - g.FLANGE_T
    barrel = bd.Pos(0, 0, base + g.FLANGE_T + barrel_h / 2) * bd.Cylinder(g.BODY_D / 2, barrel_h)
    dome = bd.Pos(0, 0, barrel_top) * bd.Sphere(g.BODY_D / 2)
    body = flange + barrel + dome
    body.label = "body"
    body.color = "#f2f4f7"
    return body


@model
def led_ws2812d_f5_zigzag():
    legs = [_leg(pin) for pin in (1, 2, 3, 4)]
    # Each leg must come through the board at its pad.
    for pin, leg in zip((1, 2, 3, 4), legs):
        x, footprint_y = g.pad_positions()[pin]
        box = leg.bounding_box()
        assert abs((box.min.X + box.max.X) / 2 - x) < 1e-6, pin
        low = leg & (bd.Pos(x, -footprint_y, -g.BOARD_T / 2) * bd.Box(2, 2, g.BOARD_T))
        centre = low.center()
        assert abs(centre.Y + footprint_y) < 0.01, (pin, centre.Y)
    # Grouped the way the part is thought about: the LED, then its body and its
    # legs, then the legs by which way they are bent, then each leg.
    row_a = bd.Compound(label="legs_pins_1_3", children=[legs[0], legs[2]])
    row_b = bd.Compound(label="legs_pins_2_4", children=[legs[1], legs[3]])
    leg_group = bd.Compound(label="legs", children=[row_a, row_b])
    return bd.Compound(label="LED_WS2812D-F5_Zigzag", children=[_body(), leg_group])


if __name__ == "__main__":
    handle = led_ws2812d_f5_zigzag()
    handle.export(OUT)
