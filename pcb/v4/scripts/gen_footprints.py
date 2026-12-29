"""Write the project-local footprint library SparkleShield.pretty.

Footprints:
  LED_SK6812MINI-E_ReverseMount_HandSolder  stock MINI-E reverse-mount footprint,
      pads lengthened outward to 4.0 mm from centre, new silkscreen with a
      clear GND-corner orientation mark.
  Arduino_UNO_R3_Shield_v3                  the 32 Arduino header pads at the
      exact positions of the v3 Eagle package UNO_R3_SHIELD_NOLABELS, numbered
      like the stock MCU_Module:Arduino_UNO_R3 symbol.
  WirePad_D1.6mm_Drill0.9mm                 v3's "1,6/0,9" wire pad.
  C_1206_3216Metric_Pad1.33x1.60mm_HandSolder  stock 1206 hand-solder cap
      with 1.6 mm wide pads, for the caps in the strips beside the headers.

Usage: python3 gen_footprints.py   (writes ../SparkleShield.pretty)
"""
import copy
import math
import os
import uuid
import xml.etree.ElementTree as ET

from sexpr import Q, dump, find, find_all, parse

import layout

HERE = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.dirname(HERE)
OUT = os.path.join(layout.PROJ, 'SparkleShield.pretty')
STOCK = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
V3_BRD = os.path.join(V4, '..', 'v3', 'APA106_uno_shield.brd')

# Hand-solder pad geometry: outer edge pushed out to 4.0 mm from the centre.
# The stock inner edge (2.725 - 1.35/2 = 2.05) sat only 0.306 mm from the stock
# cutout's corner-relief arcs (0.256 mm once KiCad counts the 0.1 mm edge
# line), under the 0.3 mm copper-to-cutout rule, so it first moved out to
# 2.12. The larger toleranced cutout (layout.LED_CUT_*) needs it at 2.17:
# 0.3 mm from the straight cutout edge as KiCad measures it (1.82 + 0.05 line
# + 0.3), and 0.306 mm from the tilted reliefs. The legs end 2.94 mm from the
# centre, so a centred LED has 0.77 mm of leg on each pad.
PAD_INNER = 2.17
PAD_OUTER = 4.0
PAD_LEN = PAD_OUTER - PAD_INNER   # 1.83
PAD_CX = (PAD_OUTER + PAD_INNER) / 2  # 3.085
CUT_W = 0.1         # cutout Edge.Cuts line width
PAD_W = 0.82
LED_CY_PAD = 0.1    # LED courtyard margin round the pads (see led_courtyard)

# The v3 Eagle package puts D8 3.81 mm from D7. A real Uno has 4.064 mm
# (0.160 in) there (Arduino's board file, KiCad's Module:Arduino_UNO_R3), so the
# whole D8..SCL header moves 0.254 mm further from D7 (toward the USB end).
IOH_FIX = 4.064 - 3.81
IOH_PADS = range(23, 33)        # D8, D9, ..., SDA, SCL

# The four header pieces: (pins, pin x, Eagle y of pin 1). Pins run toward -y
# in Eagle (toward +y in footprint coordinates) at layout.HEADER_PITCH.
HEADER_PIECES = ((8, 3.81, 63.5), (10, 3.81, 41.91 - IOH_FIX), (6, 52.07, 63.5), (8, 52.07, 45.72))
# Project-local 3D models of the tall header (scripts/make_tall_header.py).
HDR_MODEL = '${KIPRJMOD}/SparkleShield.3dshapes/PinHeader_1x%02d_P2.54mm_Vertical_XFCN_PZ254V-21-A60-1500.stpZ'


_UID = [0]


def uid():
    """Deterministic UUIDs so regenerating gives identical files."""
    _UID[0] += 1
    return Q(str(uuid.uuid5(uuid.NAMESPACE_URL, 'sparkleshield-fp-%d' % _UID[0])))


def stroke(w):
    return ['stroke', ['width', w], ['type', 'solid']]


def line(x1, y1, x2, y2, layer, w=0.12):
    return ['fp_line', ['start', x1, y1], ['end', x2, y2], stroke(w), ['layer', Q(layer)], ['uuid', uid()]]


