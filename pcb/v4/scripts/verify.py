"""Script checks for SparkleShield.kicad_pcb (run with KiCad's Python, from pcb/v4).

1. D(n) DOUT (pad 4) shares a net with D(n+1) DIN (pad 2) for n = 1..69, each of
   those nets holds exactly those two pads, D1 DIN reaches SJ2 + the DI pad and
   D70 DOUT reaches the DO pad. (DRC's "0 unconnected" proves the copper.)
2. D1..D70 centres equal the v3 LED1..LED70 positions after
   kicad = (X0 + eagle_x, Y0 + 69.85 - eagle_y - GRID_SHIFT)
   (GRID_SHIFT is 0 for the base v4 and 10.5 mm for v4-long).
3. Clearance figures, measured on the real pad/via/cutout geometry:
   - minimum copper gap between pads of different nets (same copper layer)
   - minimum LED-pad-to-via gap (different net, and same net)
   - minimum web between adjacent LED cutouts
   - minimum cutout-to-board-edge distance
   - the LED cutout size and its clearance to the LED body: fails if the
     nominal clearance to a 3.2 x 2.8 mm body is under layout.LED_CUT_MIN_X
     (0.2 mm) along the legs or LED_CUT_MIN_Y (0.28 mm) across, or if a
     3.3 x 2.9 mm body does not fit the cutout made 0.2 mm under size
4. Uno keep-outs: plan-view distance from the Uno's USB-B shell and barrel
   jack to every capacitor (pads and body) must be >= 1.0 mm in every variant;
   in v4-long the same holds for every back-side pad and part body.
5. Header plastic: J1's pads are grouped into the four header pieces, each
   with a plan-view plastic rectangle (layout.HEADER_PLASTIC_W wide, half a
   pitch past the end pins) on the back. Every back-side capacitor pad and
   body must clear it by >= layout.CAP_PLASTIC_MIN (0.5 mm) and every LED pad
   by >= layout.LED_PLASTIC_MIN (0.2 mm); the minimum for each class, and
   for each capacitor, is printed.
Exits non-zero if a check fails. Run with SS_VARIANT=v4-long for the long board.
"""
import math
import os
import sys
import xml.etree.ElementTree as ET

import pcbnew

import layout

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = layout.PROJ
BOARD = os.path.join(PROJ, 'SparkleShield.kicad_pcb')
V3 = os.path.join(HERE, '..', '..', 'v3', 'APA106_uno_shield.brd')
X0, Y0, W, H, R = 100.0, 50.0, 55.88, 69.85, 2.54
S = layout.GRID_SHIFT
T = -layout.BOARD_EXT
print('variant %s: grid shift %.2f mm, board %.2f x %.2f mm' % (layout.NAME, S, W, H - T))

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
    want = (X0 + float(el.get('x')), Y0 + 69.85 - float(el.get('y')) - S)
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
    x, y = x - X0, y - Y0 - T
    h = H - T
    cx = min(max(x, R), W - R)
    cy = min(max(y, R), h - R)
    if (cx, cy) != (x, y) and (x < R or x > W - R) and (y < R or y > h - R):
        return R - math.hypot(x - cx, y - cy)
    return min(x, W - x, y, h - y)


ed = min((edge_dist(*p), n) for n in cut for p in cut[n][1])
print('min cutout-to-board-edge distance: %.3f mm (D%d)' % ed)
check(web[0] > 0.5 and ed[0] > 0.5, 'cutout web and edge distance sane')

