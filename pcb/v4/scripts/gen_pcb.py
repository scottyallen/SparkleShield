"""Generate SparkleShield.kicad_pcb (v4, SK6812 MINI-E reverse mount) with pcbnew.

Usage (from the project directory, pcb/v4 or pcb/v4-long):
    kicad-cli sch export netlist --format kicadxml -o build/netlist.xml SparkleShield.kicad_sch
    [SS_VARIANT=v4-long] <kicad python> scripts/gen_pcb.py build/netlist.xml

Coordinates below are board-relative in mm, x right and y down from the base v4
board's top-left corner. v3 (Eagle) positions map as  x = eagle_x,  y = 69.85 - eagle_y.
In the long variant (layout.GRID_SHIFT > 0) the outline grows upward to
y = -BOARD_EXT and the LED grid, with everything routed off it, moves up by
GRID_SHIFT; the headers, JP1 and the USB end of the board stay where they are.
"""
import math
import os
import sys
import xml.etree.ElementTree as ET

import pcbnew

import layout

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = layout.PROJ
OUT = os.path.join(PROJ, 'SparkleShield.kicad_pcb')
LOCAL_LIB = os.path.join(PROJ, 'SparkleShield.pretty')
STOCK = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'

X0, Y0 = 100.0, 50.0          # page position of the board's top-left corner
W, H = 55.88, 69.85           # v3 board outline
S = layout.GRID_SHIFT         # LED grid moved this far toward the D0 end (-y)
T = -layout.BOARD_EXT         # top edge of the outline (0 for the base v4)
LONG = layout.LONG
CORNER_R = 2.54
PITCH = 6.35
COL_X = [8.89 + PITCH * c for c in range(7)]
ROW_Y = [6.35 - S + PITCH * k for k in range(10)]   # LED1 (eagle y 63.5) is the top row
LED_ROT = 225                 # DOUT of each LED faces DIN of the LED below it

W_DATA = 0.25
W_GND = 0.4
W_CAP = 0.5
W_5V = 0.8
VIA_D, VIA_DRILL = 0.6, 0.3

# Front-side column-return channel: centre line this far right of a column's
# LED centres, i.e. hugging that column's holes so the GND pour keeps a corridor
# between the trace and the next column's holes. Filled in from the real
# cutout once the first LED is placed.
CHANNEL_DX = None
TOP_RUN_Y = 3.4 - S          # front horizontal from channel to the next column's top via
BOT_RUN_Y = 66.55 - S         # front horizontal from a column's bottom via to the channel
# LED GND via, relative to the LED centre: beside the GND pad, as far from the
# next column's cutout as the front channel allows, so the back VCC pour keeps
# a neck between via and cutout. (With the stock cutout it sat just outside the
# pad's long side, 0.27 mm from it, at (3.55, -1.10), leaving a ~0.4 mm neck.)
# Without that neck each GND stub cuts the VCC strip between two columns and
# every LED's VDD pad ends up on its own island.
# With the toleranced cutout (layout.LED_CUT_*) the next column's cutout is
# 0.25 mm nearer, so the via sits higher up beside the GND pad, where that
# cutout falls away: (3.65, -1.55) keeps a VCC neck of about 0.26 mm and
# 0.27 mm to the front return trace, but is only about 0.03 mm from the GND pad
# (same net; the via is tented). Column 7 has no next column, and the higher
# spot would come within 0.18 mm of the right header pads, so it keeps the old one.
GND_VIA_DX, GND_VIA_DY = 3.65, -1.55
GND_VIA7_DX, GND_VIA7_DY = 3.55, -1.10
# Front return trace: this far past the copper-to-cutout clearance, so the GND
# corridor to the next column's cutouts (about 0.25 mm at the narrowest) stays open.
CHANNEL_MARGIN = 0.02
# Top return via: this far right of the next column's centre, clear of its top cutout.
TOP_VIA_DX = 0.55


def mm(x, y):
    return pcbnew.VECTOR2I_MM(X0 + x, Y0 + y)


