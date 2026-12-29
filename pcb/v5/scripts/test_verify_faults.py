"""Prove that each verify.py check can fail: plant one fault at a time in a copy
of the board, run verify.py on the copy, and expect that check (and nothing
else unexpected) to FAIL. The real board is never touched.

Run with KiCad's Python, from anywhere:
    <kicad python> scripts/test_verify_faults.py [text ...]
With arguments, only the faults whose name contains one of them are planted.
Exits non-zero if a planted fault is not caught.
"""
import os
import subprocess
import sys

import pcbnew

import layout

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(layout.PROJ, 'SparkleShield.kicad_pcb')
BUILD = os.path.join(layout.PROJ, 'build')
FAULT = os.path.join(BUILD, 'fault', 'SparkleShield.kicad_pcb')


def move(fp, dx, dy):
    p = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(dx), p.y + pcbnew.FromMM(dy)))


def net_of(b, ref, num):
    return b.FindFootprintByReference(ref).FindPadByNumber(num).GetNet()


def f_led_moved(b):
    move(b.FindFootprintByReference('D37'), 0.02, 0)


def f_sj1_moved(b):
    move(b.FindFootprintByReference('SJ1'), 0, 0.05)


def f_header_pad_moved(b):
    p = b.FindFootprintByReference('J1').FindPadByNumber('21')
    q = p.GetPosition()
    p.SetPosition(pcbnew.VECTOR2I(q.x, q.y + pcbnew.FromMM(0.1)))


def f_led_turned(b):
    fp = b.FindFootprintByReference('D12')
    fp.SetOrientationDegrees(fp.GetOrientationDegrees() + 180)


def f_chain_broken(b):
    b.FindFootprintByReference('D20').FindPadByNumber('1').SetNet(net_of(b, 'D21', '1'))


def f_vdd_on_gnd(b):
    b.FindFootprintByReference('D5').FindPadByNumber('2').SetNet(b.FindNet('GND'))


def f_gnd_on_vcc(b):
    b.FindFootprintByReference('D66').FindPadByNumber('3').SetNet(b.FindNet('VCC'))


def f_pin_function(b):
    b.FindFootprintByReference('D9').FindPadByNumber('4').SetPinFunction('DOUT')


def f_di_unwired(b):
    b.FindFootprintByReference('SJ2').FindPadByNumber('2').SetNet(b.FindNet('GND'))


def f_pad_grown(b):
    p = b.FindFootprintByReference('D33').FindPadByNumber('2')
    p.SetSize(pcbnew.VECTOR2I_MM(4.6, 4.6))


def f_model_offset(b):
    # Index the live list: list(fp.Models()) holds copies, and editing a
    # copy's m_Offset in place leaves the board unchanged.
    b.FindFootprintByReference('D44').Models()[0].m_Offset = pcbnew.VECTOR3D(0.3, 0, 0)


def f_model_missing(b):
    b.FindFootprintByReference('D2').Models().clear()


def f_ordinary_header(b):
    # J1 back to KiCad's stock single-insulator header: the shield drops to
    # layout.STACK_GAP_STD and the joints over the USB-B shell and jack clash.
    # Index into the footprint's own list: changes made through an iterator are lost.
    models = b.FindFootprintByReference('J1').Models()
    for i in range(len(models)):
        n = int(models[i].m_Filename.split('PinHeader_1x')[1][:2])
        models[i].m_Filename = ('${KICAD10_3DMODEL_DIR}/Connector_PinHeader_2.54mm.3dshapes/'
                                'PinHeader_1x%02d_P2.54mm_Vertical.step' % n)


def f_cap_near_plastic(b):
    # C8 sits 0.56 mm from the D0-D7 header plastic; 0.3 mm closer is too close.
    move(b.FindFootprintByReference('C8'), 0.3, 0)


def f_cap_over_usb(b):
    # C11 moved over the USB-B shell, and ordinary headers so the room under it runs out.
    move(b.FindFootprintByReference('C11'), 14.0, 8.0)
    f_ordinary_header(b)


def f_cap_on_signal(b):
    b.FindFootprintByReference('C3').FindPadByNumber('1').SetNet(net_of(b, 'D25', '1'))


def f_net_needs_cap(b):
    # Cut JP1 pin 1's own way into the front VCC pour: its only remaining path
    # to VCC is then C15's pad and stub. The pad's zone connection is set to
    # none on both layers, so only the cap's trace reaches it.
    p = b.FindFootprintByReference('JP1').FindPadByNumber('1')
    p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_NONE)
    b.FindFootprintByReference('JP1').SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_NONE)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())


# (name, fault, text that must appear in a FAIL line)
FAULTS = [
    ('LED moved 0.02 mm', f_led_moved, 'D1..D70 at v3'),
    ('SJ1 moved 0.05 mm', f_sj1_moved, 'SJ1 at v3'),
    ('header pad D6 moved 0.1 mm', f_header_pad_moved, '22 pads'),
    ('LED turned half a turn', f_led_turned, 'pin 4 DIN toward the previous LED'),
    ('chain broken at D20', f_chain_broken, 'D(n) pin 1 DOUT -> D(n+1) pin 4 DIN'),
    ('D5 VDD on GND', f_vdd_on_gnd, 'pin 2 (VDD) on VCC'),
    ('D66 GND on VCC', f_gnd_on_vcc, 'pin 3 (GND) on GND'),
    ('D9 pin 4 named DOUT', f_pin_function, 'pin function'),
    ('DI pad cut off D1', f_di_unwired, 'D1 pin 4 DIN = SJ2'),
    ('D33 VDD pad grown to 4.6 mm', f_pad_grown, 'pad-pad gap'),
    ('D44 model shifted 0.3 mm', f_model_offset, 'centre of its own pad'),
    ('D2 model removed', f_model_missing, 'centre of its own pad'),
    ('ordinary headers instead of the tall ones', f_ordinary_header, 'clear it by'),
    ('C8 0.3 mm closer to the header plastic', f_cap_near_plastic, 'clears the header plastic'),
    ('C11 over the USB-B shell on ordinary headers', f_cap_over_usb, 'capacitors over the USB-B shell'),
    ('C3 pad 1 on a data net', f_cap_on_signal, 'pad 1 on VCC'),
    ('JP1 pin 1 reaching VCC only through C15', f_net_needs_cap, 'no net depends on a cap'),
]

os.makedirs(os.path.dirname(FAULT), exist_ok=True)
missed = []
picked = [f for f in FAULTS if not sys.argv[1:] or any(w in f[0] for w in sys.argv[1:])]
for name, fault, want in picked:
    b = pcbnew.LoadBoard(BOARD)
    fault(b)
    b.Save(FAULT)
    res = subprocess.run([sys.executable, os.path.join(HERE, 'verify.py'), FAULT],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    fails = [ln for ln in res.stdout.splitlines() if ln.startswith('FAIL ')]
    caught = res.returncode != 0 and any(want in ln for ln in fails)
    print('%s %s: verify exit %d, %d FAIL line(s)' % ('CAUGHT' if caught else 'MISSED', name, res.returncode, len(fails)))
    for ln in fails:
        print('     ', ln[:150])
    if not caught:
        missed.append(name)
    os.remove(FAULT)
print('== %d of %d planted faults caught' % (len(picked) - len(missed), len(picked)))
sys.exit(1 if missed else 0)
