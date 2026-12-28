"""Front-layer GND connectivity estimate (shapely): gnd_check.py [zone_clr] [min_width]"""
import json
import os
import sys

import shapely

import geom

zc = float(sys.argv[1]) if len(sys.argv) > 1 else 0.2
mw = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
B = os.path.join(geom.STUDY, 'build')
lay = json.load(open(os.path.join(B, 'layout.json')))
pads = json.load(open(os.path.join(B, 'pads.json')))['pads']
r = json.load(open(os.path.join(B, 'routes.json')))
shape = geom.LedShape(lay['variant'])
obst, gnd = [], []
for p in pads:
    if 'F' in p['layers']:
        poly = shapely.Polygon(p['poly'])
        (gnd if p['net'] == 'GND' else obst).append(poly if p['net'] == 'GND' else poly.buffer(zc))
for it in r['items']:
    if it['kind'] == 'via':
        c = shapely.Point(it['x'], it['y']).buffer(0.3)
        (gnd if it['net'] == 'GND' else obst).append(c if it['net'] == 'GND' else c.buffer(zc))
    elif it['layer'] == 'F' and it['net'] != 'GND':
        obst.append(shapely.LineString(it['pts']).buffer(it['width'] / 2 + zc))
for l in lay['leds']:
    obst.append(geom.cutout_polygon(shape, l['x'], l['y'], l['theta']).buffer(0.3))
free = geom.board_outline().buffer(-0.3).difference(shapely.unary_union(obst))
free = free.buffer(-mw / 2 + 1e-4).buffer(mw / 2 - 1e-4)
comps = list(getattr(free, 'geoms', [free]))
big = max(range(len(comps)), key=lambda k: comps[k].area)
on = sum(1 for g in gnd if comps[big].distance(g) < zc + 0.01)
print(f'front: {len(comps)} regions, GND items on main region {on}/{len(gnd)}; region areas',
      sorted(round(c.area, 1) for c in comps)[-6:])
for k, c in enumerate(comps):
    if k != big and any(c.distance(g) < zc + 0.01 for g in gnd):
        print('  island at', round(c.centroid.x, 2), round(c.centroid.y, 2), 'area', round(c.area, 1))