# Cutout size against the LED body, in the footprint's own frame (x along the
# legs). Datasheet body 3.2 x 2.8 mm +-0.1 mm; JLCPCB routes non-plated slots to
# +-0.2 mm on size (capabilities page, read 2026-12-28). See layout.LED_CUT_*.
BODY_NOM, BODY_TOL, SLOT_TOL = layout.LED_BODY, layout.LED_BODY_TOL, layout.SLOT_TOL
lib = pcbnew.FootprintLoad(os.path.join(PROJ, 'SparkleShield.pretty'), 'LED_SK6812MINI-E_ReverseMount_HandSolder')
lp = cutout(lib)[1]
hx = min(abs(x) for x, y in lp if abs(y) <= BODY_NOM[1])
hy = min(abs(y) for x, y in lp if abs(x) <= BODY_NOM[0])
print('LED cutout: %.3f x %.3f mm between its straight edges (footprint frame, x along the legs)' % (2 * hx, 2 * hy))
print('   nominal clearance to a 3.2 x 2.8 mm body: x %.3f, y %.3f mm per side' % (hx - BODY_NOM[0], hy - BODY_NOM[1]))
check(hx - BODY_NOM[0] >= layout.LED_CUT_MIN_X - 1e-6 and hy - BODY_NOM[1] >= layout.LED_CUT_MIN_Y - 1e-6,
      'LED cutout nominal clearance to the body >= %.2f mm along the legs and >= %.2f mm across' % (
          layout.LED_CUT_MIN_X, layout.LED_CUT_MIN_Y))
wx = hx - SLOT_TOL - BODY_NOM[0] - BODY_TOL
wy = hy - SLOT_TOL - BODY_NOM[1] - BODY_TOL
# Corners too: every point of the cutout outline (arcs sampled as chords,
# which lie inside the arcs, so this errs toward failing) must be at least
# SLOT_TOL from a centred sharp-cornered maximum body, so the body still fits
# when the whole outline comes SLOT_TOL inward.
bx, by = BODY_NOM[0] + BODY_TOL, BODY_NOM[1] + BODY_TOL


def rect_dist(x, y):
    return math.hypot(max(abs(x) - bx, 0), max(abs(y) - by, 0))


corner = min(min(rect_dist(*p), rect_dist(*q), seg_dist(p, q, (bx, by), (bx, by)), seg_dist(p, q, (-bx, by), (-bx, by)),
                 seg_dist(p, q, (bx, -by), (bx, -by)), seg_dist(p, q, (-bx, -by), (-bx, -by)))
             for p, q in cutout(lib)[0])
print('   worst case (3.3 x 2.9 mm body, slot 0.2 mm under size): x %.3f, y %.3f mm per side left for position error; '
      'closest outline point to the centred body %.3f mm (needs >= %.2f)' % (wx, wy, corner, SLOT_TOL))
check(wx >= -1e-6 and wy >= -1e-6 and corner >= SLOT_TOL - 1e-3,
      'a 3.3 x 2.9 mm body fits a cutout 0.2 mm under nominal (straight edges and corners)')


# ---------------------------------------------------------------- 4. Uno keep-outs
def inside(pt, P):
    """Point in polygon (even-odd)."""
    x, y = pt
    c = False
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def plan_dist(A, B):
    if inside(A[0], B) or inside(B[0], A):
        return 0.0
    return poly_dist(A, B)


BODY = {'D': (3.2, 2.8), 'C': (3.2, 1.6)}   # LED and 1206 body outlines (3D models)


def body_poly(fp):
    w, h = BODY[fp.GetReference()[0]]
    c = fp.GetPosition()
    cx, cy = pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)
    a = math.radians(fp.GetOrientationDegrees())
    out = []
    for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        # pcbnew orientation is counter-clockwise on screen (y down)
        out.append((cx + x * math.cos(a) + y * math.sin(a), cy - x * math.sin(a) + y * math.cos(a)))
    return out


keepouts = {}
for kname, (x0, y0, x1, y1) in (('USB-B shell', layout.USB_KEEPOUT), ('barrel jack', layout.JACK_KEEPOUT)):
    keepouts[kname] = [(X0 + x0, Y0 + y0), (X0 + x1, Y0 + y0), (X0 + x1, Y0 + y1), (X0 + x0, Y0 + y1)]
