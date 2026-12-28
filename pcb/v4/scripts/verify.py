"""Script checks for SparkleShield.kicad_pcb (run with KiCad's Python, from pcb/v4).

1. D(n) DOUT (pad 4) shares a net with D(n+1) DIN (pad 2) for n = 1..69, each of
   those nets holds exactly those two pads, D1 DIN reaches SJ2 + the DI pad and
   D70 DOUT reaches the DO pad. (DRC's "0 unconnected" proves the copper.)
2. D1..D70 centres equal the v3 LED1..LED70 positions after
   kicad = (X0 + eagle_x, Y0 + 69.85 - eagle_y).
3. Clearance figures, measured on the real pad/via/cutout geometry:
   - minimum copper gap between pads of different nets (same copper layer)
   - minimum LED-pad-to-via gap (different net, and same net)
   - minimum web between adjacent LED cutouts
   - minimum cutout-to-board-edge distance
Exits non-zero if a check fails.
"""
import math
import os
import sys
import xml.etree.ElementTree as ET

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, '..'))
BOARD = os.path.join(PROJ, 'SparkleShield.kicad_pcb')
V3 = os.path.join(PROJ, '..', 'v3', 'APA106_uno_shield.brd')
X0, Y0, W, H, R = 100.0, 50.0, 55.88, 69.85, 2.54

board = pcbnew.LoadBoard(BOARD)
fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
failures = []


def check(ok, msg):
    print(('PASS ' if ok else 'FAIL ') + msg)
    if not ok:
        failures.append(msg)


def pad(ref, num):
    return fps[ref].FindPadByNumber(num)


# ---------------------------------------------------------------- 1. chain
pads_by_net = {}
for p in board.GetPads():
    pads_by_net.setdefault(p.GetNetname(), set()).add((p.GetParentFootprint().GetReference(), p.GetNumber()))
bad = []
for n in range(1, 70):
    a, b = pad('D%d' % n, '4'), pad('D%d' % (n + 1), '2')
    if a.GetNetname() != b.GetNetname() or pads_by_net[a.GetNetname()] != {('D%d' % n, '4'), ('D%d' % (n + 1), '2')}:
        bad.append(n)
check(not bad, 'D(n) DOUT -> D(n+1) DIN for n=1..69' + (' (bad: %s)' % bad if bad else ''))
check(pads_by_net[pad('D1', '2').GetNetname()] == {('D1', '2'), ('SJ2', '2'), ('TP1', '1')},
      'D1 DIN = SJ2 + DI pad (%s)' % pad('D1', '2').GetNetname())
check(pads_by_net[pad('D70', '4').GetNetname()] == {('D70', '4'), ('TP2', '1')},
      'D70 DOUT = DO pad (%s)' % pad('D70', '4').GetNetname())
check(pads_by_net[pad('SJ2', '1').GetNetname()] == {('SJ2', '1'), ('J1', '21')}, 'Arduino D6 -> SJ2')
check(pads_by_net[pad('SJ1', '1').GetNetname()] == {('SJ1', '1'), ('J1', '5')}, 'Arduino 5V -> SJ1')
check(pad('SJ1', '2').GetNetname() == 'VCC' and pad('JP1', '1').GetNetname() == 'VCC'
      and pad('JP1', '2').GetNetname() == 'GND', 'SJ1 -> VCC, JP1 pin 1 VCC, pin 2 GND')
check(all(pad('J1', n).GetNetname() == 'GND' for n in ('6', '7', '29')), 'all three Arduino GND pins on GND')

# ---------------------------------------------------------------- 2. positions
root = ET.parse(V3).getroot()
worst = 0.0
for el in root.iter('element'):
    name = el.get('name')
    if not (name.startswith('LED') and name[3:].isdigit()):
        continue
    n = int(name[3:])
    want = (X0 + float(el.get('x')), Y0 + 69.85 - float(el.get('y')))
    got = fps['D%d' % n].GetPosition()
    worst = max(worst, math.hypot(pcbnew.ToMM(got.x) - want[0], pcbnew.ToMM(got.y) - want[1]))
