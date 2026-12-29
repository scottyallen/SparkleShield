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
    'min_clearance': layout.MIN_CLEARANCE,
    'min_copper_edge_clearance': layout.COPPER_EDGE,
    'min_hole_clearance': layout.MIN_HOLE_CLEARANCE,
    'min_hole_to_hole': layout.MIN_HOLE_TO_HOLE,
    'min_resolved_spokes': 1,
    'min_track_width': layout.MIN_TRACK,
    'min_via_diameter': 0.6,
    'min_through_hole_diameter': layout.MIN_DRILL,
    'min_via_annular_width': layout.MIN_VIA_ANNULAR,
    'min_text_height': layout.SILK_H,
})
d['board']['design_settings']['track_widths'] = [0.0, 0.25, 0.4, 0.6, 1.0]
d['board']['design_settings']['via_dimensions'] = [{'diameter': 0.0, 'drill': 0.0}, {'diameter': 0.6, 'drill': 0.3}]
cls = d['net_settings']['classes'][0]
cls.update({'clearance': layout.MIN_CLEARANCE, 'track_width': 0.25, 'via_diameter': 0.6, 'via_drill': 0.3})
power = dict(cls, name='Power', track_width=0.6, priority=0)
d['net_settings']['classes'] = [cls, power]
d['net_settings']['netclass_patterns'] = [{'netclass': 'Power', 'pattern': p} for p in ('VCC', 'GND', 'ARD_5V')]
json.dump(d, open(OUT, 'w'), indent=2)
print('wrote', OUT)

# JLCPCB manufacturing limits for a 2-layer, 1 oz board, as custom DRC rules,
# so every build.sh DRC run checks them. Each rule quotes the line of JLCPCB's
# capabilities page it came from.
JLC_SOURCE = 'https://jlcpcb.com/capabilities/pcb-capabilities'
JLC_READ = '2026-12-28'
JLC_RULES = '''\
# JLCPCB limits for a 2-layer, 1 oz FR-4 board, as custom KiCad rules.
# Source: %s, read %s.
# Rule layout follows github.com/labtroll/KiCad-DesignRules (JLCPCB.kicad_dru).
# KiCad gives later rules priority, so general rules come first.

# "Min. track width and spacing (1 oz): 1- and 2-layer 0.10 / 0.10 mm"
(rule "JLC track width"
	(condition "A.Type == 'track'")
	(constraint track_width (min 0.10mm)))

(rule "JLC copper spacing"
	(condition "A.Net != B.Net")
	(constraint clearance (min 0.10mm)))

# "SMD pad to pad clearance (different nets): 0.15mm"
(rule "JLC SMD pad to pad"
	(condition "A.Type == 'pad' && B.Type == 'pad' && A.Net != B.Net")
	(constraint clearance (min 0.15mm)))

# "Copper clearance from routed board edges: >= 0.2 mm", same for routed slots
(rule "JLC copper to routed edge or slot"
	(constraint edge_clearance (min 0.2mm)))

# "2-layer: 0.15 - 6.3 mm" drill; "Preferred Min. Via hole size: 0.2mm"
(rule "JLC hole size"
	(constraint hole_size (min 0.2mm) (max 6.3mm)))

# "Min. Non-plated holes: 0.50mm"
(rule "JLC non-plated hole size"
	(condition "A.Type == 'pad' && !A.isPlated()")
	(constraint hole_size (min 0.5mm)))

# "Via diameter should be 0.1mm (0.15mm preferred) larger than Via hole size"
(rule "JLC via annular ring"
	(condition "A.Type == 'via'")
	(constraint annular_width (min 0.075mm)))

# "PTH annular ring >= 0.20mm; 2-layer 1 oz: recommended 0.25 mm or above; absolute minimum 0.18 mm"
(rule "JLC PTH pad annular ring"
	(condition "A.Type == 'pad' && A.isPlated()")
	(constraint annular_width (min 0.20mm)))

# "Via Hole-to-Hole Spacing: 0.2mm"
(rule "JLC hole to hole"
	(constraint hole_to_hole (min 0.2mm)))

# "Pad Hole-to-Hole Spacing: 0.45mm"
(rule "JLC pad hole to pad hole"
	(condition "A.Type == 'pad' && B.Type == 'pad'")
	(constraint hole_to_hole (min 0.45mm)))

# "Via hole to Track: 0.2mm"
(rule "JLC via hole to copper"
	(condition "A.Type == 'via' && A.Net != B.Net")
	(constraint hole_clearance (min 0.2mm)))

# "PTH to Track: 0.35mm is recommended, minimum 0.28mm"
(rule "JLC PTH hole to copper"
	(condition "A.Type == 'pad' && A.isPlated() && A.Net != B.Net")
	(constraint hole_clearance (min 0.28mm)))

# "Characters width less than 0.15mm will be unidentifiable."
# "Characters height less than 40 mil (1.0mm) will be unidentifiable."
(rule "JLC silkscreen text"
	(layer "?.Silkscreen")
	(condition "A.Type == 'Text' || A.Type == 'Text Box' || A.Type == 'Field'")
	(constraint text_thickness (min 0.15mm))
	(constraint text_height (min 1.0mm)))

# "The Minimum Distance Between Pad and Silkscreen is 0.15mm."
(rule "JLC pad to silkscreen"
	(layer outer)
	(condition "A.Type == 'pad'")
	(constraint silk_clearance (min 0.15mm)))
''' % (JLC_SOURCE, JLC_READ)