for kname, K in keepouts.items():
    rows = []   # (distance, description, must-clear)
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        back = fp.IsFlipped()
        if ref[0] in BODY and back:
            rows.append((plan_dist(body_poly(fp), K), ref + ' body', ref[0] == 'C' or layout.LONG))
        for p in fp.Pads():
            if not p.IsOnLayer(pcbnew.B_Cu):
                continue
            for poly in pad_polys(p, pcbnew.B_Cu):
                rows.append((plan_dist(poly, K), '%s pad %s' % (ref, p.GetNumber()),
                             ref[0] == 'C' or layout.LONG))
    over = sorted(set(d.split(' ')[0] for dist, d, _ in rows if dist == 0.0))
    must = [r for r in rows if r[2]]
    worst = min(must)
    print('%s: parts with a pad or body over it: %s' % (kname, ', '.join(over) or 'none'))
    print('   min plan-view margin, %s: %.3f mm (%s)' % ('all back parts' if layout.LONG else 'capacitors',
                                                     worst[0], worst[1]))
    check(worst[0] >= layout.KEEPOUT_MARGIN, '%s clear by >= %.1f mm (%s)' % (
        kname, layout.KEEPOUT_MARGIN, 'every back pad and body' if layout.LONG else 'every capacitor'))


# ---------------------------------------------------------------- 5. header plastic
def header_pieces(fp):
    """J1's pads grouped into the header pieces: runs of pins at one pitch in a column."""
    cols = {}
    for p in fp.Pads():
        c = p.GetPosition()
        cols.setdefault(round(pcbnew.ToMM(c.x), 3), []).append((pcbnew.ToMM(c.y), int(p.GetNumber())))
    pieces = []
    for x, pins in sorted(cols.items()):
        pins.sort()
        run = [pins[0]]
        for pin in pins[1:]:
            if pin[0] - run[-1][0] > layout.HEADER_PITCH + 0.01:
                pieces.append((x, run))
                run = [pin]
            else:
                run.append(pin)
        pieces.append((x, run))
    out = []
    for x, run in pieces:
        hw, y0, y1 = layout.HEADER_PLASTIC_W / 2, run[0][0] - layout.HEADER_PITCH / 2, run[-1][0] + layout.HEADER_PITCH / 2
        nums = sorted(n for _, n in run)
        out.append(('%d-pin piece (J1 pads %d-%d)' % (len(run), nums[0], nums[-1]),
                    [(x - hw, y0), (x + hw, y0), (x + hw, y1), (x - hw, y1)]))
    return out


pieces = header_pieces(fps['J1'])
check(sorted(int(n.split('-')[0]) for n, _ in pieces) == [6, 8, 8, 10],
      'J1 splits into 8, 10, 6 and 8 pin header pieces')
plastic = []    # (distance, description, class)
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if not fp.IsFlipped():
        continue
    shapes = [('%s pad %s' % (ref, p.GetNumber()), poly) for p in fp.Pads() if p.IsOnLayer(pcbnew.B_Cu)
              for poly in pad_polys(p, pcbnew.B_Cu)]
    if ref[0] in BODY:
        shapes.append((ref + ' body', body_poly(fp)))
    kind = {'C': 'capacitors', 'D': 'LEDs'}.get(ref[0], 'other back parts')
    for desc, poly in shapes:
        if kind == 'LEDs' and desc.endswith('body'):
            continue
        d, pname = min((plan_dist(poly, P), pn) for pn, P in pieces)
        plastic.append((d, '%s to the %s' % (desc, pname), kind))
for kind, lim in (('capacitors', layout.CAP_PLASTIC_MIN), ('LEDs', layout.LED_PLASTIC_MIN),
                  ('other back parts', None)):
    rows = sorted(r for r in plastic if r[2] == kind)
    print('header plastic, min plan-view gap, %s%s: %.3f mm (%s)' % (
        kind, ' (pads and bodies)' if kind == 'capacitors' else ' (pads)' if kind == 'LEDs' else '',
        rows[0][0], rows[0][1]))
    if kind == 'capacitors':
        for ref in sorted(set(r[1].split(' ')[0] for r in rows), key=lambda s: int(s[1:])):
            print('   %s: %.3f mm' % (ref, min(r[0] for r in rows if r[1].split(' ')[0] == ref)))
    if lim is not None:
        check(rows[0][0] >= lim, 'every %s pad%s clears the header plastic by >= %.1f mm' % (
            kind[:-1] if kind == 'LEDs' else 'capacitor', ' and body' if kind == 'capacitors' else '', lim))

sys.exit(1 if failures else 0)
