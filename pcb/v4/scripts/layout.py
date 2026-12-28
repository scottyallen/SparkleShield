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
