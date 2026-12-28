"""Shared geometry for the Sparkle Shield density study.

Everything is in board coordinates, mm, x right and y down from the board's
top-left corner (the same frame as pcb/v4/scripts/gen_pcb.py).

The SK6812 MINI-E footprint is modelled as convex pieces: four pads (rounded
rectangles, nets GND / DIN / VDD / DOUT) and the board cutout (Edge.Cuts), split
into its centre rectangle plus one convex piece per corner relief so that the
union is the real cutout.
"""
import math
import os
import re

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import MultiPoint, Polygon, box

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.abspath(os.path.join(HERE, '..'))
HAND_FP = os.path.join(STUDY, 'SparkleShield.pretty', 'LED_SK6812MINI-E_ReverseMount_HandSolder.kicad_mod')
STOCK_FP = ('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/LED_SMD.pretty/'
            'LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount.kicad_mod')
FOOTPRINTS = {'hand': HAND_FP, 'stock': STOCK_FP}
PAD_NETS = {'1': 'GND', '2': 'DIN', '3': 'VDD', '4': 'DOUT'}

# ---------------------------------------------------------------- board
W, H = 55.88, 69.85
CORNER_R = 2.54
# Arduino header rows (pad centres), from the v3 Eagle board.
HDR_X = (3.81, 52.07)
HDR_PAD_R = 0.94                       # 1.88 mm round pads
HDR_PITCH = 2.54
# Header groups as (x, first pin y, last pin y), board frame.
HDR_GROUPS = [
    (3.81, 6.35, 24.13), (3.81, 27.94, 50.80),     # left: 8 + 10 pins
    (52.07, 6.35, 19.05), (52.07, 24.13, 41.91),   # right: 6 + 8 pins
]
PLASTIC_W = 2.54                       # header plastic strip width


def header_plastic():
    """One rectangle per header group: 2.54 wide, ends 1.27 beyond the end pins."""
    return [box(x - PLASTIC_W / 2, y0 - HDR_PITCH / 2, x + PLASTIC_W / 2, y1 + HDR_PITCH / 2)
            for x, y0, y1 in HDR_GROUPS]


def header_pads():
    pads = []
    for x, y0, y1 in HDR_GROUPS:
        n = int(round((y1 - y0) / HDR_PITCH)) + 1
        for k in range(n):
            pads.append(shapely.Point(x, y0 + k * HDR_PITCH).buffer(HDR_PAD_R, quad_segs=16))
    return pads


def board_outline():
    r = CORNER_R
    return box(r, 0, W - r, H).union(box(0, r, W, H - r)).union(
        shapely.MultiPoint([(r, r), (W - r, r), (r, H - r), (W - r, H - r)]).buffer(r, quad_segs=32))


