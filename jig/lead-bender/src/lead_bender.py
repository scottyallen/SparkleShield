"""Squeeze die that bends the four legs of a 5mm through-hole addressable LED
(WS2812D-F5 / APA106) into a zigzag, so the pads on the board can sit 2.54mm apart.

Each jaw also carries half of a well with a lip that holds the LED down by its
flange, a groove that grips the top of the legs, a roof over the dome, and a guide wall that lines
the LED up while the jaws are open.

Print two copies of `jaw`. They are the same part: the second one is the first
turned half a turn, and the lands of each fit the pocket of the other.

Working coordinates (used by everything except the print-oriented models):
  X  along the row of legs
  Y  the direction the jaws close in (this jaw is the +Y one, its face is at y=0)
  Z  up; z=0 is the top of the jaws, where the LED's flange rests

Run:    cad run jig/lead-bender/src/lead_bender.py
Check:  cad run jig/lead-bender/src/check_lead_bender.py
"""

import math

import build123d as bd
from cad import model

# --- the LED (datasheet numbers, NOT yet measured on a real part) -------------
LEG_T = model.param("leg_thickness", 0.5, min=0.3, max=0.8, unit="mm")
LEG_PITCH = model.param("leg_pitch", 1.27, min=1.0, max=2.54, unit="mm")
LEG_LEN = model.param("leg_length", 28.0, min=10, max=40, unit="mm")
FLANGE_D = model.param("flange_diameter", 5.8, min=4, max=10, unit="mm")
FLANGE_T = model.param("flange_thickness", 1.0, min=0.5, max=2, unit="mm")
BODY_D = model.param("body_diameter", 5.0, min=3, max=10, unit="mm")
BODY_H = model.param("body_height", 8.7, min=5, max=15, unit="mm")  # flange underside to top of dome

# --- the bend -----------------------------------------------------------------
STRAIGHT = model.param("straight_below_body", 1.0, min=0.5, max=5, unit="mm")
JOG = model.param("jog_each_side", 1.27, min=0.5, max=2.5, unit="mm")
OVERBEND = model.param("overbend", 0.3, min=0, max=1.0, unit="mm")
JOG_LEN = model.param("jog_slope_length", 1.6, min=1.0, max=5, unit="mm")

# --- the tool -----------------------------------------------------------------
LEG_CLEAR = model.param("leg_clearance", 0.1, min=0, max=0.4, unit="mm")
LAND_W = model.param("land_width", 0.9, min=0.6, max=1.2, unit="mm")
FORM_H = model.param("form_height", 10.0, min=6, max=20, unit="mm")
PIN_D = model.param("guide_pin_diameter", 3.0, min=2, max=6, unit="mm")
PIN_PRESS = model.param("pin_press_undersize", 0.1, min=0, max=0.4, unit="mm")
PIN_SLIDE = model.param("pin_slide_oversize", 0.3, min=0.1, max=0.8, unit="mm")
ROOF_GAP = model.param("roof_gap", 0.15, min=0.05, max=0.5, unit="mm")  # air over the dome when closed
GAUGE_HOLE = model.param("gauge_hole_diameter", 1.1, min=0.8, max=1.6, unit="mm")

JAW_W = 40.0  # X
JAW_D = 14.0  # Y
JAW_H = LEG_LEN + 4.0  # Z, tall enough that the legs never reach the bench
PIN_X = 14.0
WELL_WALL = 2.5  # wall thickness either side of the well
WELL_GAP = 0.1  # play between the LED's flange and the well
LIP_GAP = 0.1  # air between the top of the flange and the lip that holds it down
GUIDE_REACH = 4.2  # how far each guide wall sticks out past its jaw's face
GUIDE_H = 3.0  # height of the guide walls
ROOF_T = 2.0  # plastic above the dome
BARREL_TOP = BODY_H - BODY_D / 2  # where the LED's straight side ends and the dome starts
WELL_H = BODY_H + ROOF_GAP + ROOF_T
OPEN_GAP = 6.6  # how far apart the jaws sit when loading

GAP = LEG_T + LEG_CLEAR  # width of the channel a leg ends up in
LEG_XS = tuple((i - 1.5) * LEG_PITCH for i in range(4))  # legs 1..4
WINDOW_X = 1.5 * LEG_PITCH + LAND_W / 2 + 0.4  # half-width of the pocket
GROOVE_X = 1.5 * LEG_PITCH + LEG_T / 2 + 0.1  # half-width of the top groove


def leg_side(index):
    """+1 if leg `index` (0..3) jogs toward +Y, -1 if toward -Y."""
    return 1 if index % 2 == 0 else -1


