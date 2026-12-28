"""Jig that bends the four legs of a 5mm through-hole addressable LED
(WS2812D-F5 / APA106) into a zigzag, so the pads on the board can sit 2.54mm apart.

Three printed parts, plus two M3 screws:
  holder  a fixed plate the LED slides into sideways. A lip over the LED's
          flange stops it lifting, and a slot grips the top of the legs.
  slider  print two, they are the same part. They slide toward each other
          under the holder and their fingers push alternate legs apart.
  tray    the base: rails the sliders run on, a stop that centres them, and
          the post the holder screws to.

Working coordinates (used by everything except the print-oriented models):
  X  along the row of legs; the LED slides in from the -X end
  Y  the direction the sliders move in
  Z  up; z=0 is the top of the holder plate, where the LED's flange rests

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

# --- the bend -----------------------------------------------------------------
# The straight part is also the thickness of the holder plate under the LED.
STRAIGHT = model.param("straight_below_body", 1.0, min=0.6, max=5, unit="mm")
JOG = model.param("jog_each_side", 1.27, min=0.5, max=2.5, unit="mm")
OVERBEND = model.param("overbend", 0.3, min=0, max=1.0, unit="mm")
JOG_LEN = model.param("jog_slope_length", 1.6, min=1.0, max=5, unit="mm")

# --- the tool -----------------------------------------------------------------
LEG_CLEAR = model.param("leg_clearance", 0.1, min=0, max=0.4, unit="mm")
SLOT_CLEAR = model.param("holder_slot_clearance", 0.2, min=0.05, max=0.5, unit="mm")
LAND_W = model.param("land_width", 0.9, min=0.6, max=1.2, unit="mm")
FORM_H = model.param("form_height", 10.0, min=6, max=20, unit="mm")
SCREW_D = model.param("screw_diameter", 3.0, min=2, max=5, unit="mm")
GAUGE_HOLE = model.param("gauge_hole_diameter", 1.1, min=0.8, max=1.6, unit="mm")

OPEN_GAP = 4.5  # how far apart the sliders sit when loading

SLIDER_X = 13.0  # half-width
SLIDER_D = 14.0  # depth, in Y
UNDER_PLATE = 0.15  # air between the holder plate and the top of a slider
RUN_CLEAR = 0.2  # play between a slider and the rails / stop

RAIL_X = (8.0, 12.0)  # each rail's span in |x|
RAIL_H = 3.0
STOP_T = 3.0  # thickness of the centre stop, in Y
FLOOR_T = 3.0
FLOOR_Z = -(LEG_LEN + 2.0 + RAIL_H)  # top of the tray floor
TRAY_Y = 12.0  # half-length; the sliders overhang it so they can be pinched

POST_X = (SLIDER_X + 1.0, SLIDER_X + 11.0)
HOLDER_X0 = -7.0  # the open end the LED slides in from
HOLDER_Y = 8.0
HOLDER_TOP = 5.0  # height of the rails above the plate
SCREW_X = (POST_X[0] + POST_X[1]) / 2
SCREW_Y = 5.0

GAP = LEG_T + LEG_CLEAR  # width of the channel a leg ends up in
LEG_XS = tuple((i - 1.5) * LEG_PITCH for i in range(4))  # legs 1..4
WINDOW_X = 1.5 * LEG_PITCH + LAND_W / 2 + 0.4  # half-width of the pocket
SLOT_END = 1.5 * LEG_PITCH + LEG_T / 2 + 0.05  # the leading leg stops here
FLANGE_WALL = FLANGE_D / 2 + 0.1
BODY_WALL = BODY_D / 2 + 0.2
LIP_Z = FLANGE_T + 0.1  # underside of the lip that holds the flange down
SLIDER_TOP = -STRAIGHT - UNDER_PLATE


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


def slider_working():
    """One slider in working coordinates (the +Y one, closed, face at y=0)."""
    tool_jog = JOG + OVERBEND
    back = tool_jog + GAP / 2 + 1.0  # a Y inside the solid, behind the pocket floor

    body = _box(-SLIDER_X, SLIDER_X, 0, SLIDER_D, FLOOR_Z, 0)

    # Pocket: room for the legs this slider does NOT push, and for the other slider's lands.
    floor = offset_path(leg_path(+1, tool_jog, -FORM_H), GAP / 2)
    pocket = [(0.0, 0.0), *floor, (0.0, -FORM_H)]
    body -= _prism(pocket, -WINDOW_X, WINDOW_X)

    # Relief under the forming zone so the rest of each leg hangs free.
    body -= _box(-WINDOW_X - 1, WINDOW_X + 1, 0, back + 1.0, FLOOR_Z, -FORM_H)

    # Lands: the fingers that push this slider's legs across to the -Y side.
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

    # Everything above this height belongs to the holder plate.
    body -= _box(-SLIDER_X - 1, SLIDER_X + 1, -5, SLIDER_D + 1, SLIDER_TOP, 5)

    # Grooves that ride on the tray's rails, and the notch that meets the centre stop.
    for sign in (-1, 1):
        x0, x1 = sorted((sign * (RAIL_X[0] - RUN_CLEAR), sign * (RAIL_X[1] + RUN_CLEAR)))
        body -= _box(x0, x1, -1, SLIDER_D + 1, FLOOR_Z - 1, FLOOR_Z + RAIL_H + RUN_CLEAR)
    body -= _box(-SLIDER_X - 1, SLIDER_X + 1, -5, STOP_T / 2, FLOOR_Z - 1, FLOOR_Z + RAIL_H + RUN_CLEAR)

    return body


def holder_working():
    """The fixed plate that holds the LED, in working coordinates."""
    x1 = POST_X[1]
    plate = _box(HOLDER_X0, x1, -HOLDER_Y, HOLDER_Y, -STRAIGHT, HOLDER_TOP)

    # Channel the LED slides along: wide at the bottom for the flange, narrower
    # above it so the lip keeps the flange down. The lip's underside slopes at
    # 45 degrees so it prints without support.
    step = FLANGE_WALL - BODY_WALL
    channel = [
        (-FLANGE_WALL, 0.0),
        (FLANGE_WALL, 0.0),
        (FLANGE_WALL, LIP_Z),
        (BODY_WALL, LIP_Z + step),
        (BODY_WALL, HOLDER_TOP + 1),
        (-BODY_WALL, HOLDER_TOP + 1),
        (-BODY_WALL, LIP_Z + step),
        (-FLANGE_WALL, LIP_Z),
    ]
    plate -= _prism(channel, HOLDER_X0 - 1, FLANGE_D / 2 + 0.4)

    # Slot for the legs. The leading leg runs into its end, which sets where
    # the LED sits along the row. It is wider at the mouth so legs find it.
    slot = LEG_T + SLOT_CLEAR
    plate -= _box(HOLDER_X0 - 1, SLOT_END, -slot / 2, slot / 2, -STRAIGHT - 1, 0.01)
    plate -= _box(HOLDER_X0 - 1, HOLDER_X0 + 2.5, -slot, slot, -STRAIGHT - 1, 0.01)

    for sign in (-1, 1):
        hole = bd.Cylinder((SCREW_D + 0.4) / 2, HOLDER_TOP + STRAIGHT + 2)
        plate -= bd.Pos(SCREW_X, sign * SCREW_Y, (HOLDER_TOP - STRAIGHT) / 2) * hole
    return plate


def tray_working():
    """The base, in working coordinates."""
    x0, x1 = -SLIDER_X - 0.5, POST_X[1]
    tray = _box(x0, x1, -TRAY_Y, TRAY_Y, FLOOR_Z - FLOOR_T, FLOOR_Z)
    for sign in (-1, 1):
        a, b = sorted((sign * RAIL_X[0], sign * RAIL_X[1]))
        tray += _box(a, b, -TRAY_Y, TRAY_Y, FLOOR_Z, FLOOR_Z + RAIL_H)
    # Centre stop: both sliders close against it, so the bend is centred on the LED.
    tray += _box(x0, POST_X[0], -STOP_T / 2, STOP_T / 2, FLOOR_Z, FLOOR_Z + RAIL_H)
    # Post the holder screws to.
    post = _box(POST_X[0], POST_X[1], -HOLDER_Y, HOLDER_Y, FLOOR_Z, -STRAIGHT)
    for sign in (-1, 1):
        pilot = bd.Cylinder((SCREW_D - 0.3) / 2, 12)
        post -= bd.Pos(SCREW_X, sign * SCREW_Y, -STRAIGHT - 6 + 0.01) * pilot
    return tray + post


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
    barrel = bd.Pos(0, 0, FLANGE_T + 2.6) * bd.Cylinder(BODY_D / 2, 5.2)
    dome = bd.Pos(0, 0, FLANGE_T + 5.2) * bd.Sphere(BODY_D / 2)
    return flange + barrel + dome


def gauge_holes():
    """(x, y) of the four board holes for the zigzag, relative to the LED centre."""
    return tuple((x, leg_side(i) * JOG) for i, x in enumerate(LEG_XS))


def gauge_plate():
    plate = bd.Pos(0, 0, 1.2) * bd.Box(16, 12, 2.4)
    for x, y in gauge_holes():
        plate -= bd.Pos(x, y, 1.2) * bd.Cylinder(GAUGE_HOLE / 2, 4)
    return plate


def sliders(opening):
    """Both sliders, `opening` mm apart. The second is the first turned half a turn."""
    a = bd.Pos(0, opening / 2, 0) * slider_working()
    b = bd.Pos(0, -opening / 2, 0) * (bd.Rot(0, 0, 180) * slider_working())
    return a, b


def _jig(opening, legs):
    a, b = sliders(opening)
    a.label, a.color = "slider_a", "#d98b2b"
    b.label, b.color = "slider_b", "#3f7fbf"
    holder_part = holder_working()
    holder_part.label, holder_part.color = "holder", "#5a9a6a"
    tray_part = tray_working()
    tray_part.label, tray_part.color = "tray", "#8a8d92"
    led = led_body()
    led.label, led.color = "led", "#e8eef2"
    parts = [tray_part, a, b, holder_part, led]
    for index, leg in enumerate(legs):
        leg.label, leg.color = f"leg_{index + 1}", "#b0b4b8"
        parts.append(leg)
    return parts


@model
def slider():
    """One slider, lying on its back with the working face up: print it this way, twice."""
    part = bd.Pos(0, 0, SLIDER_D) * (bd.Rot(-90, 0, 0) * slider_working())
    part.label = "slider"
    part.color = "#d98b2b"
    return part


@model
def holder():
    """The holder plate, flat side down: print it this way."""
    part = bd.Pos(0, 0, STRAIGHT) * holder_working()
    part.label = "holder"
    part.color = "#5a9a6a"
    return part


@model
def tray():
    """The base, floor down: print it this way."""
    part = bd.Pos(0, 0, -(FLOOR_Z - FLOOR_T)) * tray_working()
    part.label = "tray"
    part.color = "#8a8d92"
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
    """Sliders closed on an LED whose legs follow the tool exactly."""
    legs = [formed_leg(i, JOG + OVERBEND) for i in range(4)]
    return bd.Compound(label="jig_closed", children=_jig(0.0, legs))


@model
def jig_open():
    """Sliders apart for loading, with a straight-legged LED slid into the holder."""
    legs = [straight_leg(i) for i in range(4)]
    return bd.Compound(label="jig_open", children=_jig(OPEN_GAP, legs))


if __name__ == "__main__":
    slider()
    holder()
    tray()
    gauge()
    jig_closed()
    jig_open()
