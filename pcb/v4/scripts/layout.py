"""Shared layout constants for the Sparkle Shield v4 generators.

Variants (picked with the environment variable SS_VARIANT, default "v4"):
  v4       the base board, written to pcb/v4
  v4-long  the same board 10.5 mm longer at the D0 (low-y) end, with the whole
           LED grid moved 10.5 mm that way so nothing on the back sits over the
           Uno's USB-B socket or barrel jack. Written to pcb/v4-long.

GRID_SHIFT moves the LED grid (and everything that hangs off it: top/bottom
margin parts, return runs, DI/SJ2) toward the D0 end, i.e. toward -y on the
board. BOARD_EXT extends the outline by the same amount at that end. The
Arduino headers, JP1 and the board's USB end never move, so the shield still
plugs into the same Uno sockets.
"""
import os

# 100nF decoupling caps (all on the back), base v4:
#   C1-C6   top end of columns 2-7
#   C7      right edge strip beside the analog header
#   C9      right strip below the 10uF cap
#   C10,C11,C8  left edge strip below the digital header
#           (v4-long: C10 there, C11 in the left strip above the header, C8 top
#           right beside column 7, so nothing sits in the new USB-end strip)
#   C12     top right corner
#   C13-C14 left edge strip beside column 1 (top and middle)
# None sit on the USB end margin, which carries the main VCC feed and lies over
# the Uno's USB-B socket and barrel jack.
# C15 is the 10uF bulk cap in the right strip below the power header.
NUM_SMALL_CAPS = 14

HERE = os.path.dirname(os.path.abspath(__file__))
VARIANTS = {
    'v4': dict(dir='v4', shift=0.0, ext=0.0, label='v4'),
    'v4-long': dict(dir='v4-long', shift=10.5, ext=10.5, label='v4 long'),
}
NAME = os.environ.get('SS_VARIANT', 'v4')
if NAME not in VARIANTS:
    raise SystemExit('unknown SS_VARIANT %r (want one of %s)' % (NAME, ', '.join(VARIANTS)))
VARIANT = VARIANTS[NAME]
GRID_SHIFT = VARIANT['shift']
BOARD_EXT = VARIANT['ext']
LABEL = VARIANT['label']
LONG = GRID_SHIFT > 0
PROJ = os.path.abspath(os.path.join(HERE, '..', '..', VARIANT['dir']))

# Uno parts the back of the shield must stay clear of, in board-relative mm
# (x right, y down from the base v4 board's top-left corner), from the Uno
# STEP placed under the shield (an Arduino Uno R3 3D model, not in this repository).
USB_KEEPOUT = (10.36, 60.44, 22.66, 76.19)       # USB-B shell, 11.0 mm tall
JACK_KEEPOUT = (41.905, 57.763, 51.205, 71.963)  # barrel jack, 10.7 mm tall
KEEPOUT_MARGIN = 1.0

# Arduino header plastic. The headers go on last with their insulator flat
# against the BACK of the shield, the same side as every LED and capacitor, so
# each of the four header pieces (8, 10, 6 and 8 pins) puts a 2.54 mm wide
# block of plastic on the back, running half a pitch past its end pins.
# (XFCN PZ254V-21-40-A60-1500: the insulator is about 2.5 mm wide; 2.54 is
# what the 3D model and these checks use.)
HEADER_PITCH = 2.54
HEADER_PLASTIC_W = 2.54
# Minimum plan-view gap from that plastic, checked by verify.py: a capacitor's
# pads and body need room for a hand-soldered 1206 fillet; the LED pads of the
# two outer columns cannot move (v3 grid) and sit about 0.25 mm away.
CAP_PLASTIC_MIN = 0.5
LED_PLASTIC_MIN = 0.2
# The edge strips beside the headers are 2.54 mm (board edge to plastic). With
# 0.3 mm copper-to-edge (0.35 mm once KiCad counts the 0.1 mm edge line) and
# 0.5 mm to the plastic, that leaves 1.69 mm, too little for the stock 1.8 mm
# wide 1206 hand-solder pad. The three caps there use the same pad narrowed to
# 1.6 mm (the 1206 body width); pad length, and so the solder fillet at each
# end, is unchanged.
NARROW_CAPS = ('C7', 'C13', 'C14')

# LED cutout, in the LED footprint's own frame (x along the legs, which leave
# the body's two short sides). Datasheet body 3.2 x 2.8 mm +-0.1 mm. JLCPCB
# routes non-plated slots to +-0.2 mm on size with a 1.0 mm minimum bit (so no
# inside corner tighter than 0.5 mm radius) and does not make rectangular slots
# without rounded corners (capabilities page, read 2026-12-28). The stock
# 3.4 x 3.0 mm cutout leaves 0.1 mm per side, so a 3.3 x 2.9 mm body does not
# fit a slot made 0.2 mm under size. This one is 3.64 x 3.40 mm: that body
# still fits a slot 0.2 mm under size with 0.07 mm per side to spare along the
# legs and 0.15 mm across them, where a sideways shift would push the legs off
# their pads. It is the largest cutout that keeps 0.3 mm copper to cutout and
# still leaves room for the front GND pour between a column-return trace and
# the next column (3.70 x 3.50 mm, with 0.2 mm per side along and across, only
# routes with 0.2 or 0.25 mm copper to cutout).
LED_CUT_HX, LED_CUT_HY = 1.82, 1.70     # half sizes between the straight edges
LED_RELIEF_R = 0.55                     # corner reliefs: >= the 0.5 mm bit radius
LED_RELIEF_TILT = 32.0                  # deg from +-y toward +-x, see gen_footprints.cutout
LED_BODY = (1.6, 1.4)                   # nominal half sizes
LED_BODY_TOL = 0.05                     # per side (+-0.1 mm on size)
SLOT_TOL = 0.1                          # per side (+-0.2 mm on size)
# verify.py fails below these nominal clearances to the body, per side.
LED_CUT_MIN_X, LED_CUT_MIN_Y = 0.2, 0.28

# Project copper rules (tighter than JLCPCB's minimums). gen_project.py writes
# them into the board setup and restates them as custom DRC rules, gen_pcb.py
# uses them for the pours and the front return channels.
MIN_CLEARANCE = 0.2         # track/pad/via spacing
POUR_CLEARANCE = 0.25       # pour to other-net copper
COPPER_EDGE = 0.3           # copper to the board edge and the LED cutouts
MIN_TRACK = 0.2
MIN_DRILL = 0.3
MIN_VIA_ANNULAR = 0.13
MIN_HOLE_CLEARANCE = 0.25
MIN_HOLE_TO_HOLE = 0.25
CAP_NARROW_W = 1.6
CAP_NARROW_FP = 'C_1206_3216Metric_Pad1.33x1.60mm_HandSolder'

# Silkscreen text: JLCPCB says characters under 1.0 mm high or 0.15 mm stroke
# are unidentifiable (capabilities page, read 2026-12-28), so every silkscreen
# text is at least this size, which the JLCPCB rules in the DRC rule file check.
SILK_H = 1.0
SILK_W = 0.15
# Header pin labels sit at the v3 positions, one per pin at 2.54 mm pitch; at
# full 1.0 mm character width "13" and "GND" (and "3v" and "RST") come within
# 0.32 mm and read as one word, so those labels use narrower characters. JLCPCB
# gives minimums for height and stroke only.
PIN_LABEL_CHAR_W = 0.8
