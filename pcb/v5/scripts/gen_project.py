"""Write SparkleShield.kicad_pro from project_template.json with JLCPCB-class rules (as v4).

v4 also wrote a SparkleShield.kicad_dru that kept its back-side capacitors clear
of the header plastic; v5 has no capacitors and no back-side parts, so it has none.
"""
import json
import os
import uuid

import layout

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(layout.PROJ, 'SparkleShield.kicad_pro')

d = json.load(open(os.path.join(HERE, 'project_template.json')))
d['meta']['filename'] = 'SparkleShield.kicad_pro'
d['sheets'] = [[str(uuid.uuid5(uuid.NAMESPACE_URL, 'sparkleshield-sheet-root')), 'Root']]
# The template still names the project it came from (esp8266-led); point the
# top-level sheet at this project's schematic.
d['schematic']['top_level_sheets'] = [{
    'filename': 'SparkleShield.kicad_sch',
    'name': 'SparkleShield',
    'uuid': '00000000-0000-0000-0000-000000000000',
}]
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