# This project's own copper rules, which are tighter than JLCPCB's. A custom
# rule overrides the board setup, netclass and zone clearances for every item
# it matches (checked with kicad-cli 10.0.5: with only the JLCPCB rules above,
# the pours filled 0.10 mm from tracks instead of 0.25 mm and DRC passed), so
# the project values are restated here, after the JLCPCB rules so they win.
# Their conditions are kept narrow where a JLCPCB rule is the stricter one
# (pad hole to pad hole 0.45 mm, plated hole to copper 0.28 mm, non-plated
# holes 0.5 mm), so those JLCPCB rules stay in force.
PROJECT_RULES = '''
# This project's own rules, tighter than JLCPCB's. They come last so they win
# over the JLCPCB rules above for the items they match.
(rule "Project track width"
	(condition "A.Type == 'track'")
	(constraint track_width (min %(track)smm)))

(rule "Project copper spacing"
	(condition "A.Net != B.Net")
	(constraint clearance (min %(clr)smm)))

(rule "Project pour clearance"
	(condition "(A.Type == 'zone' || B.Type == 'zone') && A.Net != B.Net")
	(constraint clearance (min %(pour)smm)))

(rule "Project copper to edge and cutouts"
	(constraint edge_clearance (min %(edge)smm)))

(rule "Project drill size"
	(condition "A.Type == 'via' || (A.Type == 'pad' && A.isPlated())")
	(constraint hole_size (min %(drill)smm) (max 6.3mm)))

(rule "Project via annular ring"
	(condition "A.Type == 'via'")
	(constraint annular_width (min %(ann)smm)))

(rule "Project via hole to hole"
	(condition "A.Type == 'via' || B.Type == 'via'")
	(constraint hole_to_hole (min %(h2h)smm)))

(rule "Project via hole to copper"
	(condition "A.Type == 'via' && A.Net != B.Net")
	(constraint hole_clearance (min %(hclr)smm)))
''' % dict(track=layout.MIN_TRACK, clr=layout.MIN_CLEARANCE, pour=layout.POUR_CLEARANCE,
           edge=layout.COPPER_EDGE, drill=layout.MIN_DRILL, ann=layout.MIN_VIA_ANNULAR,
           h2h=layout.MIN_HOLE_TO_HOLE, hclr=layout.MIN_HOLE_CLEARANCE)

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
            '  (constraint courtyard_clearance (min %smm)))\n\n' % round(gap, 3))
    f.write(JLC_RULES)
    f.write(PROJECT_RULES)
print('wrote', DRU)