def circle(cx, cy, r, layer, w=0.12, fill='yes'):
    return ['fp_circle', ['center', cx, cy], ['end', cx + r, cy], stroke(w), ['fill', fill],
            ['layer', Q(layer)], ['uuid', uid()]]


def text(kind, txt, x, y, layer, size=1.0, thick=0.15, hide=False, rot=0):
    node = [kind, Q(txt)] if kind == 'fp_text' else ['property', Q(txt[0]), Q(txt[1])]
    if kind == 'fp_text':
        node = ['fp_text', 'user', Q(txt)]
    node += [['at', x, y, rot], ['layer', Q(layer)]]
    if hide:
        node.append(['hide', 'yes'])
    node += [['uuid', uid()], ['effects', ['font', ['size', size, size], ['thickness', thick]]]]
    return node


def led_courtyard():
    """LED courtyard: the body plus 0.25 mm, and each pad row plus LED_CY_PAD.

    A plain rectangle round the pads would put its corners about 0.38 mm past
    the rounded pad ends. At 225 deg those corners point straight at the
    header plastic, which the pads of the two outer columns already sit about
    0.25 mm from, so the rectangle would overlap the header's back courtyard.
    Instead the outline follows the pads 0.1 mm out, with the outer corners
    cut at 45 deg so they stay 0.1 mm from the rounded pad corners too.
    """
    m = LED_CY_PAD
    r = 0.25 * PAD_W                    # pad roundrect corner radius (rratio 0.25)
    ex = PAD_OUTER + m                  # pad tip plus margin
    ey = 0.75 + PAD_W / 2 + m           # outer pad side plus margin
    c = (r + m) * (2 - math.sqrt(2))    # 45 deg cut that stays r + m from the corner arc
    bx, by = 1.6 + 0.25, 1.4 + 0.25     # 3.2 x 2.8 body plus 0.25
    right = [(bx, -by), (bx, -ey), (ex - c, -ey), (ex, -ey + c), (ex, ey - c), (ex - c, ey), (bx, ey), (bx, by)]
    left = [(-x, -y) for x, y in right]
    return [(round(x, 4), round(y, 4)) for x, y in right + left]


def relief_centre():
    """Centre of the (+x, +y) corner relief.

    The worst body corner (largest body, pushed as far as the cutout allows)
    sits SLOT_TOL inside each straight edge of a slot made at the largest
    under-size, i.e. at (hx - SLOT_TOL, hy - SLOT_TOL) from the nominal edges.
    The relief circle is placed so that corner is SLOT_TOL (plus 5 um) inside
    it too, so a sharp-cornered body clears the corner exactly as far as it
    clears the straight edges. Tilting the centre from +-x toward the diagonal
    pulls the relief in along the board axes (the LEDs sit at 45 deg, so the
    cutouts meet corner to corner) and keeps more board between neighbours;
    the tilt stops where the relief would come within 0.3 mm of the pads.
    """
    t = math.radians(layout.LED_RELIEF_TILT)
    d = layout.LED_RELIEF_R - layout.SLOT_TOL - 0.005
    px, py = layout.LED_CUT_HX - layout.SLOT_TOL, layout.LED_CUT_HY - layout.SLOT_TOL
    return px - d * math.cos(t), py - d * math.sin(t)


def cutout():
    """LED cutout on Edge.Cuts: straight edges at +-LED_CUT_HX / +-LED_CUT_HY and
    four r 0.55 corner reliefs, each an arc from the x edge round the outside of
    the corner to the y edge."""
    hx, hy, r = layout.LED_CUT_HX, layout.LED_CUT_HY, layout.LED_RELIEF_R
    cx, cy = relief_centre()
    y1 = cy - math.sqrt(r * r - (hx - cx) ** 2)     # relief meets the x edge
    x2 = cx - math.sqrt(r * r - (hy - cy) ** 2)     # relief meets the y edge
    a0 = math.atan2(y1 - cy, hx - cx)
    a1 = math.atan2(hy - cy, x2 - cx)
    am = (a0 + a1) / 2
    mid = (cx + r * math.cos(am), cy + r * math.sin(am))
    items = []
    for sx in (1, -1):
        for sy in (1, -1):
            def m(pt):
                return round(sx * pt[0], 6), round(sy * pt[1], 6)
            items.append(['fp_arc', ['start', *m((hx, y1))], ['mid', *m(mid)], ['end', *m((x2, hy))],
                          stroke(CUT_W), ['layer', Q('Edge.Cuts')], ['uuid', uid()]])
    for sx in (1, -1):
        items.append(line(sx * hx, -round(y1, 6), sx * hx, round(y1, 6), 'Edge.Cuts', CUT_W))
    for sy in (1, -1):
        items.append(line(-round(x2, 6), sy * hy, round(x2, 6), sy * hy, 'Edge.Cuts', CUT_W))
    return items