def rel(v):
    return pcbnew.ToMM(v.x) - X0, pcbnew.ToMM(v.y) - Y0


board = pcbnew.NewBoard(OUT)
netlist = ET.parse(sys.argv[1]).getroot()

nets = {}
pad_net = {}
for n in netlist.iter('net'):
    name = n.get('name')
    if name.startswith('unconnected-('):
        name = name.replace('/', '{slash}')
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni
    for node in n.iter('node'):
        pad_net[(node.get('ref'), node.get('pin'))] = name
comps = {c.get('ref'): c for c in netlist.iter('comp')}
VCC, GND = nets['VCC'], nets['GND']


def place(ref, pos, rot=0, back=False):
    comp = comps[ref]
    lib, name = comp.findtext('footprint').split(':')
    path = LOCAL_LIB if lib == 'SparkleShield' else os.path.join(STOCK, lib + '.pretty')
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(comp.findtext('value'))
    fp.SetPath(pcbnew.KIID_PATH('/' + comp.findtext('tstamps')))
    fp.SetSheetname('SparkleShield')
    fp.SetSheetfile('SparkleShield.kicad_sch')
    desc = comp.findtext('description')
    if desc:
        fp.GetField(pcbnew.FIELD_T_DESCRIPTION).SetText(desc)
    ds_url = comp.findtext('datasheet')
    if ds_url and ds_url != '~':
        fp.GetField(pcbnew.FIELD_T_DATASHEET).SetText(ds_url)
    for f in comp.iter('field'):
        if f.get('name') not in ('Footprint', 'Datasheet', 'Description'):
            fp.SetField(f.get('name'), f.text or '')
            fld = fp.GetField(f.get('name'))
            fld.SetVisible(False)
            fld.SetLayer(pcbnew.F_Fab)
    board.Add(fp)
    fp.SetPosition(mm(*pos))
    if back:
        fp.Flip(mm(*pos), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        net = pad_net.get((ref, pad.GetNumber()))
        if net:
            pad.SetNet(nets[net])
    return fp


def place_toward(ref, pos, back, pad1_dir):
    """Place a 2-pad part choosing the rotation that puts pad 1 toward pad1_dir."""
    best = None
    for rot in (0, 90, 180, 270):
        fp = place(ref, pos, rot, back)
        p1 = pad_pos(fp, '1')
        score = (p1[0] - pos[0]) * pad1_dir[0] + (p1[1] - pos[1]) * pad1_dir[1]
        if best is None or score > best[0]:
            best = (score, rot)
        board.Remove(fp)
    return place(ref, pos, best[1], back)


def pad_pos(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            return rel(p.GetPosition())
    raise KeyError((fp.GetReference(), num))


def track(pts, width, layer, net):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(mm(*a))
        t.SetEnd(mm(*b))
        t.SetWidth(pcbnew.FromMM(width))
        t.SetLayer(layer)
        t.SetNet(net)
        board.Add(t)


def via(pos, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(mm(*pos))
    v.SetWidth(pcbnew.FromMM(VIA_D))
    v.SetDrill(pcbnew.FromMM(VIA_DRILL))
    v.SetNet(net)
    board.Add(v)
    return v


def text(s_, pos, size, layer, rot=0, thick=None, justify=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s_)
    t.SetPosition(mm(*pos))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I_MM(size, size))
    t.SetTextThickness(pcbnew.FromMM(thick or max(layout.SILK_W, size * 0.15)))
    t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    if justify is not None:
        t.SetHorizJustify(justify)
    board.Add(t)
    return t


def edge_line(a, b):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(mm(*a))
    s.SetEnd(mm(*b))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    board.Add(s)


def edge_arc(start, mid, end):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(mm(*start), mm(*mid), mm(*end))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    board.Add(s)


# ---------------------------------------------------------------- outline
r = CORNER_R
k = r * (1 - math.sqrt(0.5))
edge_line((r, T), (W - r, T))
edge_line((W, T + r), (W, H - r))
edge_line((W - r, H), (r, H))
edge_line((0, H - r), (0, T + r))
edge_arc((W - r, T), (W - k, T + k), (W, T + r))
edge_arc((W, H - r), (W - k, H - k), (W - r, H))
edge_arc((r, H), (k, H - k), (0, H - r))
edge_arc((0, T + r), (k, T + k), (r, T))

# ---------------------------------------------------------------- LEDs
leds = {}
for c in range(7):
    for kk in range(10):
        n = c * 10 + kk + 1
        fp = place('D%d' % n, (COL_X[c], ROW_Y[kk]), LED_ROT, back=True)
        fp.Reference().SetVisible(False)
        leds[n] = fp

# Hole extent to the right of an LED centre, from the real Edge.Cuts cutout.
d1 = leds[1]
hole_right = max(rel(g.GetBoundingBox().GetEnd())[0] for g in d1.GraphicalItems()
                 if g.GetLayer() == pcbnew.Edge_Cuts) - COL_X[0]
CHANNEL_DX = round(hole_right + layout.COPPER_EDGE + W_DATA / 2 + CHANNEL_MARGIN, 3)

# ---------------------------------------------------------------- other parts
j1 = place('J1', (0, H))
j1.Reference().SetVisible(False)
j1.Value().SetVisible(False)
jp1 = place('JP1', (53.975, 62.865), 270)         # pin 1 above pin 2, wire entries face the edge
jp1.Reference().SetVisible(False)
jp1.Value().SetVisible(False)
tp1 = place('TP1', (3.175, 3.175 - S))
# DO pad: base v4 keeps the v3 spot below column 6. In the long variant that
# spot would sit over the barrel jack, so DO goes to the right edge strip,
# reached on the front from the via under D70.
TP2_POS = (54.6, 55.8) if LONG else (43.18, 68.58)
tp2 = place('TP2', TP2_POS)
for fp in (tp1, tp2):
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
# SJ1: base v4 keeps the v3 spot by JP1. The long variant puts it right beside
# the 5V header pin, off the barrel jack, which also makes /ARD_5V 2 mm long.
if LONG:
    sj1 = place_toward('SJ1', (54.4, 33.6), True, (0, -1))  # pad 1 (Arduino 5V) up
else:
    sj1 = place_toward('SJ1', (52.39, 60.0), True, (1, 0))  # pad 1 (Arduino 5V) right
sj2 = place_toward('SJ2', (5.5, 3.175 - S), True, (0, 1))  # pad 1 (D6) down
for fp in (sj1, sj2):
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)

# (ref, centre, pad1 direction, GND via offset from pad 2, ref text position[, text angle])
# The top GND vias sit toward the board edge so the back VCC pour can pass
# between them and the column-return vias: that is how the VCC strips between
# columns join up.
# No cap sits on the USB end margin: it lies over the Uno's USB-B shell and
# barrel jack, and it is the main VCC feed from JP1 to the columns (caps and
# their GND vias there pinched it to about 0.5 mm). C7-C12 moved to the edge
# strips and the top right corner instead. The vertical edge-strip caps have
# pad 1 (VCC) up, toward where the strip meets the main pour.
caps = []
for i, c in enumerate(range(1, 7)):
    cap_x = COL_X[c] - 2.1
    caps.append(('C%d' % (i + 1), (cap_x, 1.25 - S), (-1, 0), (1.4, -0.3), (cap_x + 0.7, 3.15 - S)))
# Only one cap fits beside each header: two in the same strip wall off the
# VCC pour between them.
# The header plastic sits on the back too (2.54 mm wide, x 2.54..5.08 on the
# left and 50.8..53.34 on the right) and every cap pad and body must stay
# layout.CAP_PLASTIC_MIN (0.5 mm) from it, which verify.py and a custom DRC rule
# check. The edge strips beside the plastic are only 2.54 mm wide, so the caps
# there (C7, C13, C14) have 1.6 mm wide pads (layout.NARROW_CAPS) and sit at
# x = EDGE_CAP_X from the edge: 0.56 mm from the plastic, 0.38 mm from the edge.
EDGE_CAP_X = 1.18
# The edge-strip caps (C7, C13, C14) have their refs turned along the strip,
# above the cap: at 1.0 mm high a horizontal ref is wider than the strip and
# would come within 0.15 mm of the header pad beside it.
caps.append(('C7', (W - EDGE_CAP_X, 10.0), (0, -1), (0, 1.4), (W - EDGE_CAP_X, 6.1), 90))  # beside A4/A3
caps.append(('C9', (52.85, 52.1), (0, -1), (0, 1.4), (54.75, 52.1), 90))  # right strip below C15
# Left strip below the D8-SCL header: GND vias beside pad 2 so the caps stack.
# C10 starts 0.6 mm below the end of the header plastic (y 52.32); C11 and C8
# follow with the same 0.55 mm pad gaps as before (any less and the courtyards
# overlap), so the whole stack is 0.6 mm lower.
caps.append(('C10', (1.6, 55.1), (0, -1), (1.5, 0.2), (4.2, 54.1), 90))
if LONG:
    caps.append(('C11', (1.6, 0.0), (0, -1), (0, 1.4), (3.5, 0.0), 90))     # left strip above the header
    caps.append(('C8', (54.35, -3.0), (0, -1), (0, 1.4), (54.4, -6.0)))    # top right, beside column 7
else:
    caps.append(('C11', (1.6, 60.1), (0, -1), (1.5, 0.2), (4.2, 59.1), 90))
    caps.append(('C8', (1.6, 65.1), (0, -1), (1.5, 0.2), (4.2, 64.1), 90))
caps.append(('C12', (51.4, 1.25 - S), (-1, 0), (-0.2, 1.55), (51.4, 3.15 - S)))  # top right corner
caps.append(('C13', (EDGE_CAP_X, 10.0), (0, -1), (0, 1.4), (EDGE_CAP_X, 6.1), 90))
caps.append(('C14', (EDGE_CAP_X, 36.0), (0, -1), (0, 1.4), (EDGE_CAP_X, 32.1), 90))
# Below the power header (plastic ends at y 43.18), 0.7 mm clear of it.
caps.append(('C15', (52.85, 46.1), (0, -1), (0, 1.4), (54.75, 46.1), 90))   # also named in the legend
for cap in caps:
    ref, pos, d, voff, tpos = cap[:5]
    trot = cap[5] if len(cap) > 5 else 0
    fp = place_toward(ref, pos, True, d)
    # No room beside the pads: the ref goes in the nearest free spot and the
    # values go in a legend.
    fp.Value().SetVisible(False)
    ref_t = fp.Reference()
    if tpos is None:
        ref_t.SetVisible(False)
    else:
        ref_t.SetTextSize(pcbnew.VECTOR2I_MM(layout.SILK_H, layout.SILK_H))
        ref_t.SetTextThickness(pcbnew.FromMM(layout.SILK_W))
        ref_t.SetTextAngleDegrees(trot)
        ref_t.SetPosition(mm(*tpos))
    p2 = pad_pos(fp, '2')
    vpos = (p2[0] + voff[0], p2[1] + voff[1])
    via(vpos, GND)
    track([p2, vpos], W_CAP, pcbnew.B_Cu, GND)

# ---------------------------------------------------------------- data chain
for c in range(7):
    for kk in range(9):
        n = c * 10 + kk + 1
        a, b = pad_pos(leds[n], '4'), pad_pos(leds[n + 1], '2')
        track([a, b], W_DATA, pcbnew.B_Cu, leds[n].FindPadByNumber('4').GetNet())

# Column returns: bottom of column c -> top of column c+1, on the front.
for c in range(6):
    n, m = c * 10 + 10, c * 10 + 11
    net = leds[n].FindPadByNumber('4').GetNet()
    cx, nx = COL_X[c], COL_X[c + 1]
    vb, vt = (cx - 0.6, BOT_RUN_Y), (nx + TOP_VIA_DX, TOP_RUN_Y)
    via(vb, net)
    via(vt, net)
    track([pad_pos(leds[n], '4'), vb], W_DATA, pcbnew.B_Cu, net)
    ch = cx + CHANNEL_DX
    track([vb, (ch, BOT_RUN_Y), (ch, TOP_RUN_Y), vt], W_DATA, pcbnew.F_Cu, net)
    track([vt, pad_pos(leds[m], '2')], W_DATA, pcbnew.B_Cu, net)

# LED GND: short back stub to a via beside the pad, into the front GND pour.
for n, fp in leds.items():
    c = (n - 1) // 10
    cx, cy = rel(fp.GetPosition())
    dx, dy = (GND_VIA7_DX, GND_VIA7_DY) if c == 6 else (GND_VIA_DX, GND_VIA_DY)
    vpos = (cx + dx, cy + dy)
    via(vpos, GND)
    track([pad_pos(fp, '1'), vpos], W_GND, pcbnew.B_Cu, GND)

# D6 -> SJ2 -> DI: front channel between the left header and column 1.
d6 = nets[pad_net[('J1', '21')]]
d6_pad = pad_pos(j1, '21')
v_d6 = (5.6, 5.4 - S)
track([d6_pad, (5.6, d6_pad[1]), v_d6], W_DATA, pcbnew.F_Cu, d6)
via(v_d6, d6)
track([v_d6, pad_pos(sj2, '1')], W_DATA, pcbnew.B_Cu, d6)
di = nets[pad_net[('D1', '2')]]
sj2_b = pad_pos(sj2, '2')
track([sj2_b, pad_pos(tp1, '1')], W_DATA, pcbnew.B_Cu, di)
track([sj2_b, (sj2_b[0] + 0.9, 1.6 - S), (9.8, 1.6 - S), pad_pos(leds[1], '2')], W_DATA, pcbnew.B_Cu, di)

# D70 DOUT -> DO wire pad. Dropped to the front right away, like the column
# returns, so the back VCC pour can pass under column 7 to reach the strip
# between columns 6 and 7 (the DO pad sits too close to the edge to go round).
do = nets[pad_net[('D70', '4')]]
v_do = (COL_X[6] - 0.6, BOT_RUN_Y)
via(v_do, do)
track([pad_pos(leds[70], '4'), v_do], W_DATA, pcbnew.B_Cu, do)
if LONG:
    # Along under D70's cutout (0.6 mm clear of it), then up to the edge pad.
    track([v_do, (51.0, v_do[1]), pad_pos(tp2, '1')], W_DATA, pcbnew.F_Cu, do)
else:
    track([v_do, pad_pos(tp2, '1')], W_DATA, pcbnew.F_Cu, do)

ard5 = nets[pad_net[('J1', '5')]]
p5 = pad_pos(j1, '5')
s1 = pad_pos(sj1, '1')
if LONG:
    # Arduino 5V -> SJ1 right beside the pin, on the back.
    track([p5, (s1[0], p5[1]), s1], W_5V, pcbnew.B_Cu, ard5)
else:
    # Arduino 5V -> SJ1 along the right edge, on the back.
    track([p5, (54.9, p5[1]), (54.9, s1[1]), s1], W_5V, pcbnew.B_Cu, ard5)

# ---------------------------------------------------------------- pours
for layer, net in ((pcbnew.F_Cu, GND), (pcbnew.B_Cu, VCC)):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetZoneName('GND front' if net is GND else 'VCC back')
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0, T), (W, T), (W, H), (0, H)):
        ol.Append(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))
    z.SetLocalClearance(pcbnew.FromMM(layout.POUR_CLEARANCE))
    z.SetMinThickness(pcbnew.FromMM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.3))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)