def leg_path(side, jog, bottom):
    """Centreline of a formed leg in the YZ plane, from the body down."""
    y = side * jog
    return ((0.0, 0.0), (0.0, -STRAIGHT), (y, -STRAIGHT - JOG_LEN), (y, bottom))


def offset_path(points, distance):
    """Offset a polyline sideways with mitred corners.

    Positive distance is to the left of the direction of travel, which for a
    path heading down (-Z) is toward +Y.
    """
    normals = []
    for (y0, z0), (y1, z1) in zip(points, points[1:]):
        length = math.hypot(y1 - y0, z1 - z0)
        normals.append((-(z1 - z0) / length, (y1 - y0) / length))
    out = [(points[0][0] + normals[0][0] * distance, points[0][1] + normals[0][1] * distance)]
    for i in range(1, len(points) - 1):
        (ax, az), (bx, bz) = normals[i - 1], normals[i]
        scale = distance / (1 + ax * bx + az * bz)
        out.append((points[i][0] + (ax + bx) * scale, points[i][1] + (az + bz) * scale))
    out.append((points[-1][0] + normals[-1][0] * distance, points[-1][1] + normals[-1][1] * distance))
    return out


def _prism(yz_points, x_min, x_max):
    """Extrude a YZ polygon from x_min to x_max."""
    face = bd.Plane.YZ * bd.Polygon(*yz_points, align=None)
    return bd.Pos(x_min, 0, 0) * bd.extrude(face, x_max - x_min, dir=(1, 0, 0))


def _box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def jaw_working():
    """One jaw in working coordinates (the +Y jaw, face at y=0)."""
    tool_jog = JOG + OVERBEND
    back = tool_jog + GAP / 2 + 1.0  # a Y inside the solid, behind the pocket floor

    body = _box(-JAW_W / 2, JAW_W / 2, 0, JAW_D, -JAW_H, 0)

    # Groove that grips the straight top part of the legs once the jaws close.
    body -= _box(-GROOVE_X, GROOVE_X, 0, GAP / 2, -STRAIGHT, 0)

    # Pocket: room for the legs this jaw does NOT push, and for the other jaw's lands.
    floor = offset_path(leg_path(+1, tool_jog, -FORM_H), GAP / 2)
    pocket = [(0.0, floor[1][1]), *floor[1:], (0.0, -FORM_H)]
    body -= _prism(pocket, -WINDOW_X, WINDOW_X)

    # Relief under the forming zone so the rest of each leg hangs free.
    body -= _box(-WINDOW_X - 1, WINDOW_X + 1, 0, back + 1.0, -JAW_H, -FORM_H)

    # Lands: the fingers that push this jaw's legs across to the -Y side.
    face = offset_path(leg_path(-1, tool_jog, -FORM_H), GAP / 2)
    land = [*face, (back, -FORM_H), (back, 0.0)]
    for index, x in enumerate(LEG_XS):
        if leg_side(index) == -1:
            x0, x1 = x - LAND_W / 2, x + LAND_W / 2
            # The outermost land runs out to the pocket wall: the slit that
            # would be left between them is too narrow to print.
            if index == 0:
                x0 = -WINDOW_X
            if index == len(LEG_XS) - 1:
                x1 = WINDOW_X
            body += _prism(land, x0, x1)

    # Half of a round cavity for the LED. Up to the top of the flange it is
    # flange-sized; above that it narrows to the LED's body, and that step is
    # a lip over the flange. The cavity is a plain cylinder closed by a flat
    # roof just above the top of the dome, so the LED is held down by its dome
    # as well as by its flange. As the jaws close, the roof's edge rides up the
    # dome and pushes a lifted LED back down, well before the lip gets there.
    inner = FLANGE_D / 2 + WELL_GAP
    lip_r = BODY_D / 2 + 0.2
    lip_z = FLANGE_T + LIP_GAP
    step = inner - lip_r
    half = inner + WELL_WALL
    well = _box(-half, half, 0, JAW_D, 0, WELL_H)
    well -= bd.Pos(0, 0, lip_z / 2) * bd.Cylinder(inner, lip_z + 0.02)
    well -= bd.Pos(0, 0, lip_z + step / 2) * bd.Cone(inner, lip_r, step)
    bore_h = BODY_H + ROOF_GAP - lip_z - step + 0.01
    well -= bd.Pos(0, 0, lip_z + step + bore_h / 2 - 0.01) * bd.Cylinder(lip_r, bore_h)

    # Guide wall: a low straight wall beside the flange that sticks out past
    # this jaw's face. The other jaw has the same wall on the other side, so
    # the LED sits between two walls and lines up with the lands even with the
    # jaws open. Each jaw has a notch to let the other jaw's wall in.
    well += _box(inner, half, -GUIDE_REACH, 0, 0, GUIDE_H)
    well -= _box(-half - 1, -inner + 1.1, -0.01, GUIDE_REACH + 0.15, -0.01, GUIDE_H + 0.15)
    body += well

    # Guide pins: one pressed in, one sliding. The mating jaw is this one turned
    # half a turn, so its pressed pin lands in this jaw's sliding hole.
    for x, diameter in ((-PIN_X, PIN_D - PIN_PRESS), (PIN_X, PIN_D + PIN_SLIDE)):
        hole = bd.Rot(90, 0, 0) * bd.Cylinder(diameter / 2, JAW_D + 2)
        body -= bd.Pos(x, JAW_D / 2, -JAW_H / 2) * hole

    return body


