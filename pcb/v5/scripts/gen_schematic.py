"""Generate SparkleShield.kicad_sch (KiCad 10) for the Sparkle Shield v5, and
the project symbol library SparkleShield.kicad_sym that holds the WS2812D-F5.

The netlist is the v3 one plus optional shared decoupling (v4's scheme and parts):
  Arduino 5V -> SJ1 (bridged solder jumper) -> VCC
  Arduino D6 -> SJ2 (bridged solder jumper) -> DI -> D1 DIN, wire pad TP1 "DI"
  D1..D70 daisy chain, D70 DOUT -> wire pad TP2 "DO"
  JP1 screw terminal: pin 1 VCC, pin 2 GND
  Arduino GND x3 -> GND; all other Arduino pins no-connect
  C1..C14 100 nF and C15 10 uF, each VCC to GND (optional: nothing else
  depends on them, so a board with none fitted works the same)

The LED bought is the WS2812D-F5-V6 (LCSC C55629711): the same drawing and pin
order as the WS2812D-F5, but its datasheet (V1.1, page 6) shows 100 nF per LED
and it takes colour data in RGB order, not GRB. The symbol keeps the name
WS2812D-F5; the value is the V6 part.

WS2812D-F5 pins (Worldsemi datasheet, led_geometry.PINS): 1 DOUT, 2 VDD,
3 GND, 4 DIN. KiCad has no WS2812D symbol, so SparkleShield:WS2812D-F5 is the
stock LED:WS2812B drawing with its pins renumbered to that order.

Usage: python3 gen_schematic.py
"""
import os
import uuid

from sexpr import Q, dump, find, find_all, load_lib_symbol

import layout
import led_geometry

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(layout.PROJ, 'SparkleShield.kicad_sch')
SYMLIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/'
LOCAL_SYMLIB = os.path.join(layout.PROJ, 'SparkleShield.kicad_sym')
PROJECT = 'SparkleShield'
LED_SYM = 'WS2812D-F5'

_UID = [0]


def uid():
    _UID[0] += 1
    return Q(str(uuid.uuid5(uuid.NAMESPACE_URL, 'sparkleshield-sch-%d' % _UID[0])))


SHEET_UUID = Q(str(uuid.uuid5(uuid.NAMESPACE_URL, 'sparkleshield-sheet-root')))

LIBS = {
    'SparkleShield:' + LED_SYM: (LOCAL_SYMLIB, LED_SYM),
    'Jumper:SolderJumper_2_Bridged': ('Jumper', 'SolderJumper_2_Bridged'),
    'Connector:Screw_Terminal_01x02': ('Connector', 'Screw_Terminal_01x02'),
    'Connector:TestPoint': ('Connector', 'TestPoint'),
    'Device:C': ('Device', 'C'),
    'MCU_Module:Arduino_UNO_R3': ('MCU_Module', 'Arduino_UNO_R3'),
    'power:VCC': ('power', 'VCC'),
    'power:GND': ('power', 'GND'),
    'power:PWR_FLAG': ('power', 'PWR_FLAG'),
}

FP = {
    'LED': 'SparkleShield:LED_WS2812D-F5_Zigzag_P2.54mm',
    'SJ': 'SparkleShield:SolderJumper-2_P1.016mm_Bridged_v3',
    'JP1': 'SparkleShield:TerminalBlock_1x02_P2.54mm_Horizontal_NoPegs',
    'TP': 'SparkleShield:WirePad_D1.6mm_Drill0.9mm',
    'J1': 'SparkleShield:Arduino_UNO_R3_Shield_v3',
    'C': 'Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder',
}