check(worst < 1e-4, 'D1..D70 at v3 LED1..LED70 positions (worst error %.6f mm)' % worst)
check(all(fps['D%d' % n].IsFlipped() and abs((fps['D%d' % n].GetOrientationDegrees() - 225) % 360) < 1e-6
          for n in range(1, 71)), 'all LEDs on the back at 225 deg')


# ---------------------------------------------------------------- geometry helpers
def seg_dist(p, q, a, b):
    """Distance between segments pq and ab (2D)."""
    def pt_seg(x, a, b):
        ax, ay = b[0] - a[0], b[1] - a[1]
        L = ax * ax + ay * ay
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((x[0] - a[0]) * ax + (x[1] - a[1]) * ay) / L))
        return math.hypot(x[0] - a[0] - t * ax, x[1] - a[1] - t * ay)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    d1, d2, d3, d4 = cross(a, b, p), cross(a, b, q), cross(p, q, a), cross(p, q, b)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(pt_seg(p, a, b), pt_seg(q, a, b), pt_seg(a, p, q), pt_seg(b, p, q))


def poly_dist(A, B):
    best = float('inf')
    for i in range(len(A)):
        p, q = A[i], A[(i + 1) % len(A)]
        for j in range(len(B)):
            best = min(best, seg_dist(p, q, B[j], B[(j + 1) % len(B)]))
    return best


def bbox(P):
    xs, ys = [p[0] for p in P], [p[1] for p in P]
    return min(xs), min(ys), max(xs), max(ys)


def near(b1, b2, d):
    return not (b1[0] > b2[2] + d or b2[0] > b1[2] + d or b1[1] > b2[3] + d or b2[1] > b1[3] + d)


def poly_points(sps):
    out = []
    for i in range(sps.OutlineCount()):
        ol = sps.Outline(i)
        out.append([(pcbnew.ToMM(ol.CPoint(k).x), pcbnew.ToMM(ol.CPoint(k).y)) for k in range(ol.PointCount())])
    return out


def pad_polys(p, layer):
    sps = pcbnew.SHAPE_POLY_SET()
    p.TransformShapeToPolygon(sps, layer, 0, pcbnew.FromMM(0.002), pcbnew.ERROR_INSIDE)
    return poly_points(sps)


def circle_poly(c, r, n=64):
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---------------------------------------------------------------- 3a. pad-pad gaps
items = []   # (layer, net, ref, polygon, bbox)
for p in board.GetPads():
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        if p.IsOnLayer(layer):
            for poly in pad_polys(p, layer):
                items.append((layer, p.GetNetname(), p.GetParentFootprint().GetReference() + '.' + p.GetNumber(),
                              poly, bbox(poly)))
best = (float('inf'), None)
best_led = (float('inf'), None)
best_x = (float('inf'), None)
for i in range(len(items)):
    for j in range(i + 1, len(items)):
        A, B = items[i], items[j]
        if A[0] != B[0] or A[1] == B[1] or not near(A[4], B[4], 1.5):
            continue
        if A[2].split('.')[0] == B[2].split('.')[0] and A[2].startswith('SJ'):
            continue  # a solder jumper's two pads are bridged by design
        d = poly_dist(A[3], B[3])
        if d < best[0]:
            best = (d, (A[2], B[2]))
        if A[2].split('.')[0] != B[2].split('.')[0] and d < best_x[0]:
            best_x = (d, (A[2], B[2]))
        if A[2][0] == 'D' and B[2][0] == 'D' and d < best_led[0]:
            best_led = (d, (A[2], B[2]))
print('min copper gap between pads of different nets: %.3f mm (%s - %s)' % (best[0], *best[1]))
print('   (between pads of different parts: %.3f mm, %s - %s)' % (best_x[0], *best_x[1]))
print('   (between LED pads only: %.3f mm, %s - %s)' % (best_led[0], *best_led[1]))
check(best[0] >= 0.2, 'pad-pad gap >= 0.2 mm')

