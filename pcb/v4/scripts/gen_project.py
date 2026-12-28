"""Write SparkleShield.kicad_pro from project_template.json with JLCPCB-class rules."""
import json
import os
import uuid

import layout

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(layout.PROJ, 'SparkleShield.kicad_pro')

d = json.load(open(os.path.join(HERE, 'project_template.json')))
d['meta']['filename'] = 'SparkleShield.kicad_pro'
d['sheets'] = [[str(uuid.uuid5(uuid.NAMESPACE_URL, 'sparkleshield-sheet-root')), 'Root']]
r = d['board']['design_settings']['rules']
r.update({
    'min_clearance': 0.2,
    'min_copper_edge_clearance': 0.3,
    'min_hole_clearance': 0.25,
    'min_hole_to_hole': 0.25,
    'min_resolved_spokes': 1,
    'min_track_width': 0.2,
    'min_via_diameter': 0.6,
    'min_through_hole_diameter': 0.3,
    'min_via_annular_width': 0.13,
    'min_text_height': 0.8,
})
d['board']['design_settings']['track_widths'] = [0.0, 0.25, 0.4, 0.6, 1.0]
d['board']['design_settings']['via_dimensions'] = [{'diameter': 0.0, 'drill': 0.0}, {'diameter': 0.6, 'drill': 0.3}]
cls = d['net_settings']['classes'][0]
cls.update({'clearance': 0.2, 'track_width': 0.25, 'via_diameter': 0.6, 'via_drill': 0.3})
power = dict(cls, name='Power', track_width=0.6, priority=0)
d['net_settings']['classes'] = [cls, power]
d['net_settings']['netclass_patterns'] = [{'netclass': 'Power', 'pattern': p} for p in ('VCC', 'GND', 'ARD_5V')]
json.dump(d, open(OUT, 'w'), indent=2)
print('wrote', OUT)

# Custom DRC rule. J1's back courtyard is the header plastic itself (see
# gen_footprints.py), and a capacitor's stock courtyard is its pads plus
# 0.25 mm, so a further 0.25 mm between the two keeps every capacitor pad at
# least layout.CAP_PLASTIC_MIN (0.5 mm) from the plastic. The LEDs are not in
# this rule: their pads cannot move and sit about 0.25 mm from the plastic.
DRU = os.path.join(layout.PROJ, 'SparkleShield.kicad_dru')
gap = layout.CAP_PLASTIC_MIN - 0.25
with open(DRU, 'w') as f:
    f.write('(version 1)\n'
            '(rule "Capacitors clear of the header plastic"\n'
            '  (condition "(A.Reference == \'J1\' && B.Reference == \'C*\') || '
            '(A.Reference == \'C*\' && B.Reference == \'J1\')")\n'
            '  (constraint courtyard_clearance (min %smm)))\n' % round(gap, 3))
print('wrote', DRU)