def led_footprint():
    src = os.path.join(STOCK, 'LED_SMD.pretty', 'LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount.kicad_mod')
    with open(src) as f:
        fp = parse(f.read())
    name = 'LED_SK6812MINI-E_ReverseMount_HandSolder'
    fp[1] = Q(name)
    out = []
    for x in fp:
        if not isinstance(x, list):
            out.append(x)
            continue
        head = x[0]
        layer = find(x, 'layer')
        layer = layer[1] if layer else None
        if head == 'descr':
            out.append(['descr', Q(
                'SK6812MINI-E reverse-mount RGB LED, hand-solder variant of '
                'LED_SMD:LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount: pads lengthened '
                'outward to 4.0 mm from centre and a 3.64 x 3.40 mm cutout sized for JLCPCB slot tolerance. '
                'Pad numbers follow the stock KiCad symbol LED:SK6812MINI-E '
                '(1 VSS/GND, 2 DIN, 3 VDD, 4 DOUT). Silkscreen dot + chamfer mark the GND '
                'lead, which is the lead with the cut corner on the real part.')])
            continue
        if head == 'tags':
            out.append(['tags', Q('RGB LED NeoPixel Mini addressable reverse mount hand solder')])
            continue
        if head == 'property' and x[1] == 'Reference':
            p = copy.deepcopy(x)
            find(p, 'at')[1:] = [0, -2.8, 0]
            find(p, 'layer')[1] = Q('F.Fab')  # refs live on fab; no room between LEDs
            out.append(p)
            continue
        if head == 'property' and x[1] == 'Value':
            p = copy.deepcopy(x)
            p[2] = Q(name)
            find(p, 'at')[1:] = [0, 2.8, 0]
            out.append(p)
            continue
        if head in ('fp_line', 'fp_poly') and layer == 'F.SilkS':
            continue  # replaced below
        if head == 'fp_rect' and layer == 'F.CrtYd':
            out.append(['fp_poly', ['pts'] + [['xy', x_, y_] for x_, y_ in led_courtyard()], stroke(0.05),
                        ['fill', 'no'], ['layer', Q('F.CrtYd')], ['uuid', uid()]])
            continue
        if head == 'pad':
            p = copy.deepcopy(x)
            at = find(p, 'at')
            sx = 1 if float(at[1]) > 0 else -1
            at[1] = sx * PAD_CX
            find(p, 'size')[1:] = [PAD_LEN, PAD_W]
            out.append(p)
            continue
        if head == 'fp_text' and layer == 'F.Fab':
            out.append(x)
            continue
        if head in ('fp_line', 'fp_arc') and layer == 'Edge.Cuts':
            continue  # the stock 3.4 x 3.0 mm cutout, replaced by cutout() below
        out.append(x)

    # Silkscreen: a GND-corner mark only. Pad 1 (VSS/GND) is at (-3.085, +0.75).
    # A filled dot outside the pad-1 side, at its GND end, marks the corner where
    # the part has its chamfered body corner and cut GND lead (a chamfer drawn
    # on the outline itself would sit too close to the cutout to print). The
    # stock footprint's two lines along the long sides of the cutout (y = +-1.875)
    # are gone: the toleranced cutout's reliefs reach past them.
    silk = [
        circle(-1.0, 2.4, 0.25, 'F.SilkS', w=0.1, fill='yes'),    # dot on the GND side
    ]
    # Pin-function labels on the fab layer (not fabricated).
    fab = [
        text('fp_text', 'G', -PAD_CX, 0.75, 'F.Fab', size=0.5, thick=0.08),
        text('fp_text', 'I', -PAD_CX, -0.75, 'F.Fab', size=0.5, thick=0.08),
        text('fp_text', 'V', PAD_CX, -0.75, 'F.Fab', size=0.5, thick=0.08),
        text('fp_text', 'O', PAD_CX, 0.75, 'F.Fab', size=0.5, thick=0.08),
    ]
    idx = next(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == 'pad')
    out[idx:idx] = silk + fab + cutout()
    # Keep the stock 3D model (same body).
    return name, out


