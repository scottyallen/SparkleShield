"""Generate DensityStudy.kicad_pcb from build/layout.json (+ build/routes.json if present).

Run with KiCad's Python (pcbnew):
    <kicad python> scripts/gen_pcb.py            # places parts, writes build/pads.json
After route.py has written build/routes.json, run it again to add the copper,
the pours and fill them.

Coordinates are board-relative mm, x right, y down from the board's top-left
corner (same frame as pcb/v4). No schematic: nets are created here directly.
"""
import json
import math
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, '..'))
BUILD = os.path.join(PROJ, 'build')
OUT = os.path.join(PROJ, 'DensityStudy.kicad_pcb')
LOCAL_LIB = os.path.join(PROJ, 'SparkleShield.pretty')
STOCK = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'

X0, Y0 = 100.0, 50.0
W, H = 55.88, 69.85
CORNER_R = 2.54
VIA_D, VIA_DRILL = 0.6, 0.3

# Small parts (board frame). The right strip below the right header is free of
# LEDs and headers: DO pad, SJ1 and the screw terminal go there. DI pad and
# SJ2 sit in the top-left corner above the left header.
PARTS = {
    'TP1': dict(lib='SparkleShield', name='WirePad_D1.6mm_Drill0.9mm', pos=(1.9, 3.3), rot=0, back=False),
    'SJ2': dict(lib='Jumper', name='SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm', pos=(4.3, 1.9), rot=0,
                back=True),
    'TP2': dict(lib='SparkleShield', name='WirePad_D1.6mm_Drill0.9mm', pos=(53.2, 64.6), rot=0, back=False),
    'SJ1': dict(lib='Jumper', name='SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm', pos=(53.3, 47.6), rot=90,
                back=True),
    'JP1': dict(lib='SparkleShield', name='TerminalBlock_1x02_P2.54mm_Horizontal_NoPegs', pos=(53.975, 54.6),
                rot=270, back=False),
}
# pad nets of the small parts; SJ pad order is fixed after placement by name.
PART_NETS = {('TP1', '1'): 'DI', ('TP2', '1'): 'DO', ('JP1', '1'): 'VCC', ('JP1', '2'): 'GND',
             ('SJ1', '1'): 'ARD_5V', ('SJ1', '2'): 'VCC', ('SJ2', '1'): 'D6', ('SJ2', '2'): 'DI'}
J1_NETS = {'5': 'ARD_5V', '21': 'D6', '6': 'GND', '7': 'GND', '29': 'GND'}
LED_PAD_NET = {'1': 'GND', '3': 'VCC'}


def mm(x, y):
    return pcbnew.VECTOR2I_MM(X0 + x, Y0 + y)


def rel(v):
    return pcbnew.ToMM(v.x) - X0, pcbnew.ToMM(v.y) - Y0


lay = json.load(open(os.path.join(BUILD, 'layout.json')))
routes_path = os.path.join(BUILD, 'routes.json')
routes = json.load(open(routes_path)) if os.path.exists(routes_path) else None

board = pcbnew.NewBoard(OUT)
nets = {}


def net(name):
    if name not in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    return nets[name]