def formed_leg(index, jog, length=None):
    """A leg bent to `jog`, as a solid, in working coordinates."""
    path = leg_path(leg_side(index), jog, -(length or LEG_LEN))
    outline = offset_path(path, LEG_T / 2) + offset_path(path, -LEG_T / 2)[::-1]
    return _prism(outline, LEG_XS[index] - LEG_T / 2, LEG_XS[index] + LEG_T / 2)


def straight_leg(index):
    return _box(LEG_XS[index] - LEG_T / 2, LEG_XS[index] + LEG_T / 2, -LEG_T / 2, LEG_T / 2, -LEG_LEN, 0)


def led_body():
    """Rough LED body: flange plus dome, sitting on z=0."""
    flange = bd.Pos(0, 0, FLANGE_T / 2) * bd.Cylinder(FLANGE_D / 2, FLANGE_T)
    barrel_h = BARREL_TOP - FLANGE_T
    barrel = bd.Pos(0, 0, FLANGE_T + barrel_h / 2) * bd.Cylinder(BODY_D / 2, barrel_h)
    dome = bd.Pos(0, 0, BARREL_TOP) * bd.Sphere(BODY_D / 2)
    return flange + barrel + dome


def gauge_holes():
    """(x, y) of the four board holes for the zigzag, relative to the LED centre."""
    return tuple((x, leg_side(i) * JOG) for i, x in enumerate(LEG_XS))


def gauge_plate():
    plate = bd.Pos(0, 0, 1.2) * bd.Box(16, 12, 2.4)
    for x, y in gauge_holes():
        plate -= bd.Pos(x, y, 1.2) * bd.Cylinder(GAUGE_HOLE / 2, 4)
    return plate


def _other(shape):
    """The mating jaw: the same part turned half a turn about Z."""
    return bd.Rot(0, 0, 180) * shape


def _pair(opening):
    a = bd.Pos(0, opening / 2, 0) * jaw_working()
    b = bd.Pos(0, -opening / 2, 0) * _other(jaw_working())
    a.label, a.color = "jaw_a", "#d98b2b"
    b.label, b.color = "jaw_b", "#3f7fbf"
    return a, b


def _led(legs):
    """The LED as one group: its body, and its four legs under their own group."""
    body = led_body()
    body.label, body.color = "body", "#e8eef2"
    for index, leg in enumerate(legs):
        leg.label, leg.color = f"leg_{index + 1}", "#b0b4b8"
    # Legs grouped by which way they are bent, then each leg.
    row_a = bd.Compound(label="legs_1_3", children=[legs[0], legs[2]])
    row_b = bd.Compound(label="legs_2_4", children=[legs[1], legs[3]])
    leg_group = bd.Compound(label="legs", children=[row_a, row_b])
    return bd.Compound(label="led", children=[body, leg_group])


@model
def jaw():
    """One jaw, lying on its back with the working face up: print it this way, twice."""
    part = bd.Pos(0, 0, JAW_D) * (bd.Rot(-90, 0, 0) * jaw_working())
    part.label = "jaw"
    part.color = "#d98b2b"
    return part


@model
def gauge():
    """Go/no-go plate: a formed LED must drop into these four holes."""
    part = gauge_plate()
    part.label = "gauge"
    part.color = "#5a9a6a"
    return part


@model
def jig_closed():
    """Both jaws closed on an LED whose legs follow the tool exactly."""
    a, b = _pair(0.0)
    legs = [formed_leg(i, JOG + OVERBEND) for i in range(4)]
    return bd.Compound(label="jig_closed", children=[a, b, _led(legs)])


@model
def jig_open():
    """Jaws apart for loading, with a straight-legged LED dropped in."""
    a, b = _pair(OPEN_GAP)
    legs = [straight_leg(i) for i in range(4)]
    return bd.Compound(label="jig_open", children=[a, b, _led(legs)])


if __name__ == "__main__":
    jaw()
    gauge()
    jig_closed()
    jig_open()