class Sheet:
    def __init__(self):
        self.lib_cache = {}
        self.pin_tables = {}
        self.items = []
        self.pwr_n = 0
        self.flg_n = 0

    def lib(self, lib_id):
        if lib_id not in self.lib_cache:
            libfile, name = LIBS[lib_id]
            path = libfile if os.path.isabs(libfile) else SYMLIB + libfile + '.kicad_sym'
            sym = load_lib_symbol(path, name)
            sym = list(sym)
            sym[1] = Q(lib_id)
            self.lib_cache[lib_id] = sym
            pins = {}
            for sub in find_all(sym, 'symbol'):
                for p in find_all(sub, 'pin'):
                    at = find(p, 'at')
                    pins.setdefault(find(p, 'number')[1], []).append((float(at[1]), float(at[2])))
            self.pin_tables[lib_id] = pins
        return self.lib_cache[lib_id]

    def pin(self, lib_id, x, y, number):
        """Absolute sheet position of a pin end for an unrotated, unmirrored symbol."""
        self.lib(lib_id)
        px, py = self.pin_tables[lib_id][number][0]
        return (round(x + px, 4), round(y - py, 4))

    def symbol(self, lib_id, ref, value, x, y, footprint='', fields_at=None, hide_ref=False,
               hide_value=False, in_bom=True, on_board=True, extra_props=None):
        sym = self.lib(lib_id)
        props = {p[1]: p for p in find_all(sym, 'property')}
        rx, ry = fields_at[0] if fields_at else (x + 2.54, y - 2.54)
        vx, vy = fields_at[1] if fields_at else (x + 2.54, y + 2.54)

        def prop(name, val, px, py, hide=False, justify=None):
            eff = ['effects', ['font', ['size', 1.27, 1.27]]]
            if justify:
                eff.append(['justify', justify])
            node = ['property', Q(name), Q(val), ['at', px, py, 0]]
            if hide:
                node.append(['hide', 'yes'])
            node += [['show_name', 'no'], ['do_not_autoplace', 'no'], eff]
            return node

        node = ['symbol', ['lib_id', Q(lib_id)], ['at', x, y, 0], ['unit', 1], ['body_style', 1],
                ['exclude_from_sim', 'no'], ['in_bom', 'yes' if in_bom else 'no'],
                ['on_board', 'yes' if on_board else 'no'], ['in_pos_files', 'yes' if in_bom else 'no'],
                ['dnp', 'no'], ['uuid', uid()],
                prop('Reference', ref, rx, ry, hide=hide_ref, justify='left'),
                prop('Value', value, vx, vy, hide=hide_value, justify='left'),
                prop('Footprint', footprint, x, y, hide=True),
                prop('Datasheet', props['Datasheet'][2] if 'Datasheet' in props else '', x, y, hide=True),
                prop('Description', props['Description'][2] if 'Description' in props else '', x, y, hide=True)]
        for k, v in (extra_props or {}).items():
            node.append(prop(k, v, x, y, hide=True))
        for num in sorted(self.pin_tables[lib_id]):
            node.append(['pin', Q(num), ['uuid', uid()]])
        node.append(['instances', ['project', Q(PROJECT), ['path', Q('/' + SHEET_UUID), ['reference', Q(ref)],
                                                            ['unit', 1]]]])
        self.items.append(node)

    def power(self, kind, x, y):
        """kind: VCC / GND / PWR_FLAG, pin at (x, y)."""
        if kind == 'PWR_FLAG':
            self.flg_n += 1
            ref = '#FLG%02d' % self.flg_n
        else:
            self.pwr_n += 1
            ref = '#PWR%03d' % self.pwr_n
        if kind == 'GND':
            fa = ((x, y + 6.35), (x, y + 3.81))
        else:
            fa = ((x, y - 6.35), (x, y - 3.81))
        self.symbol('power:' + kind, ref, kind, x, y, fields_at=fa, hide_ref=True, in_bom=False, on_board=False)
        # centre the value text
        find(self.items[-1], 'property')  # no-op, keeps structure obvious

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            self.items.append(['wire', ['pts', ['xy', a[0], a[1]], ['xy', b[0], b[1]]],
                               ['stroke', ['width', 0], ['type', 'default']], ['uuid', uid()]])

    def junction(self, x, y):
        self.items.append(['junction', ['at', x, y], ['diameter', 0], ['color', 0, 0, 0, 0], ['uuid', uid()]])

    def label(self, name, x, y, rot=0, justify='left bottom'):
        self.items.append(['label', Q(name), ['at', x, y, rot],
                           ['effects', ['font', ['size', 1.27, 1.27]], ['justify', justify]], ['uuid', uid()]])

    def no_connect(self, x, y):
        self.items.append(['no_connect', ['at', x, y], ['uuid', uid()]])

    def text(self, s, x, y, size=1.27):
        self.items.append(['text', Q(s), ['exclude_from_sim', 'no'], ['at', x, y, 0],
                           ['effects', ['font', ['size', size, size]], ['justify', 'left', 'bottom']],
                           ['uuid', uid()]])

    def write(self, path):
        root = ['kicad_sch', ['version', '20260101'], ['generator', Q('eeschema')],
                ['generator_version', Q('10.0')], ['uuid', SHEET_UUID], ['paper', Q('A3')],
                ['title_block', ['title', Q('Sparkle Shield ' + layout.LABEL)], ['date', Q('2026-12-28')], ['rev', Q('v5')],
                 ['company', Q('Scotty Allen - CC-BY-SA')],
                 ['comment', 1, Q('70 x WS2812D-F5 5 mm through-hole LEDs (legs bent into a zigzag), 7 x 10 matrix, chain D1..D70')],
                 ['comment', 2, Q('Same netlist as v3: Arduino D6 -> SJ2 -> DI, Arduino 5V -> SJ1 -> VCC')]],
                ['lib_symbols'] + [self.lib_cache[k] for k in sorted(self.lib_cache)]]
        root += self.items
        root.append(['sheet_instances', ['path', Q('/'), ['page', Q('1')]]])
        root.append(['embedded_fonts', 'no'])
        with open(path, 'w') as f:
            f.write(dump(root) + '\n')


