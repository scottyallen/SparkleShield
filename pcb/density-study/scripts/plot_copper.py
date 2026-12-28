"""Plot one copper layer from build/copper.json: plot_copper.py B|F [x0 y0 x1 y1] -> build/copper-<L>.png"""
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as P

import geom

L = sys.argv[1]
box = list(map(float, sys.argv[2:6])) if len(sys.argv) > 5 else [-1, -1, geom.W + 1, geom.H + 1]
d = json.load(open(os.path.join(geom.STUDY, 'build', 'copper.json')))
lay = json.load(open(os.path.join(geom.STUDY, 'build', 'layout.json')))
shape = geom.LedShape(lay['variant'])
C = {'GND': '#3182ce', 'VCC': '#e53e3e'}
fig, ax = plt.subplots(figsize=(10, 12.5))
for z in d['zones']:
    if z['layer'] == L:
        ax.add_patch(P(z['outline'], closed=True, fc=C.get(z['net'], 'grey'), alpha=0.35, ec='none'))
        for h in z['holes']:
            ax.add_patch(P(h, closed=True, fc='white', ec='none'))
for p in d['pads']:
    if L in p['layers']:
        ax.add_patch(P(p['poly'], closed=True, fc=C.get(p['net'], '#2f855a'), ec='k', lw=0.2))
for t in d['tracks']:
    if t['layer'] == L:
        ax.plot([t['a'][0], t['b'][0]], [t['a'][1], t['b'][1]], '-', color=C.get(t['net'], '#d69e2e'),
                lw=t['w'] * 72 / 25.4 * 10 * (12.5 / (box[3] - box[1])) * 0.9, solid_capstyle='round')
for v in d['vias']:
    ax.add_patch(plt.Circle((v['x'], v['y']), 0.3, fc=C.get(v['net'], '#d69e2e'), ec='k', lw=0.3))
for l in lay['leds']:
    c = geom.cutout_polygon(shape, l['x'], l['y'], l['theta'])
    ax.add_patch(P(list(c.exterior.coords), closed=True, fc='white', ec='k', lw=0.4))
ax.plot(*geom.board_outline().exterior.xy, 'k-', lw=0.8)
ax.set_xlim(box[0], box[2]); ax.set_ylim(box[3], box[1]); ax.set_aspect('equal')
ax.set_title(f'{L}.Cu')
fig.tight_layout()
name = 'copper-%s%s.png' % (L, '' if len(sys.argv) < 6 else '-zoom')
fig.savefig(os.path.join(geom.STUDY, 'build', name), dpi=100)
print(name)