def arduino_footprint():
    """32 header pads at the v3 positions, numbered like MCU_Module:Arduino_UNO_R3."""
    root = ET.parse(V3_BRD).getroot()
    pkg = next(p for p in root.iter('package') if p.get('name') == 'UNO_R3_SHIELD_NOLABELS')
    num = {'NC': 1, 'IOREF': 2, 'RES': 3, '3.3V': 4, '5V': 5, 'GND@0': 6, 'GND@1': 7, 'VIN': 8,
           'A0': 9, 'A1': 10, 'A2': 11, 'A3': 12, 'A4': 13, 'A5': 14, 'RX': 15, 'TX': 16,
           'D2': 17, 'D3': 18, 'D4': 19, 'D5': 20, 'D6': 21, 'D7': 22, 'D8': 23, 'D9': 24,
           'D10': 25, 'D11': 26, 'D12': 27, 'D13': 28, 'GND@2': 29, 'AREF': 30, 'SDA': 31,
           'SCL': 32}
    name = 'Arduino_UNO_R3_Shield_v3'
    fp = ['footprint', Q(name), ['version', '20260206'], ['generator', Q('pcbnew')],
          ['generator_version', Q('10.0')], ['layer', Q('F.Cu')],
          ['descr', Q('Arduino Uno R3 shield header pads at the positions of the Sparkle Shield v3 '
                      'Eagle package UNO_R3_SHIELD_NOLABELS. Origin = board bottom-left corner '
                      '(Eagle origin), except D8..SCL, moved 0.254 mm to the real Uno 4.064 mm D7-D8 gap. Pad numbers match the KiCad symbol MCU_Module:Arduino_UNO_R3.')],
          ['tags', Q('Arduino UNO R3 shield')],
          ['property', Q('Reference'), Q('REF**'), ['at', 28, -72, 0], ['layer', Q('F.Fab')], ['uuid', uid()],
           ['effects', ['font', ['size', 1, 1], ['thickness', 0.15]]]],
          ['property', Q('Value'), Q('Arduino_UNO_R3'), ['at', 28, -74, 0], ['layer', Q('F.Fab')],
           ['uuid', uid()], ['effects', ['font', ['size', 1, 1], ['thickness', 0.15]]]],
          ['attr', 'through_hole']]
    # Uno outline on fab, and header courtyards
    W, H = 55.88, 69.85
    fp.append(['fp_rect', ['start', 0, -H], ['end', W, 0], stroke(0.1), ['fill', 'no'],
               ['layer', Q('F.Fab')], ['uuid', uid()]])
    for x0, y0, x1, y1 in ((2.5, -64.8, 5.1, -17.7 + IOH_FIX), (50.8, -64.8, 53.35, -26.6)):
        fp.append(['fp_rect', ['start', x0 - 0.5, y0 - 0.5], ['end', x1 + 0.5, y1 + 0.5], stroke(0.05),
                   ['fill', 'no'], ['layer', Q('F.CrtYd')], ['uuid', uid()]])
    # The header plastic is on the back (the headers go in from the back), so
    # each piece gets its insulator outline on B.Fab and the same rectangle as
    # a back courtyard, one per piece so the gaps between pieces stay usable.
    # The courtyard is the plastic itself, with no margin: the outer-column LED
    # pads cannot move and sit about 0.25 mm from it, so the clearance comes
    # from the neighbours' courtyards (LEDs 0.1 mm round their pads, caps the
    # stock 0.25 mm) plus a custom DRC rule that keeps capacitor courtyards a
    # further 0.25 mm away (SparkleShield.kicad_dru, see gen_project.py).
    for x0, y0, x1, y1 in header_plastic():
        for lay, w in (('B.Fab', 0.1), ('B.CrtYd', 0.05)):
            fp.append(['fp_rect', ['start', x0, y0], ['end', x1, y1], stroke(w), ['fill', 'no'],
                       ['layer', Q(lay)], ['uuid', uid()]])
    for pad in pkg.findall('pad'):
        n = num[pad.get('name')]
        x = float(pad.get('x'))
        y = -float(pad.get('y'))
        if n in IOH_PADS:
            y += IOH_FIX
        shape = 'rect' if n in (1, 15) else 'circle'
        fp.append(['pad', Q(str(n)), 'thru_hole', shape, ['at', x, y], ['size', 1.88, 1.88],
                   ['drill', 1.016], ['layers', Q('*.Cu'), Q('*.Mask')], ['remove_unused_layers', 'no'],
                   ['uuid', uid()]])
    # v3 pin labels on the front silkscreen, at JLCPCB's 1.0 mm minimum height
    for t in pkg.findall('text'):
        if t.get('layer') != '21' or not (t.text or '').strip():
            continue
        x = float(t.get('x'))
        y = -float(t.get('y'))
        if x < 10 and y > -43:      # labels of the D8..SCL header
            y += IOH_FIX
        fp.append(['fp_text', 'user', Q(t.text.strip()), ['at', x, y, 90], ['layer', Q('F.SilkS')],
                   ['uuid', uid()], ['effects', ['font', ['size', layout.SILK_H, layout.PIN_LABEL_CHAR_W], ['thickness', layout.SILK_W]]]])
    fp.append(['embedded_fonts', 'no'])
    # 3D: non-stackable male headers, plastic under the board, pins pointing
    # down out of the back toward the Arduino. Model origin = pin 1, pins run
    # along +y in footprint coordinates; 3D offsets use y-up, hence -y.
    # The models are the shipped XFCN PZ254V-21-40-A60-1500 tall header
    # (6.0 mm double insulator), made by make_tall_header.py in the same frame
    # as KiCad's stock PinHeader_1xNN_P2.54mm_Vertical, so the stock offset and
    # rotation still put the upper insulator against the back of the board.
    for n, x, y_top in HEADER_PIECES:
        fp.append(['model', Q(HDR_MODEL % n), ['offset', ['xyz', x, y_top, -1.6]], ['scale', ['xyz', 1, 1, 1]],
                   ['rotate', ['xyz', 0, 180, 0]]])
    return name, fp


