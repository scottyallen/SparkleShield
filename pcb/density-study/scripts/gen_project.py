"""Write DensityStudy.kicad_pro from project_template.json with JLCPCB-class rules."""
import json
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'DensityStudy.kicad_pro')

d = json.load(open(os.path.join(HERE, 'project_template.json')))
d['meta']['filename'] = 'DensityStudy.kicad_pro'
d['sheets'] = [[str(uuid.uuid5(uuid.NAMESPACE_URL, 'densitystudy-sheet-root')), 'Root']]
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

# Study rule beyond the fab minimums: pads of different LEDs keep the 0.5 mm
# hand-solder gap (the lattice search's primary rule), checked by DRC.
DRU = os.path.join(HERE, '..', 'DensityStudy.kicad_dru')
open(DRU, 'w').write('''(version 1)
(rule "LED pad gap"
  (constraint clearance (min 0.5mm))
  (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('D*') && B.memberOfFootprint('D*')"))
''')
print('wrote', DRU)

# kicad-cli 10.0.5 on macOS crashes in "pcb drc" (Swift "Array index out of
# range") when the project has no schematic. The study has no schematic, so
# write an empty stub sheet; DRC is run without --schematic-parity.
SCH = os.path.join(HERE, '..', 'DensityStudy.kicad_sch')
open(SCH, 'w').write('''(kicad_sch
\t(version 20250114)
\t(generator "eeschema")
\t(generator_version "10.0")
\t(uuid "%s")
\t(paper "A4")
\t(title_block (title "Sparkle Shield density study (no schematic: board-only study)"))
\t(lib_symbols)
\t(sheet_instances (path "/" (page "1")))
\t(embedded_fonts no)
)
''' % d['sheets'][0][0])
print('wrote', SCH)
