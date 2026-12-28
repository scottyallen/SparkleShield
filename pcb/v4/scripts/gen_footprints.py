"""Write the project-local footprint library SparkleShield.pretty.

Footprints:
  LED_SK6812MINI-E_ReverseMount_HandSolder  stock MINI-E reverse-mount footprint,
      pads lengthened outward to 4.0 mm from centre, new silkscreen with a
      clear GND-corner orientation mark.
  Arduino_UNO_R3_Shield_v3                  the 32 Arduino header pads at the
      exact positions of the v3 Eagle package UNO_R3_SHIELD_NOLABELS, numbered
      like the stock MCU_Module:Arduino_UNO_R3 symbol.
  WirePad_D1.6mm_Drill0.9mm                 v3's "1,6/0,9" wire pad.

Usage: python3 gen_footprints.py   (writes ../SparkleShield.pretty)
"""
import copy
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
# The stock inner edge (2.725 - 1.35/2 = 2.05) sits only 0.306 mm from the
# cutout's corner-relief arcs (0.256 mm once KiCad counts the 0.1 mm edge
# line), under the 0.3 mm copper-to-cutout rule, so it moves out 0.07 mm.
PAD_INNER = 2.12
PAD_OUTER = 4.0
PAD_LEN = PAD_OUTER - PAD_INNER   # 1.88
PAD_CX = (PAD_OUTER + PAD_INNER) / 2  # 3.06
PAD_W = 0.82

# The v3 Eagle package puts D8 3.81 mm from D7. A real Uno has 4.064 mm
# (0.160 in) there (Arduino's board file, KiCad's Module:Arduino_UNO_R3), so the
# whole D8..SCL header moves 0.254 mm further from D7 (toward the USB end).
IOH_FIX = 4.064 - 3.81
IOH_PADS = range(23, 33)        # D8, D9, ..., SDA, SCL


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
                'outward to 4.0 mm from centre (inner edge and cutout unchanged). '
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
            out.append(['fp_rect', ['start', -4.05, -1.65], ['end', 4.05, 1.65], stroke(0.05),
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
        out.append(x)

    # Silkscreen: two long lines outside the pad rows plus a GND-corner mark.
    # Pad 1 (VSS/GND) is at (-3.05, +0.75). The lines run along the long sides
    # of the cutout only, so they stay off the pads and the neighbouring LEDs.
    # A filled dot outside the pad-1 side, at its GND end, marks the corner where
    # the part has its chamfered body corner and cut GND lead (a chamfer drawn
    # on the outline itself would sit too close to the cutout to print).
    silk = [
        line(-1.9, -1.875, 1.9, -1.875, 'F.SilkS'),
        line(-1.9, 1.875, 1.9, 1.875, 'F.SilkS'),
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
    out[idx:idx] = silk + fab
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
    # v3 pin labels on the front silkscreen
    for t in pkg.findall('text'):
        if t.get('layer') != '21' or not (t.text or '').strip():
            continue
        x = float(t.get('x'))
        y = -float(t.get('y'))
        if x < 10 and y > -43:      # labels of the D8..SCL header
            y += IOH_FIX
        fp.append(['fp_text', 'user', Q(t.text.strip()), ['at', x, y, 90], ['layer', Q('F.SilkS')],
                   ['uuid', uid()], ['effects', ['font', ['size', 0.9, 0.9], ['thickness', 0.15]]]])
    fp.append(['embedded_fonts', 'no'])
    # 3D: non-stackable male headers, plastic under the board, pins pointing
    # down out of the back toward the Arduino. Model origin = pin 1, pins run
    # along +y in footprint coordinates; 3D offsets use y-up, hence -y.
    hdr = '${KICAD10_3DMODEL_DIR}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x%02d_P2.54mm_Vertical.step'
    for n, x, y_top in ((8, 3.81, 63.5), (10, 3.81, 41.91 - IOH_FIX), (6, 52.07, 63.5), (8, 52.07, 45.72)):
        fp.append(['model', Q(hdr % n), ['offset', ['xyz', x, y_top, -1.6]], ['scale', ['xyz', 1, 1, 1]],
                   ['rotate', ['xyz', 0, 180, 0]]])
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
    for name, fp in (led_footprint(), arduino_footprint(), terminal_footprint(), wirepad_footprint()):
        with open(os.path.join(OUT, name + '.kicad_mod'), 'w') as f:
            f.write(dump(fp) + '\n')
        print('wrote', name)


if __name__ == '__main__':
    main()