def header_plastic():
    """Plan-view outline of each header piece's plastic, footprint coordinates (y up is -)."""
    hw = layout.HEADER_PLASTIC_W / 2
    p = layout.HEADER_PITCH
    return [(x - hw, -y_top - p / 2, x + hw, -y_top + (n - 1) * p + p / 2) for n, x, y_top in HEADER_PIECES]


def narrow_cap_footprint():
    """Stock 1206 hand-solder capacitor with the pads narrowed to layout.CAP_NARROW_W.

    Only the pad width (across the cap) and the courtyard change; pad length,
    pad position, silkscreen, fab outline and 3D model are stock.
    """
    src = os.path.join(STOCK, 'Capacitor_SMD.pretty', 'C_1206_3216Metric_Pad1.33x1.80mm_HandSolder.kicad_mod')
    with open(src) as f:
        fp = parse(f.read())
    name = layout.CAP_NARROW_FP
    fp[1] = Q(name)
    w = layout.CAP_NARROW_W
    for x in fp:
        if not isinstance(x, list):
            continue
        if x[0] == 'descr':
            x[1] = Q('Capacitor SMD 1206 (3216 Metric), stock C_1206_3216Metric_Pad1.33x1.80mm_HandSolder '
                     'with the pads narrowed from 1.8 to %.2f mm (the body width) to fit the 2.54 mm strips '
                     'beside the Arduino header plastic. Pad length and position unchanged.' % w)
        elif x[0] == 'property' and x[1] == 'Value':
            x[2] = Q(name)
        elif x[0] == 'pad':
            find(x, 'size')[2] = w
        elif x[0] == 'fp_rect' and find(x, 'layer')[1] == 'F.CrtYd':
            find(x, 'start')[2] = -(w / 2 + 0.25)
            find(x, 'end')[2] = w / 2 + 0.25
    return name, fp


