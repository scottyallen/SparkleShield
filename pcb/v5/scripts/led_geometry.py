"""Numbers that define the bent WS2812D-F5 and its footprint. One copy, read by
the 3D model script and the footprint generator.

LED dimensions are from the Worldsemi WS2812D-F5 datasheet (V2.0, 2021-09-10),
"Mechanical Dimensions & PIN Configuration". The bend is the one the jig in
jig/lead-bender makes. Nothing here has been measured on a real part.
"""

# --- the LED, from the datasheet ---------------------------------------------
BODY_D = 5.0  # +/-0.2
FLANGE_D = 5.8  # +/-0.2
FLANGE_T = 1.0
BODY_H = 8.7  # +/-0.1, underside of the flange to the top of the dome
LEG_T = 0.5  # leg cross-section (0.6 wide for a short way below the body)
LEG_SPAN = 3.80  # +/-0.05, pin 1 to pin 4, so the pitch is 1.267
# The flange has a flat next to pin 1.
PINS = {1: "DOUT", 2: "VDD", 3: "GND", 4: "DIN"}
# Pin 2 is the longest leg (25.9), pin 3 is 1.6 shorter, pins 1 and 4 a further 1.1 shorter.

# --- the bend, from the jig ---------------------------------------------------
LEG_PITCH = 1.27  # the jig and the footprint use 1.27; the datasheet's 1.267 is 0.01 mm off at the outer legs
STRAIGHT = 1.0  # leg left straight below the body
JOG_LEN = 1.6  # height of the sloped part
JOG = 1.27  # how far each leg ends up from the centre line
STANDOFF = STRAIGHT + JOG_LEN  # underside of the flange above the board

# --- the footprint ------------------------------------------------------------
DRILL = 1.0
PAD_D = 1.8
BOARD_T = 1.6
LEG_BELOW = 1.5  # leg left sticking out under the board after trimming, for the 3D model


def pad_positions():
    """{pin: (x, y)} in KiCad footprint coordinates (y points down the screen).

    Seen from the top with the flange's flat (pin 1) on the left, pins 1 and 3
    go up the screen and pins 2 and 4 go down. The jig always produces this
    hand, whichever way round the LED is loaded.
    """
    out = {}
    for pin in (1, 2, 3, 4):
        x = (pin - 2.5) * LEG_PITCH
        y = -JOG if pin % 2 == 1 else JOG
        out[pin] = (round(x, 4), round(y, 4))
    return out
