"""Script checks for SparkleShield.kicad_pcb (v5). Run with KiCad's Python.

Usage: <kicad python> scripts/verify.py [board.kicad_pcb]   (default: pcb/v5/SparkleShield.kicad_pcb)

1. Chain and pin mapping. The v3 chain is read from the v3 .brd (which LED's
   DOUT feeds which LED's DIN) and must be LED1 -> LED2 -> ... -> LED70. On v5,
   D(n) pin 1 (DOUT) shares a two-pad net with D(n+1) pin 4 (DIN) for
   n = 1..69; D1 DIN reaches SJ2 and the DI pad, D70 DOUT the DO pad; every
   LED pad's pin function matches led_geometry.PINS (1 DOUT, 2 VDD, 3 GND,
   4 DIN); every LED's pin 2 is on VCC and pin 3 on GND; SJ1, SJ2, JP1 and
   the Arduino pins are wired as on v3.
2. Positions against the v3 .brd, within 0.01 mm: D1..D70 at LED1..LED70,
   SJ1, SJ2, JP1, DI (TP1), DO (TP2), J1's origin and its 32 pads (v4's
   D8..SCL correction of +0.254 mm is the one expected difference).
3. Orientation: every LED on the front at layout.LED_ROT, legs along the
   column, DIN (pin 4) at the end facing the previous LED and DOUT (pin 1) at
   the end facing the next one, checked on the real pad positions.
4. Copper gaps between pads, on the real pad shapes: smallest gap between
   pads of neighbouring LEDs, inside one LED, and overall.
5. 3D model: each LED carries the bent-LED STEP with no extra offset, turn or
   scale, and each leg, placed from led_geometry.py through the model and
   footprint transforms, comes through the board at the centre of its own
   pad, with room in the drill.
6. Uno clearance: which through-hole pads sit over the Uno's USB-B shell and
   barrel jack in plan view, and the vertical room left under them with the
   headers J1 carries (tall XFCN header models: underside layout.STACK_GAP
   above the Uno PCB; anything else: layout.STACK_GAP_STD) for a
   lead trimmed to led_geometry.LEG_BELOW plus a layout.JOINT_EXTRA solder
   blob. Fails if that room is under CLEAR_MIN. The ordinary-header figure
   is printed for comparison.
   The decoupling caps are checked the same way: any cap over either part
   needs layout.CAP_H (body plus solder) + CLEAR_MIN of room; the plan-view
   margin of every cap is printed.
7. Supply copper (a report): width of the front VCC pour strip beside each
   column and of the top and bottom margins.
8. Optional decoupling caps: C1..C14 are 100 nF and C15 10 uF, all on the
   back, pad 1 on VCC and pad 2 on GND and nothing else; with every cap
   footprint (pads included) taken off a copy of the board, nothing is left
   unconnected, so no net depends on a cap. Header plastic: J1's pads are
   grouped into the four header pieces, each with a plan-view plastic
   rectangle (layout.HEADER_PLASTIC_W wide, half a pitch past the end pins);
   every cap pad and body must clear it by >= layout.CAP_PLASTIC_MIN.
Exits non-zero if a check fails.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew

import layout
import led_geometry as g

PROJ = layout.PROJ
BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(PROJ, 'SparkleShield.kicad_pcb')
X0, Y0, W, H = layout.X0, layout.Y0, layout.W, layout.H
POS_TOL = 0.01
CLEAR_MIN = 0.5   # vertical room required over the USB-B shell and barrel jack, mm
MODEL = '${KIPRJMOD}/SparkleShield.3dshapes/LED_WS2812D-F5_Zigzag.step'

board = pcbnew.LoadBoard(BOARD)
fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
failures = []


def check(ok, msg):
    print(('PASS ' if ok else 'FAIL ') + msg)
    if not ok:
        failures.append(msg)


def pad(ref, num):
    return fps[ref].FindPadByNumber(num)


def xy(v):
    """Board-relative mm of a VECTOR2I."""
    return pcbnew.ToMM(v.x) - X0, pcbnew.ToMM(v.y) - Y0


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


v3 = ET.parse(layout.V3_BRD).getroot()
V3_EL = {el.get('name'): el for el in v3.iter('element')}


def v3_pos(name):
    el = V3_EL[name]
    return float(el.get('x')), H - float(el.get('y'))


PIN = {name: str(num) for num, name in g.PINS.items()}   # DOUT 1, VDD 2, GND 3, DIN 4

# ---------------------------------------------------------------- 1. chain
print('== 1. chain and pin mapping')
# v3: APA106 pin 1 DIN, 4 DOUT. Every two-LED signal joins one LED's pin 4 to another's pin 1.
v3_next = {}
v3_di = v3_do = None
for sig in v3.iter('signal'):
    refs = [(c.get('element'), c.get('pad')) for c in sig.findall('contactref')]
    leds_ = {e: p for e, p in refs if e.startswith('LED')}
    others = {e for e, p in refs if not e.startswith('LED')}
    if len(refs) == 2 and len(leds_) == 2:
        src = next(e for e, p in leds_.items() if p == '4')
        dst = next(e for e, p in leds_.items() if p == '1')
        v3_next[int(src[3:])] = int(dst[3:])
    elif 'DI' in others and len(leds_) == 1:
        v3_di = (list(leds_.items())[0], others)
    elif 'DO' in others and len(leds_) == 1:
        v3_do = (list(leds_.items())[0], others)
check(v3_next == {n: n + 1 for n in range(1, 70)}, 'v3 chain is LED1 -> LED2 -> ... -> LED70 (read from the v3 .brd)')
check(v3_di == (('LED1', '1'), {'DI', 'SJ2'}) and v3_do == (('LED70', '4'), {'DO'}),
      'v3: DI + SJ2 -> LED1 DIN, LED70 DOUT -> DO')

pads_by_net = {}
for p in board.GetPads():
    pads_by_net.setdefault(p.GetNetname(), set()).add((p.GetParentFootprint().GetReference(), p.GetNumber()))
bad = []
for n in range(1, 70):
    a, b = pad('D%d' % n, PIN['DOUT']), pad('D%d' % (n + 1), PIN['DIN'])
    want = {('D%d' % n, PIN['DOUT']), ('D%d' % (n + 1), PIN['DIN'])}
    if a.GetNetname() != b.GetNetname() or pads_by_net[a.GetNetname()] != want:
        bad.append(n)
check(not bad, 'D(n) pin 1 DOUT -> D(n+1) pin 4 DIN, a two-pad net, for n=1..69' + (' (bad: %s)' % bad if bad else ''))
d1_din = pad('D1', PIN['DIN']).GetNetname()
check(pads_by_net[d1_din] == {('D1', PIN['DIN']), ('SJ2', '2'), ('TP1', '1')},
      'D1 pin 4 DIN = SJ2 pad 2 + DI pad (%s)' % d1_din)
d70_do = pad('D70', PIN['DOUT']).GetNetname()
check(pads_by_net[d70_do] == {('D70', PIN['DOUT']), ('TP2', '1')}, 'D70 pin 1 DOUT = DO pad (%s)' % d70_do)
bad = [(n, k, pad('D%d' % n, str(k)).GetPinFunction()) for n in range(1, 71) for k in g.PINS
       if pad('D%d' % n, str(k)).GetPinFunction() != g.PINS[k]]
check(not bad, 'every LED pad pin function matches led_geometry.PINS %s' % g.PINS + (' (bad: %s)' % bad[:5] if bad else ''))
bad = [n for n in range(1, 71) if pad('D%d' % n, PIN['VDD']).GetNetname() != 'VCC']
check(not bad, 'every LED pin 2 (VDD) on VCC' + (' (bad: %s)' % bad if bad else ''))
bad = [n for n in range(1, 71) if pad('D%d' % n, PIN['GND']).GetNetname() != 'GND']
check(not bad, 'every LED pin 3 (GND) on GND' + (' (bad: %s)' % bad if bad else ''))
check(pads_by_net[pad('SJ2', '1').GetNetname()] == {('SJ2', '1'), ('J1', '21')}, 'Arduino D6 -> SJ2 pad 1 (as v3)')
check(pads_by_net[pad('SJ1', '1').GetNetname()] == {('SJ1', '1'), ('J1', '5')}, 'Arduino 5V -> SJ1 pad 1 (as v3)')
check(pad('SJ1', '2').GetNetname() == 'VCC' and pad('JP1', '1').GetNetname() == 'VCC'
      and pad('JP1', '2').GetNetname() == 'GND', 'SJ1 pad 2 -> VCC, JP1 pin 1 VCC, pin 2 GND')
check(all(pad('J1', n).GetNetname() == 'GND' for n in ('6', '7', '29')), 'all three Arduino GND pins on GND')
used = {'5', '6', '7', '21', '29'}
bad = [p.GetNumber() for p in fps['J1'].Pads() if p.GetNumber() not in used and p.GetNetname()
       and not p.GetNetname().startswith('unconnected-')]
check(not bad, 'every other Arduino pin unconnected' + (' (bad: %s)' % bad if bad else ''))

# ---------------------------------------------------------------- 2. positions
print('== 2. positions against v3 (tolerance %.2f mm)' % POS_TOL)
worst = (0.0, None)
for n in range(1, 71):
    e = dist(xy(fps['D%d' % n].GetPosition()), v3_pos('LED%d' % n))
    worst = max(worst, (e, 'D%d' % n))
check(worst[0] <= POS_TOL, 'D1..D70 at v3 LED1..LED70 (worst %.6f mm, %s)' % worst)
for ref, name in (('J1', 'J1'), ('SJ1', 'SJ1'), ('SJ2', 'SJ2'), ('JP1', 'JP1'), ('TP1', 'DI'), ('TP2', 'DO')):
    e = dist(xy(fps[ref].GetPosition()), v3_pos(name))
    check(e <= POS_TOL, '%s at v3 %s (error %.6f mm)' % (ref, name, e))
# J1's pads against the v3 package (J1 sits at v3's origin, rotation 0).
pkg = next(p for p in v3.iter('package') if p.get('name') == 'UNO_R3_SHIELD_NOLABELS')
num = {'NC': 1, 'IOREF': 2, 'RES': 3, '3.3V': 4, '5V': 5, 'GND@0': 6, 'GND@1': 7, 'VIN': 8,
       'A0': 9, 'A1': 10, 'A2': 11, 'A3': 12, 'A4': 13, 'A5': 14, 'RX': 15, 'TX': 16,
       'D2': 17, 'D3': 18, 'D4': 19, 'D5': 20, 'D6': 21, 'D7': 22, 'D8': 23, 'D9': 24,
       'D10': 25, 'D11': 26, 'D12': 27, 'D13': 28, 'GND@2': 29, 'AREF': 30, 'SDA': 31, 'SCL': 32}
IOH_FIX = 4.064 - 3.81
same, moved = [], []
for q in pkg.findall('pad'):
    n = num[q.get('name')]
    want = (float(q.get('x')), H - float(q.get('y')))
    got = xy(pad('J1', str(n)).GetPosition())
    (moved if 23 <= n <= 32 else same).append(dist(got, (want[0], want[1] + (IOH_FIX if 23 <= n <= 32 else 0))))
check(len(same) == 22 and max(same) <= POS_TOL,
      'J1: 22 pads (power, analog, D0..D7) at the v3 positions (worst %.6f mm)' % max(same))
check(len(moved) == 10 and max(moved) <= POS_TOL,
      'J1: D8..SCL at v3 + 0.254 mm (the real Uno 4.064 mm D7-D8 gap, as v4; worst %.6f mm)' % max(moved))

# ---------------------------------------------------------------- 3. orientation
print('== 3. orientation')
bad = [n for n in range(1, 71) if fps['D%d' % n].IsFlipped()
       or abs((fps['D%d' % n].GetOrientationDegrees() - layout.LED_ROT + 180) % 360 - 180) > 1e-6]
check(not bad, 'all LEDs on the front at %d deg' % layout.LED_ROT + (' (bad: %s)' % bad if bad else ''))
bad = []
for n in range(1, 71):
    c = xy(fps['D%d' % n].GetPosition())
    pp = {k: xy(pad('D%d' % n, str(k)).GetPosition()) for k in g.PINS}
    up = (0.0, -1.0)    # the column runs down the board: the previous LED is above, the next below
    if n % 10 != 1:
        prev = xy(fps['D%d' % (n - 1)].GetPosition())
        up = ((prev[0] - c[0]) / dist(prev, c), (prev[1] - c[1]) / dist(prev, c))
    along = [(pp[k][0] - c[0]) * up[0] + (pp[k][1] - c[1]) * up[1] for k in (1, 2, 3, 4)]
    # Legs along the column: the pads spread 3 x pitch along it and 2 x JOG across it.
    across = [abs(-(pp[k][0] - c[0]) * up[1] + (pp[k][1] - c[1]) * up[0]) for k in (1, 2, 3, 4)]
    ok = (along[3] == max(along) and along[0] == min(along)          # DIN toward the previous LED, DOUT away
          and abs(max(along) - min(along) - 3 * g.LEG_PITCH) < 1e-3
          and all(abs(a - g.JOG) < 1e-3 for a in across))
    if not ok:
        bad.append(n)
check(not bad, 'every LED has its legs along the column, pin 4 DIN toward the previous LED, pin 1 DOUT '
      'toward the next' + (' (bad: %s)' % bad if bad else ''))
hops = [dist(xy(pad('D%d' % n, '1').GetPosition()), xy(pad('D%d' % (n + 1), '4').GetPosition()))
        for n in range(1, 70) if n % 10]
print('   in-column data hops (DOUT pad to next DIN pad): %.3f to %.3f mm, %d of them' % (min(hops), max(hops), len(hops)))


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


def pad_polys(p, layer):
    sps = pcbnew.SHAPE_POLY_SET()
    p.TransformShapeToPolygon(sps, layer, 0, pcbnew.FromMM(0.002), pcbnew.ERROR_INSIDE)
    out = []
    for i in range(sps.OutlineCount()):
        ol = sps.Outline(i)
        out.append([xy(ol.CPoint(k)) for k in range(ol.PointCount())])
    return out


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


CAPS = sorted((r for r in fps if r[0] == 'C' and r[1:].isdigit()), key=lambda r: int(r[1:]))


def cap_shapes(fp):
    """(description, plan polygon) of a cap's two back pads and its 3.2 x 1.6 mm 1206 body."""
    out = [('%s pad %s' % (fp.GetReference(), p.GetNumber()), poly) for p in fp.Pads()
           for poly in pad_polys(p, pcbnew.B_Cu)]
    a, b = xy(fp.FindPadByNumber('1').GetPosition()), xy(fp.FindPadByNumber('2').GetPosition())
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    L = dist(a, b)
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    v = (-u[1], u[0])
    out.append(('%s body' % fp.GetReference(),
                [(c[0] + i * 1.6 * u[0] + j * 0.8 * v[0], c[1] + i * 1.6 * u[1] + j * 0.8 * v[1])
                 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    return out


# ---------------------------------------------------------------- 4. pad gaps
print('== 4. copper gaps between pads')
items = []   # (net, ref, pad, polygon, bbox); every pad on F.Cu (all THT pads and the jumpers)
for p in board.GetPads():
    if p.IsOnLayer(pcbnew.F_Cu):
        for poly in pad_polys(p, pcbnew.F_Cu):
            items.append((p.GetNetname(), p.GetParentFootprint().GetReference(), p.GetNumber(), poly, bbox(poly)))
best = (float('inf'), None)       # pads of different nets, anywhere
best_nb = (float('inf'), None)    # pads of two different LEDs, any nets (a solder bridge risk either way)
best_in = (float('inf'), None)    # pads inside one LED
for i in range(len(items)):
    for j in range(i + 1, len(items)):
        A, B = items[i], items[j]
        if not near(A[4], B[4], 3.0):
            continue
        leds2 = A[1][0] == 'D' and B[1][0] == 'D'
        if A[0] == B[0] and not leds2:
            continue
        d = poly_dist(A[3], B[3])
        pair = ('%s.%s' % A[1:3], '%s.%s' % B[1:3])
        if A[0] != B[0]:
            best = min(best, (d, pair))
        if leds2:
            if A[1] == B[1]:
                best_in = min(best_in, (d, pair))
            else:
                best_nb = min(best_nb, (d, pair))
print('   min gap between pads of neighbouring LEDs: %.3f mm (%s - %s)' % (best_nb[0], *best_nb[1]))
print('   min gap between pads inside one LED: %.3f mm (%s - %s)' % (best_in[0], *best_in[1]))
print('   min gap between pads of different nets: %.3f mm (%s - %s)' % (best[0], *best[1]))
check(best_nb[0] >= 0.2 and best_in[0] >= 0.2 and best[0] >= 0.2, 'every pad-pad gap >= 0.2 mm (the board minimum)')

# ---------------------------------------------------------------- 5. 3D model legs
print('== 5. 3D model legs')


def model_to_board(fp, mdl, X, Y):
    """A point of the model (KiCad model frame: x right, y up) to board-relative mm."""
    sx, sy = mdl.m_Scale.x, mdl.m_Scale.y
    a = math.radians(mdl.m_Rotation.z)
    X, Y = X * sx, Y * sy
    X, Y = X * math.cos(a) - Y * math.sin(a), X * math.sin(a) + Y * math.cos(a)
    fx, fy = X + mdl.m_Offset.x, -(Y + mdl.m_Offset.y)   # footprint frame, y down
    if fp.IsFlipped():
        fx = -fx
    t = math.radians(fp.GetOrientationDegrees())         # counter-clockwise on screen
    c = xy(fp.GetPosition())
    return c[0] + fx * math.cos(t) + fy * math.sin(t), c[1] - fx * math.sin(t) + fy * math.cos(t)


# Where make_bent_led.py puts each leg where it passes through the board: at
# the footprint pad position, model y being footprint y turned over.
LEG_AT = {k: (x, -y) for k, (x, y) in g.pad_positions().items()}
room = g.DRILL / 2 - math.hypot(g.LEG_T, g.LEG_T) / 2   # leg corner to drill wall when centred
bad, worst = [], (0.0, None)
for n in range(1, 71):
    fp = fps['D%d' % n]
    models = list(fp.Models())
    if len(models) != 1 or models[0].m_Filename != MODEL:
        bad.append((n, 'model %s' % [m.m_Filename for m in models]))
        continue
    mdl = models[0]
    if (mdl.m_Rotation.x, mdl.m_Rotation.y) != (0, 0):
        bad.append((n, 'model tilted'))
        continue
    for k, (X, Y) in LEG_AT.items():
        e = dist(model_to_board(fp, mdl, X, Y), xy(pad('D%d' % n, str(k)).GetPosition()))
        worst = max(worst, (e, 'D%d pin %d' % (n, k)))
        if e > room:
            bad.append((n, 'pin %d leg %.3f mm off its pad' % (k, e)))
check(not bad, 'every LED leg comes through the centre of its own pad (worst %.6f mm, %s; a leg fits '
      'the %.1f mm drill with %.3f mm to spare)' % (worst[0], worst[1], g.DRILL, room)
      + (' (bad: %s)' % bad[:5] if bad else ''))
check(worst[0] <= POS_TOL, 'leg-to-pad error <= %.2f mm' % POS_TOL)

# ---------------------------------------------------------------- 6. Uno clearance
print('== 6. over the Uno')
joint = g.LEG_BELOW + layout.JOINT_EXTRA   # lowest point of a through-hole joint under the board
hdr_models = [m.m_Filename for m in fps['J1'].Models()]
tall = len(hdr_models) == 4 and all('XFCN_PZ254V-21' in f for f in hdr_models)
stack = layout.STACK_GAP if tall else layout.STACK_GAP_STD
print('   J1 headers: %s; shield underside %.2f mm above the Uno PCB (%.2f mm with an ordinary header)'
      % ('tall XFCN PZ254V-21 (6.0 mm insulator)' if tall else 'NOT the tall header: %s' % hdr_models,
         stack, layout.STACK_GAP_STD))
print('   lowest point of a through-hole joint: lead trimmed to %.1f mm + %.1f mm solder = %.1f mm below the board'
      % (g.LEG_BELOW, layout.JOINT_EXTRA, joint))


def key(r):
    return (r.rstrip('0123456789'), int(r[len(r.rstrip('0123456789')):] or 0))


for kname, (x0, y0, x1, y1), h in (('USB-B shell', layout.USB_KEEPOUT, layout.USB_H),
                                   ('barrel jack', layout.JACK_KEEPOUT, layout.JACK_H)):
    K = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    over = {}
    for p in board.GetPads():
        if not p.HasHole():
            continue
        if any(plan_dist(poly, K) == 0.0 for poly in pad_polys(p, pcbnew.B_Cu)):
            ref = p.GetParentFootprint().GetReference()
            over.setdefault(ref, []).append(p.GetNumber())
    print('   %s (%.1f mm tall; x %.2f..%.2f, y %.2f..%.2f): %d pads over it: %s' % (
        kname, h, x0, x1, y0, min(y1, H), sum(len(v) for v in over.values()),
        ', '.join('%s (pin %s)' % (r, ','.join(sorted(over[r]))) for r in sorted(over, key=key))))
    bare = stack - h
    room = bare - joint
    print('      room: bare board %.2f mm, bare lead tip %.2f mm, joint with solder %.2f mm '
          '(ordinary header: joint %.2f mm)' % (bare, bare - g.LEG_BELOW, room, layout.STACK_GAP_STD - h - joint))
    check(not over or room >= CLEAR_MIN, 'joints over the %s clear it by %.2f mm (>= %.1f mm)' % (kname, room, CLEAR_MIN))
    cap_rows = sorted((plan_dist(poly, K), d) for ref in CAPS for d, poly in cap_shapes(fps[ref]))
    cap_over = sorted(set(d.split(' ')[0] for m, d in cap_rows if m == 0.0), key=lambda r: int(r[1:]))
    cap_room = bare - layout.CAP_H
    print('      caps: %s over it; nearest in plan view %.2f mm (%s); a cap over it would have %.2f mm '
          '(%.1f mm bare - %.1f mm cap and solder)' % (', '.join(cap_over) or 'none',
                                                       cap_rows[0][0], cap_rows[0][1], cap_room, bare, layout.CAP_H))
    check(not cap_over or cap_room >= CLEAR_MIN, 'capacitors over the %s clear it by %.2f mm (>= %.1f mm)%s' % (
        kname, cap_room, CLEAR_MIN, '' if cap_over else ' (none over it)'))

# ---------------------------------------------------------------- 7. supply copper (report)
print('== 7. front VCC pour widths (report)')
vcc_zone = next(z for z in board.Zones() if z.GetNetname() == 'VCC' and z.GetLayer() == pcbnew.F_Cu)
fill = vcc_zone.GetFilledPolysList(pcbnew.F_Cu)


def filled(x, y):
    return fill.Contains(pcbnew.VECTOR2I_MM(X0 + x, Y0 + y))


def run(x, y, dx, dy, step=0.01, limit=8.0):
    """Length of the filled run through (x, y) along (dx, dy)."""
    if not filled(x, y):
        return 0.0
    n = 0
    tot = 0.0
    for sgn in (1, -1):
        t = step
        while t < limit and filled(x + sgn * dx * t, y + sgn * dy * t):
            t += step
        tot += t
        n += 1
    return tot - step


cols = sorted(set(round(xy(fps['D%d' % n].GetPosition())[0], 3) for n in range(1, 71)))
rows = sorted(set(round(xy(fps['D%d' % n].GetPosition())[1], 3) for n in range(1, 71)))
# Strip on the right of each column: measured across, level with the VDD pad
# and with the DIN pad of every LED (where the pads narrow it most).
widths = []
for c in cols:
    widths.append(min(run(c + 2.75, r + dy, 1, 0) for r in rows for dy in (-g.LEG_PITCH * 1.5, g.LEG_PITCH / 2)))
print('   VCC strip right of each column (beside its VDD pads), narrowest across: %s mm'
      % ', '.join('%.2f' % w for w in widths))
do_c = xy(fps['TP2'].GetPosition())
xs = [x / 10.0 for x in range(30, 540)]
span = [x for x in xs if cols[0] + 2.2 <= x <= cols[-1] + 2.2]     # from column 1's VDD pads to column 7's
top = min((run(x, 1.2, 0, 1), x) for x in span)
bot = min((run(x, 68.2, 0, 1), x) for x in span if abs(x - do_c[0]) > 1.6)
print('   top margin, narrowest height between column 1 and column 7: %.2f mm at x %.1f' % top)
print('   bottom margin, narrowest height away from the DO pad: %.2f mm at x %.1f (at the DO pad, x %.2f, '
      'the pour passes above the pad into the gap between columns 6 and 7)' % (bot[0], bot[1], do_c[0]))
amps = 70 * layout.LED_MAX_MA / 1000.0
print('   full white: %d LEDs x %d mA = %.2f A in total, %.2f A per column' % (
    70, layout.LED_MAX_MA, amps, amps / 7))

# ---------------------------------------------------------------- 8. decoupling caps
print('== 8. optional decoupling caps')
vals = {r: fps[r].GetValue() for r in CAPS}
want = {'C%d' % i: '100nF' for i in range(1, layout.NUM_SMALL_CAPS + 1)}
want['C%d' % (layout.NUM_SMALL_CAPS + 1)] = '10uF'
check(vals == want, '%d x 100nF (C1..C%d) and 1 x 10uF (C%d)' % (
    layout.NUM_SMALL_CAPS, layout.NUM_SMALL_CAPS, layout.NUM_SMALL_CAPS + 1)
    + ('' if vals == want else ' (got %s)' % vals))
bad = [r for r in CAPS if not fps[r].IsFlipped()]
check(not bad, 'every cap on the back' + (' (bad: %s)' % bad if bad else ''))
bad = [r for r in CAPS if pad(r, '1').GetNetname() != 'VCC' or pad(r, '2').GetNetname() != 'GND'
       or len(list(fps[r].Pads())) != 2]
check(not bad, 'every cap pad 1 on VCC, pad 2 on GND, and nothing else' + (' (bad: %s)' % bad if bad else ''))
def header_pieces(fp):
    """J1's pads grouped into the header pieces: runs of pins at one pitch in a column (as v4)."""
    cols_ = {}
    for p in fp.Pads():
        c = xy(p.GetPosition())
        cols_.setdefault(round(c[0], 3), []).append((c[1], int(p.GetNumber())))
    pieces = []
    for x, pins in sorted(cols_.items()):
        pins.sort()
        run_ = [pins[0]]
        for pin in pins[1:]:
            if pin[0] - run_[-1][0] > layout.HEADER_PITCH + 0.01:
                pieces.append((x, run_))
                run_ = [pin]
            else:
                run_.append(pin)
        pieces.append((x, run_))
    out = []
    for x, run_ in pieces:
        hw = layout.HEADER_PLASTIC_W / 2
        y0, y1 = run_[0][0] - layout.HEADER_PITCH / 2, run_[-1][0] + layout.HEADER_PITCH / 2
        nums = sorted(n for _, n in run_)
        out.append(('%d-pin piece (J1 pads %d-%d)' % (len(run_), nums[0], nums[-1]),
                    [(x - hw, y0), (x + hw, y0), (x + hw, y1), (x - hw, y1)]))
    return out


pieces = header_pieces(fps['J1'])
check(sorted(int(n.split('-')[0]) for n, _ in pieces) == [6, 8, 8, 10], 'J1 splits into 8, 10, 6 and 8 pin header pieces')
per_cap = {}
for ref in CAPS:
    for d, poly in cap_shapes(fps[ref]):
        per_cap[ref] = min(per_cap.get(ref, (float('inf'), None)), min((plan_dist(poly, P), d + ' to the ' + pn)
                                                                         for pn, P in pieces))
worst = min(per_cap.values())
print('   header plastic, plan-view gap per cap (pads and body): %s' % ', '.join(
    '%s %.2f' % (r, per_cap[r][0]) for r in CAPS))
check(worst[0] >= layout.CAP_PLASTIC_MIN, 'every cap pad and body clears the header plastic by >= %.1f mm '
      '(min %.3f mm, %s)' % (layout.CAP_PLASTIC_MIN, worst[0], worst[1]))

# No net may depend on a cap: take every cap footprint, pads included, off a
# copy of the board and let kicad-cli's DRC count what is left unconnected.
# (pcbnew's own connectivity object is not usable from this Python.) The
# copy keeps the saved zone fill, and the cap stubs left dangling are expected
# and only counted. It runs last: loading a second board invalidates the first
# board's footprints in this Python.
nocaps_dir = os.path.join(PROJ, 'build', 'nocaps')
os.makedirs(nocaps_dir, exist_ok=True)
nocaps = os.path.join(nocaps_dir, 'SparkleShield.kicad_pcb')
for f in ('SparkleShield.kicad_pro', 'SparkleShield.kicad_dru'):
    if os.path.exists(os.path.join(PROJ, f)):
        shutil.copy(os.path.join(PROJ, f), nocaps_dir)
bare_board = pcbnew.LoadBoard(BOARD)
for ref in CAPS:
    bare_board.Remove(bare_board.FindFootprintByReference(ref))
bare_board.Save(nocaps)
report = os.path.join(nocaps_dir, 'drc.json')
if os.path.exists(report):
    os.remove(report)
subprocess.run(['kicad-cli', 'pcb', 'drc', '--severity-all', '--format', 'json', '-o', report, nocaps],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
drc = json.load(open(report))
left = len(drc['unconnected_items'])
kinds = {}
for v in drc['violations']:
    # The copy sits outside the project, so its footprints cannot be looked up in the library.
    if v['type'] != 'lib_footprint_issues':
        kinds[v['type']] = kinds.get(v['type'], 0) + 1
print('   board with no caps: DRC %s' % (', '.join('%s x%d' % kv for kv in sorted(kinds.items())) or 'clean'))
check(left == 0, 'with every cap footprint (pads too) taken off, %d items unconnected (no net depends on a cap)' % left)


print('== %s' % ('ALL CHECKS PASS' if not failures else '%d CHECK(S) FAILED' % len(failures)))
sys.exit(1 if failures else 0)