def terminal_footprint():
    """2-pos 2.54 mm horizontal screw terminal without locating pegs.

    The stock Phoenix MPT-0,5-2-2.54 footprint (outline and 3D model; the TE
    282834-2 model is not installed) with its two NPTH locating pegs removed,
    because on this board they would land beyond the right edge, and 2.1 mm
    pads like the TE 282834-2. Pin numbering is stock (pin 1 at the origin).
    Placed at 270 deg, the wire entries (stock -y side) face the right board
    edge and the body overhangs it, so silk beyond fp y = -1.3 (off the board)
    is dropped or clipped.
    """
    src = os.path.join(STOCK, 'TerminalBlock_Phoenix.pretty',
                       'TerminalBlock_Phoenix_MPT-0,5-2-2.54_1x02_P2.54mm_Horizontal.kicad_mod')
    with open(src) as f:
        fp = parse(f.read())
    name = 'TerminalBlock_1x02_P2.54mm_Horizontal_NoPegs'
    fp[1] = Q(name)
    clip = -1.3
    out = []
    for x in fp:
        if isinstance(x, list) and x[0] == 'descr':
            out.append(['descr', Q('2-pos 2.54 mm horizontal screw terminal, no locating pegs, 2.1 mm pads. '
                                   'Outline and 3D model: Phoenix MPT-0,5-2-2.54.')])
        elif isinstance(x, list) and x[0] == 'property' and x[1] == 'Value':
            p = copy.deepcopy(x)
            p[2] = Q(name)
            out.append(p)
        elif isinstance(x, list) and x[0] == 'pad':
            if x[1] == '':
                continue  # drop NPTH pegs
            p = copy.deepcopy(x)
            find(p, 'size')[1:] = [2.1, 2.1]
            out.append(p)
        elif isinstance(x, list) and x[0] == 'fp_line' and find(x, 'layer')[1] == 'F.SilkS':
            st, en = find(x, 'start'), find(x, 'end')
            if float(st[2]) < clip and float(en[2]) < clip:
                continue
            p = copy.deepcopy(x)
            for pt in (find(p, 'start'), find(p, 'end')):
                pt[2] = max(float(pt[2]), clip)
            out.append(p)
        elif isinstance(x, list) and x[0] == 'fp_poly' and find(x, 'layer')[1] == 'F.SilkS':
            continue  # stock arrow points off the board edge
        else:
            out.append(x)
    return name, out


def wirepad_footprint():
    name = 'WirePad_D1.6mm_Drill0.9mm'
    fp = ['footprint', Q(name), ['version', '20260206'], ['generator', Q('pcbnew')],
          ['generator_version', Q('10.0')], ['layer', Q('F.Cu')],
          ['descr', Q('Single through-hole wire pad, 1.6 mm pad, 0.9 mm drill (v3 wirepad 1,6/0,9)')],
          ['tags', Q('wire pad')],
          ['property', Q('Reference'), Q('REF**'), ['at', 0, -1.8, 0], ['layer', Q('F.Fab')], ['uuid', uid()],
           ['effects', ['font', ['size', 0.8, 0.8], ['thickness', 0.12]]]],
          ['property', Q('Value'), Q(name), ['at', 0, 1.8, 0], ['layer', Q('F.Fab')], ['uuid', uid()],
           ['effects', ['font', ['size', 0.8, 0.8], ['thickness', 0.12]]]],
          ['attr', 'through_hole', 'exclude_from_pos_files'],
          ['fp_circle', ['center', 0, 0], ['end', 1.05, 0], stroke(0.05), ['fill', 'no'],
           ['layer', Q('F.CrtYd')], ['uuid', uid()]],
          ['pad', Q('1'), 'thru_hole', 'circle', ['at', 0, 0], ['size', 1.6, 1.6], ['drill', 0.9],
           ['layers', Q('*.Cu'), Q('*.Mask')], ['remove_unused_layers', 'no'], ['uuid', uid()]],
          ['embedded_fonts', 'no']]
    return name, fp


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fp in (led_footprint(), arduino_footprint(), terminal_footprint(), wirepad_footprint(),
                     narrow_cap_footprint()):
        with open(os.path.join(OUT, name + '.kicad_mod'), 'w') as f:
            f.write(dump(fp) + '\n')
        print('wrote', name)


if __name__ == '__main__':
    main()