# ---------------------------------------------------------------- 3b. LED pad to via
vias = [t for t in board.GetTracks() if t.GetClass() == 'PCB_VIA']
dn = (float('inf'), None)
ds = (float('inf'), None)
for v in vias:
    c = (pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y))
    vp = circle_poly(c, pcbnew.ToMM(v.GetWidth(pcbnew.B_Cu)) / 2)
    vb = bbox(vp)
    for layer, net, ref, poly, bb in items:
        if layer != pcbnew.B_Cu or ref[0] != 'D' or not near(vb, bb, 1.5):
            continue
        d = poly_dist(vp, poly)
        if net == v.GetNetname():
            if d < ds[0]:
                ds = (d, ref)
        elif d < dn[0]:
            dn = (d, ref)
print('min LED-pad-to-via gap, different net: %.3f mm (%s)' % dn)
print('min LED-pad-to-via gap, same net (GND stitching via beside its GND pad): %.3f mm (%s)' % ds)
check(dn[0] >= 0.2 and ds[0] > 0, 'LED pad to via gap > 0 (same net) and >= 0.2 mm (other nets)')


# ---------------------------------------------------------------- 3c/3d. cutouts
def cutout(fp):
    pts = []
    segs = []
    for g in fp.GraphicalItems():
        if g.GetLayer() != pcbnew.Edge_Cuts:
            continue
        if g.GetShape() == pcbnew.SHAPE_T_ARC:
            c = g.GetCenter()
            cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
            s, e, m = g.GetStart(), g.GetEnd(), g.GetArcMid()
            r = math.hypot(pcbnew.ToMM(s.x) - cx, pcbnew.ToMM(s.y) - cy)
            a0 = math.atan2(pcbnew.ToMM(s.y) - cy, pcbnew.ToMM(s.x) - cx)
            a1 = math.atan2(pcbnew.ToMM(e.y) - cy, pcbnew.ToMM(e.x) - cx)
            am = math.atan2(pcbnew.ToMM(m.y) - cy, pcbnew.ToMM(m.x) - cx)
            sweep = (a1 - a0) % (2 * math.pi)
            if (am - a0) % (2 * math.pi) > sweep:
                sweep -= 2 * math.pi
            pl = [(cx + r * math.cos(a0 + sweep * k / 24), cy + r * math.sin(a0 + sweep * k / 24)) for k in range(25)]
        else:
            s, e = g.GetStart(), g.GetEnd()
            pl = [(pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)), (pcbnew.ToMM(e.x), pcbnew.ToMM(e.y))]
        segs.extend(zip(pl, pl[1:]))
        pts.extend(pl)
    return segs, pts


cut = {n: cutout(fps['D%d' % n]) for n in range(1, 71)}
web = (float('inf'), None)
for a in range(1, 71):
    for b in range(a + 1, 71):
        ba, bb = bbox(cut[a][1]), bbox(cut[b][1])
        if not near(ba, bb, 3):
            continue
        d = min(seg_dist(p, q, r, s) for p, q in cut[a][0] for r, s in cut[b][0])
        if d < web[0]:
            web = (d, (a, b))
print('min web between adjacent LED cutouts: %.3f mm (D%d - D%d)' % (web[0], *web[1]))


def edge_dist(x, y):
    x, y = x - X0, y - Y0
    cx = min(max(x, R), W - R)
    cy = min(max(y, R), H - R)
    if (cx, cy) != (x, y) and (x < R or x > W - R) and (y < R or y > H - R):
        return R - math.hypot(x - cx, y - cy)
    return min(x, W - x, y, H - y)


ed = min((edge_dist(*p), n) for n in cut for p in cut[n][1])
print('min cutout-to-board-edge distance: %.3f mm (D%d)' % ed)
check(web[0] > 0.5 and ed[0] > 0.5, 'cutout web and edge distance sane')

sys.exit(1 if failures else 0)