if LONG:
    # No back copper at all over the USB-B shell (+1 mm): it is grounded metal
    # 11.0 mm tall and the shield's underside sits 11.04 mm up, so they touch in
    # practice. The barrel jack is plastic on top (10.7 mm) and keeps the
    # solder-masked VCC pour, which is the main feed from JP1 to the columns.
    ux0, uy0, ux1, uy1 = layout.USB_KEEPOUT
    m = layout.KEEPOUT_MARGIN
    ka = pcbnew.ZONE(board)
    ka.SetIsRuleArea(True)
    ka.SetLayer(pcbnew.B_Cu)
    ka.SetZoneName('USB-B shell keep-out')
    ka.SetDoNotAllowZoneFills(True)
    ka.SetDoNotAllowTracks(True)
    ka.SetDoNotAllowVias(True)
    ka.SetDoNotAllowPads(True)
    ka.SetDoNotAllowFootprints(False)
    ol = ka.Outline()
    ol.NewOutline()
    for x, y in ((ux0 - m, uy0 - m), (ux1 + m, uy0 - m), (ux1 + m, H + 1), (ux0 - m, H + 1)):
        ol.Append(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))
    board.Add(ka)

# ---------------------------------------------------------------- silkscreen
F, B = pcbnew.F_SilkS, pcbnew.B_SilkS
SH = layout.SILK_H
text('DI', (3.4, 1.1 - S), SH, F)
text('DI', (3.4, 1.1 - S), SH, B)
text('SJ2', (5.9, 0.95 - S), SH, B)
text('Ext 5V', (51.2, 64.1), SH, B, 90)
text('+', (52.3, 62.865), SH, B)
text('-', (52.3, 65.405), SH, B)
if LONG:
    # The new strip at the USB end carries nothing on the back but copper
    # and silkscreen, so the title and the back legends live there.
    text('Sparkle Shield', (28.0, 62.0), 2.0, F, 0, 0.3)
    text('by Scotty Allen', (28.0, 65.2), 1.2, F)
    text('CC-BY-SA   v4 long', (28.0, 67.6), 1.0, F)
    text('DO', (54.6, 57.6), SH, F)
    text('DO', (54.6, 57.6), SH, B)
    text('SJ1', (54.6, 36.4), SH, B, 90)
    # Back legends between the USB-B keep-out (bare board) and the barrel jack.
    text('Solder all the things!', (32.4, 62.4), 1.2, B, 0, 0.2)
    text('C1-14 100nF   C15 10uF', (32.4, 65.4), 1.0, B)