# ---------------------------------------------------------------- footprint
def _arc_points(s, m, e, n=24):
    (x1, y1), (x2, y2), (x3, y3) = s, m, e
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = ((x1 ** 2 + y1 ** 2) * (y2 - y3) + (x2 ** 2 + y2 ** 2) * (y3 - y1) + (x3 ** 2 + y3 ** 2) * (y1 - y2)) / d
    uy = ((x1 ** 2 + y1 ** 2) * (x3 - x2) + (x2 ** 2 + y2 ** 2) * (x1 - x3) + (x3 ** 2 + y3 ** 2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1, a2, a3 = (math.atan2(p[1] - uy, p[0] - ux) for p in (s, m, e))
    # sweep from a1 through a2 to a3
    def norm(a):
        return a % (2 * math.pi)
    ccw = norm(a2 - a1) < norm(a3 - a1)
    span = norm(a3 - a1) if ccw else -norm(a1 - a3)
    return [(ux + r * math.cos(a1 + span * t / n), uy + r * math.sin(a1 + span * t / n)) for t in range(n + 1)]


def load_footprint(path):
    """Return (pads, cutout_points). pads: list of dicts num, x, y, w, h, r (corner radius)."""
    txt = open(path).read()
    pads = []
    for m in re.finditer(r'\(pad "(\d+)" smd roundrect\s*\(at ([-\d.]+) ([-\d.]+)\)\s*\(size ([\d.]+) ([\d.]+)\)'
                         r'.*?\(roundrect_rratio ([\d.]+)\)', txt, re.S):
        num, x, y, w, h, rr = m.groups()
        w, h = float(w), float(h)
        pads.append(dict(num=num, x=float(x), y=float(y), w=w, h=h, r=float(rr) * min(w, h)))
    line_pts, corners = [], {}
    for m in re.finditer(r'\(fp_line\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\).*?\(layer "([^"]+)"\)',
                         txt, re.S):
        if m.group(5) == 'Edge.Cuts':
            v = list(map(float, m.groups()[:4]))
            line_pts += [(v[0], v[1]), (v[2], v[3])]
    for m in re.finditer(r'\(fp_arc\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(mid ([-\d.]+) ([-\d.]+)\)\s*'
                         r'\(end ([-\d.]+) ([-\d.]+)\).*?\(layer "([^"]+)"\)', txt, re.S):
        if m.group(7) == 'Edge.Cuts':
            v = list(map(float, m.groups()[:6]))
            key = (v[2] > 0, v[3] > 0)            # corner the arc belongs to
            corners.setdefault(key, []).extend(_arc_points((v[0], v[1]), (v[2], v[3]), (v[4], v[5])))
    assert len(pads) == 4 and line_pts, path
    xs, ys = [p[0] for p in line_pts], [p[1] for p in line_pts]
    # Convex pieces whose union is the cutout: the centre rectangle spanned by
    # the straight edges, plus one hull per corner relief (its arcs and the
    # rectangle corner it hangs off). Exact up to arc sampling.
    rect = [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))]
    cut = [rect]
    for (px, py), pts in corners.items():
        cx = max(xs) if px else min(xs)
        cy = max(ys) if py else min(ys)
        cut.append(list(MultiPoint(pts + [(cx, cy)]).convex_hull.exterior.coords[:-1]))
    if not corners:
        cut = [rect]
    return pads, cut


class LedShape:
    """Pieces of one LED, local frame, before mounting on the back.

    Each piece is kept as (core polygon, radius): the real shape is the core
    dilated by radius. That makes Minkowski sums of pads exact and cheap.
    """

    def __init__(self, variant):
        self.variant = variant
        pads, cut = load_footprint(FOOTPRINTS[variant])
        self.pads = []
        for p in pads:
            hw, hh, r = p['w'] / 2 - p['r'], p['h'] / 2 - p['r'], p['r']
            core = [(p['x'] + sx * hw, p['y'] + sy * hh) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            self.pads.append((PAD_NETS[p['num']], np.array(core), r))
        self.cut = [np.array(c) for c in cut]
        self.pad_reach = max(abs(p['x']) + p['w'] / 2 for p in pads)

    def pieces(self, theta):
        """[(kind, net, core_pts, radius)] mounted on the back and rotated theta degrees.

        Back mounting mirrors x (KiCad flips left-right); the rotation is the
        on-screen counter-clockwise angle in a y-down frame. The pad layout is
        symmetric under the mirror, so only the net labels depend on it.
        """
        t = math.radians(theta)
        c, s = math.cos(t), math.sin(t)

        def tf(pts):
            x, y = -pts[:, 0], pts[:, 1]
            return np.column_stack((x * c + y * s, -x * s + y * c))
        out = [('pad', net, tf(core), r) for net, core, r in self.pads]
        out += [('cut', 'EDGE', tf(c), 0.0) for c in self.cut]
        return out


def piece_polygon(core, r):
    p = Polygon(core) if len(core) > 2 else MultiPoint(core).convex_hull
    return p.buffer(r, quad_segs=8) if r > 0 else p


def led_polygons(shape, x, y, theta):
    """[(kind, net, polygon)] in board coordinates."""
    return [(k, n, shapely.affinity.translate(piece_polygon(core, r), x, y))
            for k, n, core, r in shape.pieces(theta)]


def extents(shape, theta):
    """Bounding boxes of the copper and of the cutout around the LED centre."""
    cu = shapely.unary_union([piece_polygon(c, r) for k, _, c, r in shape.pieces(theta) if k == 'pad'])
    cut = shapely.unary_union([piece_polygon(c, r) for k, _, c, r in shape.pieces(theta) if k == 'cut'])
    return cu.bounds, cut.bounds


def cutout_polygon(shape, x, y, theta):
    return shapely.affinity.translate(shapely.unary_union(
        [piece_polygon(c, r) for k, _, c, r in shape.pieces(theta) if k == 'cut']), x, y)
