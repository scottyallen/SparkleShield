"""The v5 shield seated on an Arduino Uno, for looking at in the 3D viewer.

Reads two STEP files and writes nothing:
  build/onuno/SparkleShield-v5.step   export it first, from pcb/v5:
      kicad-cli pcb export step --user-origin 0x0mm --subst-models \\
          --include-silkscreen --include-pads -f \\
          -o build/onuno/SparkleShield-v5.step SparkleShield.kicad_pcb
  the Uno model, from the separate (not version-controlled) folder
      ~/code/sparkleshield-assets/arduino-uno-model/out/Arduino_UNO_R3.step
  or wherever UNO_STEP points.

Run from pcb/v5:  cad run scripts/shield_on_uno.py
"""

import os
import re
from pathlib import Path

import build123d as bd
from cad import model, step
from cad.build123d import leaves

import layout

HERE = Path(__file__).resolve().parent
SHIELD_STEP = HERE / "../build/onuno/SparkleShield-v5.step"
UNO_STEP = Path(os.environ.get("UNO_STEP", Path.home() / "code/sparkleshield-assets/arduino-uno-model/out/Arduino_UNO_R3.step"))

# Where the Uno goes, in the shield export's frame (board X, minus board Y,
# Z up from the shield's underside). From the Uno model's README: its origin is
# the Uno PCB's corner, its header socket for D0 is at (63.5, 50.8), and its PCB
# top is at Z 1.595. The shield's D0 pad (J1 pad 15) is at board (103.81, 56.35).
# Seen from above, the Uno is the shield's frame turned a quarter turn.
D0_SHIELD = (103.81, 56.35)
D0_UNO = (63.5, 50.8)
UNO_PCB_TOP = 1.595
# Shield underside above the Uno PCB top: 8.5 mm socket + the tall header's
# 6.0 mm double insulator (14.5 mm), the one figure in layout.py.
STACK_GAP = layout.STACK_GAP
UNO_AT = (D0_SHIELD[0] + D0_UNO[1], -(D0_SHIELD[1] + D0_UNO[0]), -STACK_GAP - UNO_PCB_TOP)

UNO_CONNECTORS = {"X1": "barrel_jack", "X2": "usb_b_socket", "IOL0": "socket_digital_low", "IOH0": "socket_digital_high",
                  "POWER0": "socket_power", "AD0": "socket_analog", "ICSP0": "icsp_header", "ICSP1": "icsp_header_usb"}


def nest(label, pairs):
    """Build nested groups from (path, part) pairs, one level per path element."""
    here = [part for path, part in pairs if not path]
    below = {}
    for path, part in pairs:
        if path:
            below.setdefault(path[0], []).append((path[1:], part))
    children = list(here)
    for name, sub in below.items():
        # A level that only wraps one group of the same parts adds nothing: skip it.
        if len(sub) == 1 and not sub[0][0]:
            only = sub[0][1]
            only.label = only.label or name
            children.append(only)
        else:
            children.append(nest(name, sub))
    return bd.Compound(label=label, children=children)


def by_ref(pairs):
    """{reference designator: [(rest of path, part)]} for parts of a KiCad export, and the board's own pieces."""
    refs, board = {}, []
    for path, part in pairs:
        path = path[1:]  # drop the file's own root
        if len(path) >= 2:
            refs.setdefault(path[0], []).append((path[2:], part))  # drop the model-file level too
        else:
            board.append(((), part))
    return refs, board


def led_number(ref):
    return int(re.sub(r"\D", "", ref))


@model
def shield_on_uno():
    refs, board = by_ref(leaves(step.read(SHIELD_STEP), paths=True))
    led_refs = sorted((r for r in refs if re.fullmatch(r"D\d+", r)), key=led_number)
    # LEDs by column, the way the board is laid out and chained: 10 per column.
    columns = []
    for start in range(0, len(led_refs), 10):
        group = led_refs[start:start + 10]
        columns.append(bd.Compound(label=f"column_{start // 10 + 1}_{group[0]}_to_{group[-1]}",
                                   children=[nest(r, refs[r]) for r in group]))
    # The optional decoupling caps on the back, C1..C15, in their own group.
    cap_refs = sorted((r for r in refs if re.fullmatch(r"C\d+", r)), key=led_number)
    caps = [nest(r, refs[r]) for r in cap_refs]
    other = [nest(r, refs[r]) for r in sorted(refs) if r not in led_refs and r not in cap_refs and r != "J1"]
    shield = bd.Compound(label="shield_v5", children=[
        nest("board", board),
        bd.Compound(label="leds", children=columns),
        nest("headers_J1", refs.get("J1", [])),
        bd.Compound(label="capacitors", children=caps),
        bd.Compound(label="other_parts", children=other),
    ])

    uno_refs, uno_board = by_ref(leaves(step.read(UNO_STEP), paths=True))
    connectors = [nest(UNO_CONNECTORS[r], uno_refs[r]) for r in UNO_CONNECTORS if r in uno_refs]
    small = [nest(r, uno_refs[r]) for r in sorted(uno_refs) if r not in UNO_CONNECTORS]
    uno = bd.Compound(label="arduino_uno", children=[
        nest("board", uno_board),
        bd.Compound(label="connectors", children=connectors),
        bd.Compound(label="other_parts", children=small),
    ])
    uno.location = bd.Location(UNO_AT, (0, 0, 90))

    return bd.Compound(label="sparkle_shield_v5_on_uno", children=[shield, uno])


if __name__ == "__main__":
    shield_on_uno()
