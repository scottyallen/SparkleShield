"""Turn a search result into placed LEDs, and draw layouts for inspection.

Usage: layout.py <results json> <combo key> [index] -> renders/candidate-<key>.png
"""
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon

import geom
import rules as R

NET_COLOURS = {'GND': '#2b6cb0', 'VDD': '#c53030', 'DIN': '#2f855a', 'DOUT': '#d69e2e'}


def site_type(res, i, j):
    pat = res['pattern']
    if pat == 'uniform':
        return 0
    if pat == 'checker':
        return (i + j + res.get('col_shift', 0)) % 2
    if pat == 'rowalt':
        return (j + res.get('row_shift', 0)) % 2
    return (i + res.get('col_shift', 0)) % 2


def place(res):
    """[(col, row, x, y, theta)] for a search result, column-major from the top-left."""
    out = []
    for i in range(res['cols']):
        for j in range(res['rows']):
            out.append((i, j, res['x0'] + i * res['px'], res['y0'] + j * res['py'],
                        res['thetas'][site_type(res, i, j)]))
    return out


def draw(shape, leds, path, title='', extra=None):
    fig, ax = plt.subplots(figsize=(8, 10))
    ol = geom.board_outline()
    ax.plot(*ol.exterior.xy, 'k-', lw=1)
    for p in geom.header_plastic():
        ax.add_patch(MplPolygon(list(p.exterior.coords), closed=True, fc='#bbbbbb', ec='none', alpha=0.6))
    for p in geom.header_pads():
        ax.add_patch(MplPolygon(list(p.exterior.coords), closed=True, fc='#b7791f', ec='none'))
    for led in leds:
        x, y, th = led[-3:]
        for k, n, poly in geom.led_polygons(shape, x, y, th):
            if k == 'pad':
                ax.add_patch(MplPolygon(list(poly.exterior.coords), closed=True, fc=NET_COLOURS[n], ec='none'))
        cut = geom.cutout_polygon(shape, x, y, th)
        ax.add_patch(MplPolygon(list(cut.exterior.coords), closed=True, fc='white', ec='k', lw=0.4))
    if extra:
        extra(ax)
    ax.set_xlim(-1, geom.W + 1)
    ax.set_ylim(geom.H + 1, -1)
    ax.set_aspect('equal')
    ax.set_title(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main():
    data = json.load(open(sys.argv[1]))
    key = sys.argv[2]
    idx = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    res = data[key]['top'][idx]
    variant = key.split('|')[0]
    shape = geom.LedShape(variant)
    leds = place(res)
    rules = R.Rules(**data[key]['rules'])
    worst, viol = R.check_layout(shape, [l[2:] for l in leds], rules)
    print(res)
    print('violations', len(viol), {k: round(v[0], 3) for k, v in worst.items()})
    name = key.replace('|', '_')
    os.makedirs(os.path.join(geom.STUDY, 'results'), exist_ok=True)
    draw(shape, [l[2:] for l in leds], os.path.join(geom.STUDY, 'results', f'candidate-{name}-{idx}.png'),
         f"{key}: {res['rows']} rows x {res['cols']} cols = {res['n']}, p=({res['px']:.3f},{res['py']:.3f}) "
         f"{res['pattern']} {res['thetas']}")


if __name__ == '__main__':
    main()
