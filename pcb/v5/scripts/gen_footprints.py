"""Write the project-local footprints of SparkleShield.pretty (all but the LED).

Footprints:
  Arduino_UNO_R3_Shield_v3                  the 32 Arduino header pads at the
      exact positions of the v3 Eagle package UNO_R3_SHIELD_NOLABELS, numbered
      like the stock MCU_Module:Arduino_UNO_R3 symbol, with the tall
      (6.0 mm double insulator) header models v4 uses: plastic against the
      back, long pins pointing down into the Uno.
  TerminalBlock_1x02_P2.54mm_Horizontal_NoPegs  JP1, the external 5V terminal.
  WirePad_D1.6mm_Drill0.9mm                 v3's "1,6/0,9" wire pad.
  SolderJumper-2_P1.016mm_Bridged_v3        v3's PAD-JUMPER-2-NC_BY_TRACE: two
      0.635 x 1.27 mm pads 1.016 mm apart, joined by a cuttable copper bridge.
  C_1206_3216Metric_Pad1.33x1.60mm_HandSolder  stock 1206 hand-solder cap
      with 1.6 mm wide pads, for the caps in the strips beside the headers (as v4).

The LED footprint, LED_WS2812D-F5_Zigzag_P2.54mm, is written by
gen_led_footprint.py from led_geometry.py.

Usage: python3 gen_footprints.py   (writes ../SparkleShield.pretty)
"""
import copy
import os
import uuid
import xml.etree.ElementTree as ET

from sexpr import Q, dump, find, parse

import layout

OUT = os.path.join(layout.PROJ, 'SparkleShield.pretty')
STOCK = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
V3_BRD = layout.V3_BRD

# The v3 Eagle package puts D8 3.81 mm from D7. A real Uno has 4.064 mm
# (0.160 in) there (Arduino's board file, KiCad's Module:Arduino_UNO_R3), so the
# whole D8..SCL header moves 0.254 mm further from D7 (toward the USB end).
IOH_FIX = 4.064 - 3.81
LABEL_H, LABEL_W, LABEL_W_LONG = 1.0, 0.75, 0.6  # header pin labels: character height, width, and width for 4 letters
IOH_PADS = range(23, 33)        # D8, D9, ..., SDA, SCL

# The four header pieces: (pins, pin x, Eagle y of pin 1). Pins run toward -y
# in Eagle (toward +y in footprint coordinates) at layout.HEADER_PITCH.
HEADER_PIECES = ((8, 3.81, 63.5), (10, 3.81, 41.91 - IOH_FIX), (6, 52.07, 63.5), (8, 52.07, 45.72))
# The XFCN PZ254V-21-40-A60-1500 tall header (6.0 mm double insulator), as v4.
# Its STEP models (gzip-compressed .stpZ) were made by v4's make_tall_header.py
# and copied into this project's SparkleShield.3dshapes, in the same frame as
# KiCad's stock PinHeader_1xNN_P2.54mm_Vertical. With ordinary headers the LED
# legs under the board would hit the Uno's USB-B shell and barrel jack; the
# tall header lifts the shield 3.46 mm (verify.py reports the clearance).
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
    # a back courtyard, one per piece. v5 has no parts on the back, so this is
    # for the 3D view and for anyone adding back-side parts later.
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
    # Pin labels on the front silkscreen. The label text and which side of the
    # header it sits on come from v3; where it sits ALONG the header does not.
    # v3 nudged its longer labels off their pins by eye (AREF by half a pitch,
    # IOR by a quarter) so they would not run into each other in Eagle's font,
    # and they come out wider in KiCad's. Here every label is centred on its own
    # pin, and the characters are drawn narrower than they are tall so that the
    # 3 and 4 letter labels fit in the 2.54 mm between pins. The height stays at
    # JLCPCB's 1.0 mm minimum.
    pad_at = {}
    for pad in pkg.findall('pad'):
        y = -float(pad.get('y'))
        if num[pad.get('name')] in IOH_PADS:
            y += IOH_FIX
        pad_at[pad.get('name')] = y
    left = {'0': ('RX',), '1': ('TX',), 'GND': ('GND@2',), 'AREF': ('AREF',)}
    left.update({str(n): ('D%d' % n,) for n in range(2, 14)})
    right = {'IOR': ('IOREF',), 'RST': ('RES',), '3v': ('3.3V',), '5v': ('5V',),
             'GND': ('GND@0', 'GND@1'), 'Vin': ('VIN',)}
    right.update({str(n): ('A%d' % n,) for n in range(6)})
    for t in pkg.findall('text'):
        label = (t.text or '').strip()
        if t.get('layer') != '21' or not label:
            continue
        x = float(t.get('x'))
        pins = (left if x < 10 else right)[label]
        y = sum(pad_at[name] for name in pins) / len(pins)
        # A 4 letter label (AREF) needs narrower letters still, or it touches its neighbour.
        width = LABEL_W if len(label) <= 3 else LABEL_W_LONG
        fp.append(['fp_text', 'user', Q(label), ['at', x, round(y, 4), 90], ['layer', Q('F.SilkS')],
                   ['uuid', uid()], ['effects', ['font', ['size', LABEL_H, width], ['thickness', 0.15]]]])
    # v3 left the two I2C pins after AREF unlabelled; v5 labels them. They sit in
    # the same column as the other labels of that header. The reserved pin at
    # the start of the power header stays blank: it does nothing.
    left_x = next(float(t.get('x')) for t in pkg.findall('text')
                  if t.get('layer') == '21' and (t.text or '').strip() == 'AREF')
    for label in ('SDA', 'SCL'):
        fp.append(['fp_text', 'user', Q(label), ['at', left_x, round(pad_at[label], 4), 90],
                   ['layer', Q('F.SilkS')], ['uuid', uid()],
                   ['effects', ['font', ['size', LABEL_H, LABEL_W], ['thickness', 0.15]]]])
    fp.append(['embedded_fonts', 'no'])
    # 3D: non-stackable male headers, plastic under the board, pins pointing
    # down out of the back toward the Arduino. Model origin = pin 1, pins run
    # along +y in footprint coordinates; 3D offsets use y-up, hence -y.
    # The models are the XFCN PZ254V-21-40-A60-1500 tall header (6.0 mm
    # double insulator), made by v4's make_tall_header.py in the same frame as
    # KiCad's stock PinHeader_1xNN_P2.54mm_Vertical, so the stock offset and
    # rotation (turned over 180 deg about y, dropped by the board thickness)
    # put the upper insulator against the back of the board and the short
    # pins up through it to be soldered on the front.
    for n, x, y_top in HEADER_PIECES:
        fp.append(['model', Q(HDR_MODEL % n), ['offset', ['xyz', x, y_top, -1.6]], ['scale', ['xyz', 1, 1, 1]],
                   ['rotate', ['xyz', 0, 180, 0]]])
    return name, fp


