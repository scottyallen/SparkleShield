"""Back-layer VCC connectivity estimate (shapely), for choosing pour settings.

vcc_check.py [zone_clearance] [min_width] [with_routes 0/1]
Prints how many connected pour regions the VDD pads fall into.
"""
import json
import os
import sys

import shapely
from shapely.geometry import Polygon

import geom

zc = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25
mw = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
use_routes = len(sys.argv) > 3 and sys.argv[3] == '1'
B = os.path.join(geom.STUDY, 'build')
lay = json.load(open(os.path.join(B, 'layout.json')))
pads = json.load(open(os.path.join(B, 'pads.json')))['pads']
shape = geom.LedShape(lay['variant'])
obst = []
vdd = []
for p in pads:
    if 'B' not in p['layers']:
        continue
    poly = Polygon(p['poly'])
    if p['net'] == 'VCC':
        vdd.append(poly)
    else:
        obst.append(poly.buffer(zc))
if use_routes:
    r = json.load(open(os.path.join(B, 'routes.json')))
    for it in r['items']:
        if it['net'] == 'VCC':
            continue
        if it['kind'] == 'via':
            obst.append(shapely.Point(it['x'], it['y']).buffer(0.3 + zc))
        elif it['layer'] == 'B':
            obst.append(shapely.LineString(it['pts']).buffer(it['width'] / 2 + zc))
for l in lay['leds']:
    obst.append(geom.cutout_polygon(shape, l['x'], l['y'], l['theta']).buffer(0.3))
board = geom.board_outline().buffer(-0.3)
free = board.difference(shapely.unary_union(obst))
free = free.buffer(-mw / 2 + 1e-4).buffer(mw / 2 - 1e-4)
comps = list(getattr(free, 'geoms', [free]))
counts = {}
for v in vdd:
    hit = [k for k, c in enumerate(comps) if c.distance(v) < zc + 0.01]
    counts.setdefault(tuple(hit), 0)
    counts[tuple(hit)] += 1
big = max(range(len(comps)), key=lambda k: comps[k].area)
on_big = sum(n for h, n in counts.items() if big in h)
print(f'zone clr {zc} min width {mw} routes={use_routes}: {len(comps)} regions; VDD pads on main region {on_big}/{len(vdd)};'
      f' with no region {counts.get((), 0)}')
for v, p in zip(vdd, [p for p in pads if 'B' in p['layers'] and p['net'] == 'VCC']):
    hit = [k for k, c in enumerate(comps) if c.distance(v) < zc + 0.01]
    if big not in hit:
        print('  off-main VDD', p['ref'], p['num'], [round(c, 2) for c in p['pos']])
