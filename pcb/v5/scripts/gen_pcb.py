"""Generate SparkleShield.kicad_pcb (v5, WS2812D-F5 through-hole) with pcbnew.

Usage (from pcb/v5):
    kicad-cli sch export netlist --format kicadxml -o build/netlist.xml SparkleShield.kicad_sch
    <kicad python> scripts/gen_pcb.py build/netlist.xml

Coordinates below are board-relative in mm, x right and y down from the board's
top-left corner. v3 (Eagle) positions map as  x = eagle_x,  y = 69.85 - eagle_y.
Every part sits where v3 had it; the positions are read from the v3 .brd.

Copper, as v3: the front is a VCC pour and carries the data traces, the back is
a GND pour. The LEDs are through-hole, so every pad is on both layers:
  - LED to LED hops run on the front, inside each column.
  - The six column returns (bottom of one column to the top of the next) run on
    the front up the gap between two columns, hugging the right-hand column's
    pads, and drop to the back for the short end runs in the top and bottom
    margins. So the front VCC pour is cut only by six vertical lines, and each
    gap keeps a VCC strip beside the left-hand column's VDD pads that joins the
    top and bottom margins.
  - DO and its pad are on the back, so the front's bottom margin stays whole.

Optional decoupling (layout.py lists where each cap goes): 1206 pads on the
back in the margins and edge strips. Each cap's GND pad sits in the back GND
pour; its VCC pad drops to the front VCC pour through a via beside it (C15's
goes straight to JP1 pin 1 instead). The pads are only on VCC and GND, so
nothing else depends on a cap being fitted.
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

X0, Y0 = layout.X0, layout.Y0   # page position of the board's top-left corner
W, H = layout.W, layout.H       # v3 board outline
CORNER_R = layout.CORNER_R
LED_ROT = layout.LED_ROT

W_DATA = 0.25
W_5V = 0.8
W_CAP = 0.5
VIA_D, VIA_DRILL = 0.6, 0.3

# Column return: front run this far right of the left-hand column's LED
# centres. The right-hand column's nearest pads (GND and DOUT) start 4.18 mm
# right of the left column's centres, so the trace keeps 0.255 mm from them and
# the VCC strip on its left is about 1.0 mm wide.
RET_DX = 3.8
RET_BOT_Y = 66.55   # via below the bottom row (bottom pads end at 66.305; pad 1 is a rounded square)
RET_TOP_Y = 3.6     # via above the top row (top pads start at 3.545)


def mm(x, y):
    return pcbnew.VECTOR2I_MM(X0 + x, Y0 + y)


def rel(v):
    return pcbnew.ToMM(v.x) - X0, pcbnew.ToMM(v.y) - Y0


def v3_parts():
    """{element name: (x, y, eagle rotation)} from the v3 board, board-relative KiCad mm."""
    root = ET.parse(layout.V3_BRD).getroot()
    out = {}
    for el in root.iter('element'):
        out[el.get('name')] = (float(el.get('x')), round(H - float(el.get('y')), 4), el.get('rot', 'R0'))
    return out


V3 = v3_parts()

board = pcbnew.NewBoard(OUT)
netlist = ET.parse(sys.argv[1]).getroot()

nets = {}
pad_net = {}
pad_func = {}
for n in netlist.iter('net'):
    name = n.get('name')
    if name.startswith('unconnected-('):
        name = name.replace('/', '{slash}')
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni
    for node in n.iter('node'):
        pad_net[(node.get('ref'), node.get('pin'))] = name
        # The netlist gives the pin name as "<name>_<number>"; the pad keeps the name.
        func = node.get('pinfunction') or ''
        suffix = '_' + node.get('pin')
        pad_func[(node.get('ref'), node.get('pin'))] = func[:-len(suffix)] if func.endswith(suffix) else func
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
        func = pad_func.get((ref, pad.GetNumber()))
        if func:
            pad.SetPinFunction(func)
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
    # JLCPCB: silkscreen characters under 1.0 mm high or 0.15 mm thick may not print legibly.
    t.SetTextThickness(pcbnew.FromMM(thick or max(0.15, size * 0.15)))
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


def hide_texts(fp):
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)


# ---------------------------------------------------------------- outline
r = CORNER_R
k = r * (1 - math.sqrt(0.5))
edge_line((r, 0), (W - r, 0))
edge_line((W, r), (W, H - r))
edge_line((W - r, H), (r, H))
edge_line((0, H - r), (0, r))
edge_arc((W - r, 0), (W - k, k), (W, r))
edge_arc((W, H - r), (W - k, H - k), (W - r, H))
edge_arc((r, H), (k, H - k), (0, H - r))
edge_arc((0, r), (k, k), (r, 0))

# ---------------------------------------------------------------- LEDs
# D(n) goes where v3 had LED(n), on the front. v3 has every LED at R270, with
# the APA106's DIN at the top; LED_ROT puts the WS2812D-F5's DIN there too.
leds = {}
for n in range(1, 71):
    x, y, rot = V3['LED%d' % n]
    assert rot == 'R270', ('LED%d' % n, rot)
    fp = place('D%d' % n, (x, y), LED_ROT)
    hide_texts(fp)
    leds[n] = fp
    # Check the turn against the real pads: DIN (4) above DOUT (1), both on
    # the column line's two sides, legs along the column.
    p1, p4 = pad_pos(fp, '1'), pad_pos(fp, '4')
    assert p4[1] < y < p1[1] and abs(p4[0] - p1[0]) < 3, (n, p1, p4)

COL_X = sorted(set(round(pcbnew.ToMM(fp.GetPosition().x) - X0, 4) for fp in leds.values()))
assert len(COL_X) == 7

# ---------------------------------------------------------------- other parts
j1 = place('J1', (V3['J1'][0], V3['J1'][1]))
hide_texts(j1)
# JP1 at the v3 spot, v3 rotation R270: pin 1 above pin 2, wire entries facing
# the right board edge (the body overhangs it, as v3's outline did).
jp1 = place('JP1', V3['JP1'][:2], 270)
hide_texts(jp1)
tp1 = place('TP1', V3['DI'][:2])
tp2 = place('TP2', V3['DO'][:2])
for fp in (tp1, tp2):
    hide_texts(fp)
# Solder jumpers on the front, as v3 (its jumpers were top-side SMD pads):
# SJ1 (v3 R180) has pad 1, Arduino 5V, on the right; SJ2 (v3 R90) has pad 1,
# Arduino D6, at the bottom.
sj1 = place_toward('SJ1', V3['SJ1'][:2], False, (1, 0))
sj2 = place_toward('SJ2', V3['SJ2'][:2], False, (0, 1))
for fp in (sj1, sj2):
    hide_texts(fp)

# ---------------------------------------------------------------- data chain
# In-column hops on the front: D(n) DOUT (pin 1, lower left) to D(n+1) DIN
# (pin 4, upper right of the LED below), a 3.6 mm diagonal.
for c in range(7):
    for kk in range(9):
        n = c * 10 + kk + 1
        a, b = pad_pos(leds[n], '1'), pad_pos(leds[n + 1], '4')
        track([a, b], W_DATA, pcbnew.F_Cu, leds[n].FindPadByNumber('1').GetNet())

# Column returns: bottom of column c -> top of column c+1. Back in the bottom
# margin, front up the gap, back in the top margin.
for c in range(6):
    n, m = c * 10 + 10, c * 10 + 11
    net = leds[n].FindPadByNumber('1').GetNet()
    cx = COL_X[c]
    vb, vt = (cx + RET_DX, RET_BOT_Y), (cx + RET_DX, RET_TOP_Y)
    via(vb, net)
    via(vt, net)
    track([pad_pos(leds[n], '1'), vb], W_DATA, pcbnew.B_Cu, net)
    track([vb, vt], W_DATA, pcbnew.F_Cu, net)
    track([vt, pad_pos(leds[m], '4')], W_DATA, pcbnew.B_Cu, net)

# D6 -> SJ2 -> DI -> D1 DIN, all on the front between the left header and
# column 1, as v3.
d6 = nets[pad_net[('J1', '21')]]
d6_pad = pad_pos(j1, '21')
sj2_a, sj2_b = pad_pos(sj2, '1'), pad_pos(sj2, '2')
track([d6_pad, (5.7, d6_pad[1]), (5.7, 5.2), sj2_a], W_DATA, pcbnew.F_Cu, d6)
di = nets[pad_net[('D1', '4')]]
track([sj2_b, pad_pos(tp1, '1')], W_DATA, pcbnew.F_Cu, di)
track([sj2_b, pad_pos(leds[1], '4')], W_DATA, pcbnew.F_Cu, di)

# D70 DOUT -> DO wire pad on the back: straight down first, clear of the
# column-6 return via, then across to the pad.
do = nets[pad_net[('D70', '1')]]
p70 = pad_pos(leds[70], '1')
track([p70, (p70[0], 67.6), pad_pos(tp2, '1')], W_DATA, pcbnew.B_Cu, do)

# Arduino 5V -> SJ1 along the right edge, on the front, outside the header.
ard5 = nets[pad_net[('J1', '5')]]
p5 = pad_pos(j1, '5')
s1 = pad_pos(sj1, '1')
track([p5, (54.9, p5[1]), (54.9, s1[1]), s1], W_5V, pcbnew.F_Cu, ard5)

# ---------------------------------------------------------------- decoupling caps
# (ref, centre, pad 1 (VCC) direction, VCC via, label centre, label angle).
# All on the back. Pad 1 is VCC, pad 2 GND (as the schematic wires them).
caps = []
# Top margin: one horizontal cap above each column, VCC pad on the right. Its
# via sits in the gap right of the column, 0.45 mm clear of the column-return
# via, and the label stands upright in the 1.9 mm slot before the next cap.
for c in range(7):
    cx = COL_X[c]
    caps.append(('C%d' % (c + 1), (cx + 0.6, 1.5), (1, 0), (cx + 2.9, 3.05), (cx + 3.775, 1.55), 90))
# Edge strips beside the header plastic (2.54 mm wide): narrow-pad caps along
# the strip, centred 1.18 mm from the edge as v4 (0.56 mm from the plastic,
# 0.38 mm from the edge), VCC via in line above pad 1 and the label below
# pad 2. Each via sits half a pitch between two header pins, where the front
# pin labels leave a gap.
EDGE_CAP_X = 1.18
for ref, x, via_y in (('C8', EDGE_CAP_X, 10.16), ('C9', EDGE_CAP_X, 29.464), ('C10', EDGE_CAP_X, 39.624),
                      ('C13', W - EDGE_CAP_X, 10.16), ('C14', W - EDGE_CAP_X, 21.59)):
    y0 = via_y + 2.8
    caps.append((ref, (x, y0), (0, -1), (x, via_y), (x + (0.09 if x < W / 2 else -0.09), y0 + 3.9), 90))
# Bottom left corner, below the D8..SCL header (its plastic ends at y 52.32):
# two stock-pad caps, VCC via to the right of pad 1, label right of the via.
for ref, y0 in (('C11', 55.6), ('C12', 61.6)):
    caps.append((ref, (1.6, y0), (0, -1), (3.5, y0 - 1.5625), (4.9, y0), 90))
# 10 uF bulk cap beside JP1, VCC pad 1 down and wired straight to JP1 pin 1 on
# the back; its label carries the value.
caps.append(('C15', (53.975, 57.6), (0, 1), None, (51.9, 57.6), 90))
assert len(caps) == layout.NUM_SMALL_CAPS + 1
for ref, pos, d, vpos, tpos, trot in caps:
    fp = place_toward(ref, pos, True, d)
    hide_texts(fp)
    p1 = pad_pos(fp, '1')
    if vpos is None:
        track([p1, pad_pos(jp1, '1')], W_CAP, pcbnew.B_Cu, VCC)
    else:
        via(vpos, VCC)
        track([p1, vpos], W_CAP, pcbnew.B_Cu, VCC)
    text(ref + (' ' + fp.GetValue() if ref == 'C15' else ''), tpos, 1.0, pcbnew.B_SilkS, trot)

# ---------------------------------------------------------------- pours
for layer, net in ((pcbnew.F_Cu, VCC), (pcbnew.B_Cu, GND)):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetZoneName('VCC front' if net is VCC else 'GND back')
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
        ol.Append(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))
    z.SetLocalClearance(pcbnew.FromMM(0.25))
    z.SetMinThickness(pcbnew.FromMM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.3))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)

# ---------------------------------------------------------------- silkscreen
F, B = pcbnew.F_SilkS, pcbnew.B_SilkS
L, R_ = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT
# Title in the right margin below the power header, reading upward, where v3
# had "BlinkyShield".
text('Sparkle Shield', (51.0, 58.0), 1.1, F, 90, 0.18, L)
text('by Scotty Allen', (52.6, 58.0), 1.0, F, 90, None, L)
text('CC-BY-SA   v5', (54.15, 58.0), 1.0, F, 90, None, L)
text('SJ1', (50.55, 59.7), 1.0, F, 90)
text('SJ2', (7.6, 1.5), 1.0, F)
text('DI', (3.175, 1.35), 1.0, F)
text('DI', (3.175, 1.35), 1.0, B)
text('DO', (40.9, 68.6), 1.0, F)
text('DO', (40.9, 68.6), 1.0, B)
# Ext 5V: + at pin 1, - at pin 2, in the 1.3 mm strip between D70's flange
# and the terminal body's outline, with the name below the body.
text('+', (50.55, V3['JP1'][1]), 1.0, F)
text('-', (50.55, V3['JP1'][1] + 2.54), 1.0, F)
text('Ext 5V', (52.6, 68.3), 1.0, F)
text('+', (51.3, V3['JP1'][1]), 1.0, B)
text('-', (51.3, V3['JP1'][1] + 2.54), 1.0, B)
text('Ext 5V', (50.2, 64.1), 1.0, B, 90)
# Back: in the gap between columns 4 and 5, where v3 had one of its six copies.
text('Solder all the things!', ((COL_X[3] + COL_X[4]) / 2, 35.0), 1.0, B, 90)
# Back: value legend for the 100 nF caps (C15 carries its own value), in the
# gap between columns 3 and 4.
text('C1-C%d 100nF' % layout.NUM_SMALL_CAPS, ((COL_X[2] + COL_X[3]) / 2, 35.0), 1.0, B, 90)

# ---------------------------------------------------------------- settings
ds = board.GetDesignSettings()
ds.m_TentViasFront = True
ds.m_TentViasBack = True

board.Save(OUT)
# Reload so the design rules in SparkleShield.kicad_pro apply to the fill.
board = pcbnew.LoadBoard(OUT)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(OUT)

# Board colours: black solder mask, white silkscreen. KiCad's Python does not
# expose the stackup, so it is written into the saved file's setup block. The
# renders and the gerber job file read it from there; the fab house still has
# to be told the colour when the board is ordered.
STACKUP = """		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "None")
			(dielectric_constraints no)
		)
"""
with open(OUT) as f:
    saved = f.read()
assert saved.count('\n\t(setup\n') == 1 and '(stackup' not in saved
with open(OUT, 'w') as f:
    f.write(saved.replace('\n\t(setup\n', '\n\t(setup\n' + STACKUP, 1))
# Load it back once: a stackup KiCad cannot parse must fail here, not at the fab.
check = pcbnew.LoadBoard(OUT)
assert check.GetDesignSettings().m_HasStackup, 'stackup was not read back'
print('wrote', OUT)