def header_plastic():
    """Plan-view outline of each header piece's plastic, footprint coordinates (y up is -)."""
    hw = layout.HEADER_PLASTIC_W / 2
    p = layout.HEADER_PITCH
    return [(x - hw, -y_top - p / 2, x + hw, -y_top + (n - 1) * p + p / 2) for n, x, y_top in HEADER_PIECES]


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


def jumper_footprint():
    """v3's normally-closed solder jumper, as a KiCad net-tie footprint.

    v3's PAD-JUMPER-2-NC_BY_TRACE_NO_SILK has 0.635 x 1.27 mm pads at +-0.508 mm
    joined by a trace. KiCad's stock bridged jumper (1.0 x 1.5 mm pads, 1.3 mm
    pitch) does not fit v3's SJ2 spot between the DI pad, the header and D1
    without courtyard overlaps, so this keeps v3's pads. The bridge is a
    0.5 x 0.4 mm copper strip with a mask opening over it so it can be cut,
    as on KiCad's stock bridged jumpers. No silk outline (v3 had none); the
    board labels each jumper.
    """
    name = 'SolderJumper-2_P1.016mm_Bridged_v3'
    px, pw, ph = 0.508, 0.635, 1.27
    cx, cy = px + pw / 2 + 0.2, ph / 2 + 0.2      # courtyard: pads + 0.2 mm
    fp = ['footprint', Q(name), ['version', '20260206'], ['generator', Q('pcbnew')],
          ['generator_version', Q('10.0')], ['layer', Q('F.Cu')],
          ['descr', Q('Normally-closed SMD solder jumper, the Sparkle Shield v3 PAD-JUMPER-2-NC_BY_TRACE: '
                      '0.635 x 1.27 mm pads at 1.016 mm pitch bridged by a cuttable copper strip')],
          ['tags', Q('net tie solder jumper bridged')],
          ['property', Q('Reference'), Q('REF**'), ['at', 0, -1.5, 0], ['layer', Q('F.Fab')], ['uuid', uid()],
           ['effects', ['font', ['size', 0.8, 0.8], ['thickness', 0.12]]]],
          ['property', Q('Value'), Q(name), ['at', 0, 1.5, 0], ['layer', Q('F.Fab')], ['uuid', uid()],
           ['effects', ['font', ['size', 0.8, 0.8], ['thickness', 0.12]]]],
          ['zone_connect', 1],
          ['attr', 'smd', 'exclude_from_pos_files', 'exclude_from_bom', 'allow_soldermask_bridges'],
          ['net_tie_pad_groups', Q('1, 2')],
          ['fp_poly', ['pts', ['xy', -0.25, -0.2], ['xy', 0.25, -0.2], ['xy', 0.25, 0.2], ['xy', -0.25, 0.2]],
           stroke(0), ['fill', 'yes'], ['layer', Q('F.Cu')], ['uuid', uid()]],
          ['fp_rect', ['start', -0.15, -ph / 2], ['end', 0.15, ph / 2], stroke(0), ['fill', 'yes'],
           ['layer', Q('F.Mask')], ['uuid', uid()]],
          ['fp_rect', ['start', -px - pw / 2, -ph / 2], ['end', px + pw / 2, ph / 2], stroke(0.1), ['fill', 'no'],
           ['layer', Q('F.Fab')], ['uuid', uid()]],
          ['fp_rect', ['start', round(-cx, 4), round(-cy, 4)], ['end', round(cx, 4), round(cy, 4)], stroke(0.05),
           ['fill', 'no'], ['layer', Q('F.CrtYd')], ['uuid', uid()]]]
    for num, x in (('1', -px), ('2', px)):
        fp.append(['pad', Q(num), 'smd', 'roundrect', ['at', x, 0], ['size', pw, ph],
                   ['layers', Q('F.Cu'), Q('F.Mask')], ['roundrect_rratio', 0.25], ['zone_connect', 2],
                   ['uuid', uid()]])
    fp.append(['embedded_fonts', 'no'])
    return name, fp


def narrow_cap_footprint():
    """Stock 1206 hand-solder capacitor with the pads narrowed to layout.CAP_NARROW_W (as v4).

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


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fp in (arduino_footprint(), terminal_footprint(), wirepad_footprint(), jumper_footprint(),
                     narrow_cap_footprint()):
        with open(os.path.join(OUT, name + '.kicad_mod'), 'w') as f:
            f.write(dump(fp) + '\n')
        print('wrote', name)


if __name__ == '__main__':
    main()
