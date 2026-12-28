"""Route the density-study board with router.py and write build/routes.json.

Inputs: build/layout.json (plan.py) and build/pads.json (gen_pcb.py).
Power: front GND pour and back VCC pour (added by gen_pcb.py); this script
routes the data chain, the DI/D6/DO/ARD_5V hookups and one GND via per LED.
"""
import json
import os
import sys
import time

import numpy as np
from scipy import ndimage

import shapely
from shapely.geometry import Polygon

import geom
import router as RT

BUILD = os.path.join(geom.STUDY, 'build')
CLR = 0.2
TRACK_W = 0.25
VIA_D = 0.6
EDGE_CLR = 0.3
RETURN_LAYER = os.environ.get('RETURN_LAYER', 'F')
CORR_IN = float(os.environ.get('CORR_IN', 1.0))
MARGIN_BAND = float(os.environ.get('MARGIN_BAND', 99))
HOP = float(os.environ.get('HOP', 0))   # 0 = plain front returns, no back hop
LINK_BACK_COST = float(os.environ.get('LINK_BACK_COST', 4.0))


def main():
    t0 = time.time()
    lay = json.load(open(os.path.join(BUILD, 'layout.json')))
    pads = json.load(open(os.path.join(BUILD, 'pads.json')))['pads']
    shape = geom.LedShape(lay['variant'])
    netid = {}

    def nid(name):
        if name not in netid:
            netid[name] = len(netid) + 1
        return netid[name]

    g = RT.Grid(geom.W, geom.H, CLR, TRACK_W, VIA_D, EDGE_CLR)
    g.add_outside(geom.board_outline(), EDGE_CLR, EDGE_CLR)
    for L in lay['leds']:
        g.add_keepout(geom.cutout_polygon(shape, L['x'], L['y'], L['theta']), EDGE_CLR, EDGE_CLR)
    pad_by = {}
    for p in pads:
        poly = Polygon(p['poly'])
        if p['drill']:
            # plated holes: keep vias' holes away too (hole-to-hole 0.25)
            g.add_via_keepout(shapely.Point(p['pos']).buffer(p['drill'] / 2), 0.25 - 0.15)
        layer = p['layers'][0] if len(p['layers']) == 1 else '*'
        g.add_copper(poly, layer, nid(p['net'] or 'nonet-%s-%s' % (p['ref'], p['num'])))
        if not p['drill']:
            # no via holes in SMD pads (hand soldering): hole edge stays outside the pad
            g.add_via_keepout(poly, 0.15 - VIA_D / 2 - RT.SAFETY)
        pad_by[(p['ref'], p['num'])] = p
    print('grid ready', f'{time.time() - t0:.0f}s', flush=True)

    items = []

    def commit(path, net):
        path = RT.smooth(g, nid(net), path)
        for it in RT.path_to_items(path):
            if it[0] == 'via':
                _, x, y = it
                items.append(dict(kind='via', x=round(x, 4), y=round(y, 4), net=net))
                g.add_copper(shapely.Point(x, y).buffer(VIA_D / 2), '*', nid(net))
            else:
                _, L, pts = it
                items.append(dict(kind='track', layer=L, pts=[(round(x, 4), round(y, 4)) for x, y in pts],
                                  width=TRACK_W, net=net))
                g.add_copper(RT.track_polygon(pts, TRACK_W), L, nid(net))

    def pp(ref, num):
        return tuple(pad_by[(ref, num)]['pos'])

    def layers_of(ref, num):
        return tuple(pad_by[(ref, num)]['layers'])

    failed = []

    def do(net, a, b, **kw):
        path = g.route(nid(net), pp(*a), [pp(*b)], start_layers=layers_of(*a), goal_layers=layers_of(*b), **kw)
        if path is None:
            failed.append((net, a, b))
            print('  FAILED', net, a, b, flush=True)
            return
        commit(path, net)

    leds = lay['leds']
    n = len(leds)
    # 1. links inside a column: on the front (stub + via at each end), so the
    #    back keeps no long walls and the VCC pour stays in one piece
    for i in range(n - 1):
        if leds[i]['col'] == leds[i + 1]['col']:
            do('N%d' % (i + 1), (leds[i]['ref'], '4'), (leds[i + 1]['ref'], '2'), layer_cost={'B': LINK_BACK_COST},
               via_cost=10)
    print('column links done', f'{time.time() - t0:.0f}s', flush=True)
    # 2. one GND via per LED (before the column returns, so the returns
    #    have to route round the vias instead of boxing them in): shortest back stub to a via that lands in the
    #    main front GND region (flood-filled from header GND pin J1-29).
    #    Cells boxed in by a column return and the front links do not count:
    #    a via there would sit on a GND island.
    gnd = nid('GND')
    free_f = (g.own['F'] == 0) | (g.own['F'] == gnd)
    lab, _ = ndimage.label(free_f, structure=np.ones((3, 3)))
    main = lab == lab[g.cell(*pp('J1', '29'))]
    print('front main GND region cells', int(main.sum()), 'of', int(free_f.sum()), flush=True)
    good = np.zeros_like(main)      # cells of GND copper already tied to the main region
    pending = []
    for L in leds:
        path = g.route(gnd, pp(L['ref'], '1'), lambda Ly, j, i: Ly == 'F' and main[j, i], start_layers=('B',),
                       via_cost=1, layer_cost={'B': 1.0})
        if path is None:
            pending.append(L)
            continue
        # stop at the via: drop the front-side tail (the pour does the rest)
        k = next(idx for idx, nd in enumerate(path) if nd[0] == 'F')
        commit(path[:k + 1], 'GND')
        for _, x, y in path[:k + 1]:
            j, i = g.cell(x, y)
            good[max(0, j - 2):j + 3, max(0, i - 2):i + 3] = True
    # Fallback for GND pads whose nearby front is a boxed-in cell (column
    # return + front links + cutouts): a back track to a neighbour's GND stub
    # or via that already reaches the main front region.
    print('GND pads needing a back tie to a neighbour:', len(pending), flush=True)
    for L in pending:
        path = g.route(gnd, pp(L['ref'], '1'), lambda Ly, j, i: Ly == 'B' and good[j, i], start_layers=('B',),
                       allow_via=False)
        if path is None:
            failed.append(('GND', L['ref']))
            print('  FAILED GND', L['ref'])
            continue
        commit(path, 'GND')
        for _, x, y in path:
            j, i = g.cell(x, y)
            good[max(0, j - 2):j + 3, max(0, i - 2):i + 3] = True
    print('GND vias done', f'{time.time() - t0:.0f}s', flush=True)
    # 3. column returns (long, on the front). A front run from the bottom of
    #    one column to the top of the next would wall the front GND pour off
    #    edge to edge, so each return dips to the back for a short stretch
    #    (HOP mm) part-way up: that leaves a gap the GND pour flows through.
    for i in range(n - 1):
        if leds[i]['col'] != leds[i + 1]['col']:
            net = 'N%d' % (i + 1)
            xm = (leds[i]['x'] + leds[i + 1]['x']) / 2
            done = False
            if HOP == 0:
                lc = {'B': 3.0} if RETURN_LAYER == 'F' else {'F': 3.0}
                # Keep the return's front copper out of the top and bottom
                # margin bands (beyond the outer cutouts): that margin is
                # where the front GND strips between returns join up. Back
                # stubs may enter the band only right at their own pad.
                X, Y = g.X, g.Y
                ys = [l['y'] for l in leds]
                band = (Y < min(ys) - MARGIN_BAND) | (Y > max(ys) + MARGIN_BAND)
                near = np.zeros_like(band)
                for ref, num in ((leds[i]['ref'], '4'), (leds[i + 1]['ref'], '2')):
                    px_, py_ = pp(ref, num)
                    near |= np.hypot(X - px_, Y - py_) < 1.3
                mask = {'F': ~band, 'B': ~band | near}
                do(net, (leds[i]['ref'], '4'), (leds[i + 1]['ref'], '2'), layer_cost=lc, via_cost=20, mask=mask)
                continue
            for yc in sorted(np.arange(12.0, 58.0, 0.25), key=lambda y: abs(y - 35.0)):
                for dx in (0.0, -0.4, 0.4, -0.8, 0.8):
                    w_lo, w_hi = (xm + dx, yc + HOP), (xm + dx, yc)     # lower and upper hop ends
                    hop = g.route(nid(net), w_lo, [w_hi], start_layers=('B',), goal_layers=('B',), allow_via=False,
                                  max_expand=4000)
                    if hop is None or not (g.via_ok(nid(net), *w_lo) and g.via_ok(nid(net), *w_hi)):
                        continue
                    a = g.route(nid(net), pp(leds[i]['ref'], '4'), [w_lo], start_layers=('B',), goal_layers=('B',),
                                layer_cost={'B': 3.0}, via_cost=20)
                    if a is None:
                        continue
                    commit(a, net)
                    commit(hop, net)
                    b = g.route(nid(net), w_hi, [pp(leds[i + 1]['ref'], '2')], start_layers=('B',),
                                goal_layers=('B',), layer_cost={'B': 3.0}, via_cost=20)
                    if b is None:
                        failed.append((net, 'return second half'))
                        print('  FAILED second half', net)
                    else:
                        commit(b, net)
                    done = True
                    break
                if done:
                    break
            if not done:
                failed.append((net, 'return hop'))
                print('  FAILED return hop', net)
    print('column returns done', f'{time.time() - t0:.0f}s', flush=True)
    # 4. hookups
    do('DI', ('SJ2', '2'), (leds[0]['ref'], '2'), layer_cost={'F': 2.0})
    do('DI', ('TP1', '1'), ('SJ2', '2'))
    do('D6', ('J1', '21'), ('SJ2', '1'), layer_cost={'B': 1.5}, via_cost=20)
    do('DO', (leds[-1]['ref'], '4'), ('TP2', '1'), layer_cost={'B': 3.0}, via_cost=20)
    do('ARD_5V', ('J1', '5'), ('SJ1', '1'), layer_cost={'F': 3.0}, via_cost=20)
    print('hookups done', f'{time.time() - t0:.0f}s', flush=True)
    json.dump(dict(items=items, failed=failed), open(os.path.join(BUILD, 'routes.json'), 'w'), indent=0)
    print('routes:', sum(1 for i in items if i['kind'] == 'track'), 'track runs,',
          sum(1 for i in items if i['kind'] == 'via'), 'vias; failed', len(failed))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
