"""STEP models of the XFCN PZ254V-21-XX-A60-1500 double-insulator male
header (LCSC C46971100 for 6P, C46971101 for 40P), in the same model frame as
KiCad's stock PinHeader_1xNN_P2.54mm_Vertical.step so J1 can use them with
the stock offset (z -1.6) and rotation (0 180 0) unchanged.

Stock model frame (measured from PinHeader_1x06_P2.54mm_Vertical.step):
pin 1 at the origin, pins along -Y at 2.54 mm, insulator z 0..2.54, pins
0.64 mm square from z -3.0 (the short end, through the shield) to z 8.54
(the long end, 6.0 mm below the insulator, into the Uno socket).

XFCN datasheet (PZ254V-21-XX-A60-1500, rev A1 2025-03-05): 3.0 mm short
pin, two 2.5 mm insulators with a 1.0 mm gap (6.0 mm overall), 6.0 mm
mating pin, 15.0 mm total, 0.64 x 0.64 mm pins. So in the stock frame:
insulator A z 0..2.5 (touches the shield underside), gap 2.5..3.5,
insulator B z 3.5..6.0 (rests on the Uno socket top), pins z -3.0..12.0.
Short and mating pin lengths match the stock model, so the pins come
through the shield and seat in the sockets exactly as the stock header does.

J1 (gen_footprints.py) points at these models in ../SparkleShield.3dshapes.
They are written gzip-compressed as .stpZ, which KiCad reads directly: about
350 kB for the three files instead of 2.1 MB of plain STEP.

Run from pcb/v4:
    uv run --no-project --with build123d python -I scripts/make_tall_header.py SparkleShield.3dshapes
"""
import gzip
import os
import sys

import build123d as bd

P = 2.54
PIN = 0.64
TAIL = 3.0          # short end above the insulator (model z < 0)
MATE = 6.0          # long end below the insulator, into the socket
PLASTIC = 2.5       # each insulator
GAP = 1.0           # between the two insulators
INSUL = 2 * PLASTIC + GAP   # 6.0 overall standoff
TIP = 0.15          # pin tip chamfer
COUNTS = (6, 8, 10)
BLACK = bd.Color(0.148, 0.145, 0.145)
GOLD = bd.Color(0.86, 0.74, 0.40)


def name(n):
    return "PinHeader_1x%02d_P2.54mm_Vertical_XFCN_PZ254V-21-A60-1500" % n


def header(n):
    plastics = []
    for z0 in (0.0, PLASTIC + GAP):
        for i in range(n):
            b = bd.Box(P, P, PLASTIC, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            # small vertical-edge chamfers so each pin's segment reads, as on the stock model
            b = bd.chamfer(b.edges().filter_by(bd.Axis.Z), 0.25)
            plastics.append(b.moved(bd.Location((0, -i * P, z0))))
    pins = []
    for i in range(n):
        p = bd.Box(PIN, PIN, TAIL + INSUL + MATE, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        p = bd.chamfer(p.edges().filter_by(bd.Axis.Z, reverse=True), TIP)
        pins.append(p.moved(bd.Location((0, -i * P, -TAIL))))
    ins = plastics[0].fuse(*plastics[1:]).clean()
    ins.label = "insulator"
    ins.color = BLACK
    pc = bd.Compound(children=pins)
    pc.label = "pins"
    pc.color = GOLD
    asm = bd.Compound(children=[ins, pc])
    asm.label = name(n)
    return asm


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for n in COUNTS:
        a = header(n)
        step = os.path.join(out, name(n) + ".step")
        bd.export_step(a, step)
        path = os.path.join(out, name(n) + ".stpZ")
        with open(step, "rb") as f, open(path, "wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as z:
                z.write(f.read())
        os.remove(step)
        bb = a.bounding_box()
        print("%s  x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (
            path, bb.min.X, bb.max.X, bb.min.Y, bb.max.Y, bb.min.Z, bb.max.Z))


if __name__ == "__main__":
    main()
