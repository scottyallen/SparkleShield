"""Write SparkleShield.pretty/LED_WS2812D-F5_Zigzag_P2.54mm.kicad_mod: the
footprint for a WS2812D-F5 whose legs have been bent into the zigzag.

Run from pcb/v5:  python3 scripts/gen_led_footprint.py
"""

import os
import uuid

import led_geometry as g

NAME = "LED_WS2812D-F5_Zigzag_P2.54mm"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "SparkleShield.pretty", NAME + ".kicad_mod")
NS = uuid.UUID("5b0f6d1e-6d0b-4f7e-9c56-2f1f6c1d7a55")


def uid(key):
    return str(uuid.uuid5(NS, NAME + ":" + key))


def prop(name, value, y, layer, hide=False):
    hidden = "\n\t\t(hide yes)" if hide else ""
    return f'''	(property "{name}" "{value}"
		(at 0 {y} 0)
		(layer "{layer}"){hidden}
		(uuid "{uid("prop-" + name)}")
		(effects
			(font
				(size 0.8 0.8)
				(thickness 0.12)
			)
		)
	)
'''


def line(x1, y1, x2, y2, layer, width, key):
    return f'''	(fp_line
		(start {x1} {y1})
		(end {x2} {y2})
		(stroke
			(width {width})
			(type solid)
		)
		(layer "{layer}")
		(uuid "{uid(key)}")
	)
'''


def circle(r, layer, width, key):
    return f'''	(fp_circle
		(center 0 0)
		(end {r} 0)
		(stroke
			(width {width})
			(type solid)
		)
		(fill no)
		(layer "{layer}")
		(uuid "{uid(key)}")
	)
'''


def pad(pin, x, y):
    # Pin 1 gets a rounded-square pad so it can be told apart on the bare board.
    shape = "roundrect" if pin == 1 else "circle"
    extra = "\n\t\t(roundrect_rratio 0.25)" if pin == 1 else ""
    return f'''	(pad "{pin}" thru_hole {shape}
		(at {x} {y})
		(size {g.PAD_D} {g.PAD_D})
		(drill {g.DRILL})
		(layers "*.Cu" "*.Mask")
		(remove_unused_layers no){extra}
		(uuid "{uid("pad-%d" % pin)}")
	)
'''


def main():
    flat_x = -g.BODY_D / 2  # the flange's flat, flush with the body
    silk_x = -(1.5 * g.LEG_PITCH + g.PAD_D / 2 + 0.25)  # just outside pad 1
    out = [f'''(footprint "{NAME}"
	(version 20260206)
	(generator "pcbnew")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "WS2812D-F5 5 mm through-hole addressable LED with its legs bent into a zigzag: pins 1 and 3 one way, pins 2 and 4 the other, 2.54 mm between rows, so every pad is at least 2.54 mm from the next. Pin 1 DOUT, 2 VDD, 3 GND, 4 DIN. The flat on the flange is next to pin 1.")
	(tags "LED WS2812D-F5 addressable RGB through-hole zigzag")
''']
    out.append(prop("Reference", "REF**", -3.9, "F.SilkS"))
    out.append(prop("Value", NAME, 3.9, "F.Fab"))
    out.append(prop("Datasheet", "https://www.world-semi.com", 0, "F.Fab", hide=True))
    out.append(prop("Description", "WS2812D-F5 with zigzag-bent legs", 0, "F.Fab", hide=True))
    out.append("\t(attr through_hole)\n")
    # Silk: one line where the flange's flat goes (pin 1 end).
    out.append(line(silk_x, -1.6, silk_x, 1.6, "F.SilkS", 0.15, "silk-flat"))
    # Fab: the LED's outline with its flat.
    r = g.FLANGE_D / 2
    half_chord = (r * r - flat_x * flat_x) ** 0.5
    out.append(f'''	(fp_arc
		(start {flat_x} {round(half_chord, 4)})
		(mid {r} 0)
		(end {flat_x} {round(-half_chord, 4)})
		(stroke
			(width 0.1)
			(type solid)
		)
		(layer "F.Fab")
		(uuid "{uid("fab-arc")}")
	)
''')
    out.append(line(flat_x, round(-half_chord, 4), flat_x, round(half_chord, 4), "F.Fab", 0.1, "fab-flat"))
    out.append(circle(3.15, "F.CrtYd", 0.05, "courtyard"))
    out.append(f'''	(fp_text user "${{REFERENCE}}"
		(at 0 0 0)
		(layer "F.Fab")
		(uuid "{uid("fab-ref")}")
		(effects
			(font
				(size 0.8 0.8)
				(thickness 0.12)
			)
		)
	)
''')
    for pin, (x, y) in g.pad_positions().items():
        out.append(pad(pin, x, y))
    out.append(f'''	(embedded_fonts no)
	(model "${{KIPRJMOD}}/SparkleShield.3dshapes/LED_WS2812D-F5_Zigzag.step"
		(offset
			(xyz 0 0 0)
		)
		(scale
			(xyz 1 1 1)
		)
		(rotate
			(xyz 0 0 0)
		)
	)
)
''')
    with open(OUT, "w") as f:
        f.write("".join(out))
    print("wrote", os.path.relpath(OUT))


if __name__ == "__main__":
    main()
