"""Shared layout constants for the Sparkle Shield v5 generators.

v5 is v3 remade with the WS2812D-F5 (5 mm through-hole, legs bent into a
zigzag, see led_geometry.py). There is one variant, written to pcb/v5. The LED
numbers live in led_geometry.py; this file holds the board-level ones.

Coordinates are board-relative in mm, x right and y down from the board's
top-left corner. v3 (Eagle, origin bottom-left, y up) maps as
  x = eagle_x,  y = 69.85 - eagle_y.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, '..'))
V3_BRD = os.path.abspath(os.path.join(HERE, '..', '..', 'v3', 'APA106_uno_shield.brd'))
LABEL = 'v5'

W, H = 55.88, 69.85           # v3 board outline
CORNER_R = 2.54
X0, Y0 = 100.0, 50.0          # page position of the board's top-left corner

# Every LED is turned so its legs line up along the column (as v3) with pin 4
# (DIN) at the top end and pin 1 (DOUT) at the bottom end, i.e. facing the
# previous and the next LED in the chain. The footprint has pin 1 at -x and
# pin 4 at +x, and KiCad's 90 deg turns +x to point up the screen. That is the
# APA106 (pin 1 DIN at -x, v3 rotation R270) turned half a turn.
LED_ROT = 90

# Uno parts under the shield, board-relative mm, from the Uno STEP placed under
# the shield (Arduino Uno R3 3D model, not in this repository; same figures as v4).
USB_KEEPOUT = (10.36, 60.44, 22.66, 76.19)       # USB-B shell, 11.0 mm tall
JACK_KEEPOUT = (41.905, 57.763, 51.205, 71.963)  # barrel jack, 10.7 mm tall
# Stack height. With ordinary headers (one 2.54 mm insulator) the shield's
# underside sits 11.04 mm above the Uno PCB's top (8.5 mm socket + 2.54 mm
# plastic, pcb/v4/README.md). v5 uses v4's tall header (XFCN
# PZ254V-21-40-A60-1500, 6.0 mm double insulator), which lifts it 3.46 mm more.
STACK_GAP_STD = 11.04
TALL_HEADER_LIFT = 6.0 - 2.54
STACK_GAP = round(STACK_GAP_STD + TALL_HEADER_LIFT, 3)   # 14.5
USB_H = 11.0
JACK_H = 10.7

# Arduino header plastic: the male headers go in from the back with the
# insulator flat against the BACK of the shield and the long pins pointing
# down into the Uno. Each of the four pieces (8, 10, 6 and 8 pins) puts a
# 2.54 mm wide block of plastic on the back, half a pitch past its end pins.
HEADER_PITCH = 2.54
HEADER_PLASTIC_W = 2.54

# Solder side of a through-hole joint: the trimmed lead (led_geometry.LEG_BELOW)
# plus this much for a solder blob over the cut end, taken as the lowest point
# under the board.
JOINT_EXTRA = 0.3

# Supply: 70 LEDs at up to about 36 mA each (full white).
LED_MAX_MA = 36