def build():
    s = Sheet()
    A = 'MCU_Module:Arduino_UNO_R3'

    # ---------------- Arduino ----------------
    jx, jy = 60.96, 106.68
    s.symbol(A, 'J1', 'Arduino_UNO_R3', jx, jy, FP['J1'], fields_at=((jx - 10.16, jy - 29.21), (jx + 5.08, jy + 31.75)))
    p5 = s.pin(A, jx, jy, '5')
    s.wire(p5, (p5[0], 76.2 - 15.24), (78.74, 76.2 - 15.24))
    s.label('ARD_5V', p5[0] + 1.27, 60.96)
    d6 = s.pin(A, jx, jy, '21')
    s.wire(d6, (d6[0] - 10.16, d6[1]))
    s.label('D6', d6[0] - 10.16, d6[1], rot=180, justify='right bottom')
    g = [s.pin(A, jx, jy, n) for n in ('29', '6', '7')]
    ybus = g[0][1] + 5.08
    for p in g:
        s.wire(p, (p[0], ybus))
    s.wire((g[0][0], ybus), (g[1][0], ybus), (g[2][0], ybus))
    s.junction(g[1][0], ybus)
    s.wire((g[1][0], ybus), (g[1][0], ybus + 2.54))
    s.power('GND', g[1][0], ybus + 2.54)
    s.wire((g[2][0], ybus), (g[2][0] + 7.62, ybus))
    s.power('PWR_FLAG', g[2][0] + 7.62, ybus)
    used = {'5', '21', '29', '6', '7'}
    for n in [str(i) for i in range(1, 33)]:
        if n not in used:
            s.no_connect(*s.pin(A, jx, jy, n))
    s.text('Unused Arduino pins are marked no-connect.\nThe shield only uses 5V, GND and D6 (same as v3).',
           jx - 25.4, jy + 45.72)

    # ---------------- 5V jumper SJ1 -> VCC ----------------
    J = 'Jumper:SolderJumper_2_Bridged'
    sx, sy = 83.82, 60.96
    s.symbol(J, 'SJ1', 'SolderJumper_NC', sx, sy, FP['SJ'], fields_at=((sx - 3.81, sy - 5.08), (sx - 6.35, sy + 3.81)), in_bom=False,
             extra_props={'Note': 'Normally closed (copper bridge). Cut to disconnect Arduino 5V from the LEDs.'})
    a = s.pin(J, sx, sy, '1')
    b = s.pin(J, sx, sy, '2')
    assert a == (78.74, 60.96), a
    s.wire(b, (b[0] + 7.62, b[1]))
    s.junction(b[0] + 7.62, b[1])
    s.wire((b[0] + 7.62, b[1]), (b[0] + 7.62, b[1] - 5.08))
    s.power('VCC', b[0] + 7.62, b[1] - 5.08)
    s.wire((b[0] + 7.62, b[1]), (b[0] + 15.24, b[1]))
    s.power('PWR_FLAG', b[0] + 15.24, b[1])

    # ---------------- External 5V screw terminal JP1 ----------------
    T = 'Connector:Screw_Terminal_01x02'
    tx, ty = 45.72, 40.64
    s.symbol(T, 'JP1', 'Ext 5V', tx, ty, FP['JP1'], fields_at=((tx - 2.54, ty - 5.08), (tx - 2.54, ty + 5.08)))
    t1 = s.pin(T, tx, ty, '1')
    t2 = s.pin(T, tx, ty, '2')
    s.wire(t1, (t1[0] - 7.62, t1[1]), (t1[0] - 7.62, t1[1] - 5.08))
    s.power('VCC', t1[0] - 7.62, t1[1] - 5.08)
    s.wire(t2, (t2[0] - 12.7, t2[1]), (t2[0] - 12.7, t2[1] + 5.08))
    s.power('GND', t2[0] - 12.7, t2[1] + 5.08)
    s.text('External 5V input (pin 1 = +5V/VCC, pin 2 = GND).\nCut SJ1 when powering the LEDs from here\n'
           'and not from the Arduino.', 22.86, 22.86)

    # ---------------- Decoupling capacitors (optional) ----------------
    C = 'Device:C'
    num_small = layout.NUM_SMALL_CAPS
    s.text('Optional shared decoupling: %d x 100nF round the LED grid, 1 x 10uF beside JP1, all on the back.\n'
           'Nothing else depends on them: fit all, some or none.' % num_small, 22.86, 172.72)
    per_row = 8
    for i in range(num_small + 1):
        cx = 25.4 + (i % per_row) * 15.24
        cy = 187.96 + (i // per_row) * 25.4
        ref = 'C%d' % (i + 1)
        val = '10uF' if i == num_small else '100nF'
        # The caps in the narrow strips beside the header plastic get 1.6 mm wide pads.
        cfp = 'SparkleShield:' + layout.CAP_NARROW_FP if ref in layout.NARROW_CAPS else FP['C']
        s.symbol(C, ref, val, cx, cy, cfp, fields_at=((cx + 2.54, cy - 1.27), (cx + 2.54, cy + 1.27)),
                 extra_props={'LCSC': layout.CAP_LCSC[val]})
        p1 = s.pin(C, cx, cy, '1')
        p2 = s.pin(C, cx, cy, '2')
        s.wire(p1, (p1[0], p1[1] - 2.54))
        s.power('VCC', p1[0], p1[1] - 2.54)
        s.wire(p2, (p2[0], p2[1] + 2.54))
        s.power('GND', p2[0], p2[1] + 2.54)

    # ---------------- LED chain ----------------
    L = 'SparkleShield:' + LED_SYM
    pin = {name: str(num) for num, name in led_geometry.PINS.items()}   # DOUT 1, VDD 2, GND 3, DIN 4
    x0, y0, dx, dy = 165.1, 50.8, 22.86, 30.48
    s.text('LED chain D1 -> D70. Each row below is one physical column of the board (top to bottom), '
           'so D(n) DOUT feeds D(n+1) DIN.', x0 - 15.24, y0 - 22.86)
    for n in range(1, 71):
        r, k = divmod(n - 1, 10)
        x, y = x0 + k * dx, y0 + r * dy
        s.symbol(L, 'D%d' % n, layout.LED_VALUE, x, y, FP['LED'], fields_at=((x + 2.54, y - 6.35), (x + 2.54, y + 6.35)),
                 hide_value=True, extra_props={'LCSC': layout.LED_LCSC})
        vdd = s.pin(L, x, y, pin['VDD'])
        vss = s.pin(L, x, y, pin['GND'])
        din = s.pin(L, x, y, pin['DIN'])
        dout = s.pin(L, x, y, pin['DOUT'])
        s.wire(vdd, (vdd[0], vdd[1] - 2.54))
        s.power('VCC', vdd[0], vdd[1] - 2.54)
        s.wire(vss, (vss[0], vss[1] + 2.54))
        s.power('GND', vss[0], vss[1] + 2.54)
        if k < 9:
            nxt = s.pin(L, x + dx, y, pin['DIN'])
            s.wire(dout, nxt)
        elif n < 70:
            s.wire(dout, (dout[0] + 5.08, dout[1]))
            s.label('D%d-D%d' % (n, n + 1), dout[0] + 5.08, dout[1])
            nd = s.pin(L, x0, y + dy, pin['DIN'])
            s.wire((nd[0] - 5.08, nd[1]), nd)
            s.label('D%d-D%d' % (n, n + 1), nd[0] - 5.08, nd[1], rot=180, justify='right bottom')
        if n == 1:
            # DI: D1 DIN <- SJ2 <- D6, with wire pad TP1
            jxp = din[0] - 2.54
            s.wire(din, (jxp, din[1]))
            s.junction(jxp, din[1])
            s.symbol('Connector:TestPoint', 'TP1', 'DI', jxp, din[1], FP['TP'],
                     fields_at=((jxp - 1.27, din[1] - 6.35), (jxp - 1.27, din[1] - 4.445)))
            sj2x = jxp - 7.62 - 5.08
            s.symbol(J, 'SJ2', 'SolderJumper_NC', sj2x, din[1], FP['SJ'],
                     fields_at=((sj2x - 3.81, din[1] - 5.08), (sj2x - 6.35, din[1] + 3.81)), in_bom=False,
                     extra_props={'Note': 'Normally closed (copper bridge). Cut to disconnect Arduino D6.'})
            sb = s.pin(J, sj2x, din[1], '2')
            sa = s.pin(J, sj2x, din[1], '1')
            s.wire(sb, (jxp, din[1]))
            s.label('DI', sb[0] + 1.27, din[1])
            s.wire((sa[0] - 7.62, sa[1]), sa)
            s.label('D6', sa[0] - 7.62, sa[1], rot=180, justify='right bottom')
        if n == 70:
            tpx = dout[0] + 5.08
            s.wire(dout, (tpx, dout[1]))
            s.label('DO', dout[0] + 1.27, dout[1])
            s.symbol('Connector:TestPoint', 'TP2', 'DO', tpx, dout[1], FP['TP'],
                     fields_at=((tpx + 1.27, dout[1] - 6.35), (tpx + 1.27, dout[1] - 4.445)))
    s.write(OUT)
    print('wrote', OUT)


def write_led_symbol():
    """SparkleShield.kicad_sym: LED:WS2812B redrawn as the WS2812D-F5 (pins renumbered)."""
    sym = load_lib_symbol(SYMLIB + 'LED.kicad_sym', 'WS2812B')
    renumber = {'VDD': '2', 'DOUT': '1', 'VSS': '3', 'DIN': '4'}
    assert {renumber[k] for k in renumber} == {str(n) for n in led_geometry.PINS}
    assert all(led_geometry.PINS[int(v)] == (k if k != 'VSS' else 'GND') for k, v in renumber.items())

    def walk(node):
        out = []
        for x in node:
            if isinstance(x, list):
                x = walk(x)
                if x and x[0] == 'symbol' and isinstance(x[1], str):
                    x[1] = Q(x[1].replace('WS2812B', LED_SYM))
                if x and x[0] == 'pin':
                    pname = find(x, 'name')[1]
                    find(x, 'number')[1] = Q(renumber[pname])
                    if pname == 'VSS':
                        find(x, 'name')[1] = Q('GND')
                if x and x[0] == 'property':
                    val = {'Value': LED_SYM, 'Footprint': FP['LED'],
                           'Datasheet': 'https://www.world-semi.com',
                           'Description': 'WS2812D-F5 / WS2812D-F5-V6 5 mm through-hole RGB LED with integrated '
                                          'controller (1 DOUT, 2 VDD, 3 GND, 4 DIN; the V6 takes RGB colour order)',
                           'ki_fp_filters': 'LED*WS2812D*F5*'}.get(x[1])
                    if val is not None:
                        x[2] = Q(val)
            out.append(x)
        return out
    sym = walk(sym)
    sym[1] = Q(LED_SYM)
    lib = ['kicad_symbol_lib', ['version', '20251024'], ['generator', Q('kicad_symbol_editor')],
           ['generator_version', Q('10.0')], sym]
    with open(LOCAL_SYMLIB, 'w') as f:
        f.write(dump(lib) + '\n')
    with open(os.path.join(layout.PROJ, 'sym-lib-table'), 'w') as f:
        f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "SparkleShield") (type "KiCad") '
                '(uri "${KIPRJMOD}/SparkleShield.kicad_sym") (options "") (descr "Sparkle Shield v5 local symbols"))\n)\n')
    print('wrote', LOCAL_SYMLIB)


if __name__ == '__main__':
    write_led_symbol()
    build()