def load(lib, name):
    path = LOCAL_LIB if lib == 'SparkleShield' else os.path.join(STOCK, lib + '.pretty')
    fp = pcbnew.FootprintLoad(path, name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def place(ref, lib, name, pos, rot=0, back=False, value=None):
    fp = load(lib, name)
    fp.SetReference(ref)
    fp.SetValue(value or name)
    board.Add(fp)
    fp.SetPosition(mm(*pos))
    if back:
        fp.Flip(mm(*pos), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    return fp


def pad_pos(fp, num):
    return rel(fp.FindPadByNumber(num).GetPosition())


def track(pts, width, layer, n):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(mm(*a))
        t.SetEnd(mm(*b))
        t.SetWidth(pcbnew.FromMM(width))
        t.SetLayer(layer)
        t.SetNet(n)
        board.Add(t)


def via(pos, n):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(mm(*pos))
    v.SetWidth(pcbnew.FromMM(VIA_D))
    v.SetDrill(pcbnew.FromMM(VIA_DRILL))
    v.SetNet(n)
    board.Add(v)


def text(s, pos, size, layer, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(mm(*pos))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I_MM(size, size))
    t.SetTextThickness(pcbnew.FromMM(max(0.12, size * 0.15)))
    t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def edge(shape_t, pts):
    s = pcbnew.PCB_SHAPE(board, shape_t)
    if shape_t == pcbnew.SHAPE_T_SEGMENT:
        s.SetStart(mm(*pts[0]))
        s.SetEnd(mm(*pts[1]))
    else:
        s.SetArcGeometry(mm(*pts[0]), mm(*pts[1]), mm(*pts[2]))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    board.Add(s)


# ---------------------------------------------------------------- outline
r = CORNER_R
k = r * (1 - math.sqrt(0.5))
S, A = pcbnew.SHAPE_T_SEGMENT, pcbnew.SHAPE_T_ARC
edge(S, [(r, 0), (W - r, 0)])
edge(S, [(W, r), (W, H - r)])
edge(S, [(W - r, H), (r, H)])
edge(S, [(0, H - r), (0, r)])
edge(A, [(W - r, 0), (W - k, k), (W, r)])
edge(A, [(W, H - r), (W - k, H - k), (W - r, H)])
edge(A, [(r, H), (k, H - k), (0, H - r)])
edge(A, [(0, r), (k, k), (r, 0)])

# ---------------------------------------------------------------- headers
j1 = place('J1', 'SparkleShield', 'Arduino_UNO_R3_Shield_v3', (0, H), value='Arduino_UNO_R3')
for p in j1.Pads():
    p.SetNet(net(J1_NETS.get(p.GetNumber(), 'unconnected-(J1-Pad%s)' % p.GetNumber())))

# ---------------------------------------------------------------- LEDs
leds = []
n_leds = len(lay['leds'])
for i, L in enumerate(lay['leds']):
    fp = place(L['ref'], 'SparkleShield', 'LED_SK6812MINI-E_ReverseMount_HandSolder', (L['x'], L['y']),
               L['kicad_rot'], back=True, value='SK6812MINI-E')
    din = 'DI' if i == 0 else 'N%d' % i
    dout = 'DO' if i == n_leds - 1 else 'N%d' % (i + 1)
    for num, nm in (('1', 'GND'), ('2', din), ('3', 'VCC'), ('4', dout)):
        fp.FindPadByNumber(num).SetNet(net(nm))
    leds.append(fp)
d_in, d_out = pad_pos(leds[0], '2'), pad_pos(leds[0], '4')
assert d_out[1] > d_in[1], 'orientation: DOUT should be below DIN'

# ---------------------------------------------------------------- small parts
fps = {}
for ref, P in PARTS.items():
    fps[ref] = place(ref, P['lib'], P['name'], P['pos'], P['rot'], P['back'])
    for p in fps[ref].Pads():
        nm = PART_NETS.get((ref, p.GetNumber()))
        if nm:
            p.SetNet(net(nm))
fps['JP1'].SetValue('Ext 5V')

# ---------------------------------------------------------------- routes
if routes:
    for it in routes['items']:
        n = net(it['net'])
        if it['kind'] == 'via':
            via((it['x'], it['y']), n)
        else:
            track([tuple(p) for p in it['pts']], it['width'], pcbnew.F_Cu if it['layer'] == 'F' else pcbnew.B_Cu, n)

    # ------------------------------------------------------------ pours
    for layer, nm in ((pcbnew.F_Cu, 'GND'), (pcbnew.B_Cu, 'VCC')):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(net(nm))
        z.SetZoneName(nm + (' front' if layer == pcbnew.F_Cu else ' back'))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
            ol.Append(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))
        z.SetLocalClearance(pcbnew.FromMM(0.2))   # 0.25 closes the 0.64 mm pad-to-pad necks
        z.SetMinThickness(pcbnew.FromMM(0.2))
        # Solid to SMD pads (no room for thermal spokes at this pitch),
        # thermal reliefs on through-hole pins so they stay hand-solderable.
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.3))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        board.Add(z)

# ---------------------------------------------------------------- silkscreen
F, B = pcbnew.F_SilkS, pcbnew.B_SilkS
text('DI', (2.0, 1.7), 0.8, F)
text('DO', (53.2, 62.6), 0.8, F)
text('DI', (2.0, 1.7), 0.8, B)
text('DO', (53.2, 62.6), 0.8, B)

ds = board.GetDesignSettings()
ds.m_TentViasFront = True
ds.m_TentViasBack = True
board.Save(OUT)

if routes:
    board = pcbnew.LoadBoard(OUT)     # so the project's design rules apply to the fill
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(OUT)

# ---------------------------------------------------------------- pad dump for the router
dump = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        layers = [L for L, lid in (('F', pcbnew.F_Cu), ('B', pcbnew.B_Cu)) if p.IsOnLayer(lid)]
        poly = p.GetEffectivePolygon(pcbnew.B_Cu if layers == ['B'] else pcbnew.F_Cu, pcbnew.ERROR_INSIDE)
        o = poly.Outline(0)
        pts = [rel(o.CPoint(i)) for i in range(o.PointCount())]
        drill = pcbnew.ToMM(p.GetDrillSize().x) if p.GetDrillSize().x else 0
        dump.append(dict(ref=fp.GetReference(), num=p.GetNumber(), net=p.GetNetname(), layers=layers,
                         pos=rel(p.GetPosition()), poly=pts, drill=drill))
json.dump(dict(pads=dump), open(os.path.join(BUILD, 'pads.json'), 'w'))
print('wrote', OUT, 'routes' if routes else '(placement only)')