else:
    text('Sparkle Shield', (51.3, 51.4), 1.2, F, 90, 0.2)
    text('by Scotty Allen', (53.1, 51.4), SH, F, 90)
    text('CC-BY-SA   v4', (54.75, 51.4), SH, F, 90)
    text('DO', (41.1, 68.7), SH, F)
    text('DO', (41.1, 68.7), SH, B)
    text('SJ1', (52.4, 58.3), SH, B)
    # The USB end margin is free of caps now, so the back legends go there.
    # At 1.0 mm high the two only just fit side by side between the board
    # corner and the DO pad, so the value legend has two spaces, not three.
    text('C1-14 100nF  C15 10uF', (12.1, 68.75), SH, B)
    text('Solder all the things!', (31.0, 68.7), SH, B)

# ---------------------------------------------------------------- settings
ds = board.GetDesignSettings()
ds.m_TentViasFront = True
ds.m_TentViasBack = True
# JLCPCB's minimum solder mask web between pads is 0.10 mm for green, red,
# yellow, blue and purple mask and 0.13 mm for black and white. The colour is
# not decided, so DRC's solder mask bridge check (on, as an error, in
# project_template.json) uses the larger one.
ds.m_SolderMaskMinWidth = pcbnew.FromMM(0.13)

board.Save(OUT)
# Reload so the design rules in SparkleShield.kicad_pro apply to the fill.
board = pcbnew.LoadBoard(OUT)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(OUT)
print('wrote', OUT, 'channel dx', CHANNEL_DX)
