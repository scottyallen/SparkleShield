"""The rules that define "fits", and an exact checker for a placed layout.

All clearances are edge-to-edge distances in mm.
"""
from dataclasses import dataclass, replace

import shapely
from shapely.strtree import STRtree

import geom


@dataclass(frozen=True)
class Rules:
    pad_gap: float = 0.5        # pad to pad, different LEDs (all treated as different nets)
    cut_web: float = 0.8        # board material between adjacent cutouts
    pad_cut: float = 0.3        # LED copper to another LED's cutout (copper-to-edge DRC rule)
    edge_cut: float = 0.8       # cutout to board outline
    edge_pad: float = 0.3       # copper to board outline (copper-to-edge DRC rule)
    hdr_plastic: float = 0.2    # LED copper / cutout to the header plastic strip
    hdr_pad: float = 0.5        # LED copper to header pad copper
    hdr_pad_cut: float = 0.3    # cutout to header pad copper
    net_aware: bool = False     # True: GND-GND and VDD-VDD pads of neighbours may sit closer

    def with_(self, **kw):
        return replace(self, **kw)


PRIMARY = Rules()


def x_limits(rules):
    """Allowed x range for LED copper and for the cutout (columns span every header row)."""
    pl_l, pl_r = geom.HDR_X[0] + geom.PLASTIC_W / 2, geom.HDR_X[1] - geom.PLASTIC_W / 2
    pad_l, pad_r = geom.HDR_X[0] + geom.HDR_PAD_R, geom.HDR_X[1] - geom.HDR_PAD_R
    cu = (max(pl_l + rules.hdr_plastic, pad_l + rules.hdr_pad), min(pl_r - rules.hdr_plastic, pad_r - rules.hdr_pad))
    cut = (max(pl_l + rules.hdr_plastic, pad_l + rules.hdr_pad_cut),
           min(pl_r - rules.hdr_plastic, pad_r - rules.hdr_pad_cut))
    return cu, cut


def y_limits(rules):
    return (rules.edge_pad, geom.H - rules.edge_pad), (rules.edge_cut, geom.H - rules.edge_cut)


def check_layout(shape, leds, rules, extra_keepouts=()):
    """Exact check of placed LEDs [(x, y, theta)]. Returns (worst margin per rule, violations).

    Margin = measured distance minus required distance; negative is a violation.
    """
    items = []   # (led index, kind, net, polygon)
    for i, (x, y, th) in enumerate(leds):
        for k, n, poly in geom.led_polygons(shape, x, y, th):
            items.append((i, k, n, poly))
    polys = [it[3] for it in items]
    tree = STRtree(polys)
    reach = max(rules.pad_gap, rules.cut_web, rules.pad_cut)
    worst, viol = {}, []

    def note(rule, margin, what):
        if margin < worst.get(rule, (1e9,))[0]:
            worst[rule] = (margin, what)
        if margin < -1e-6:
            viol.append((rule, round(margin, 4), what))

    for a, (ia, ka, na, pa) in enumerate(items):
        for b in tree.query(pa.buffer(reach)):
            ib, kb, nb, pb = items[b]
            if b <= a or ib == ia:
                continue
            d = pa.distance(pb)
            if ka == 'pad' and kb == 'pad':
                if rules.net_aware and na == nb and na in ('GND', 'VDD'):
                    continue
                note('pad_gap', d - rules.pad_gap, (ia, na, ib, nb))
            elif ka == 'cut' and kb == 'cut':
                note('cut_web', d - rules.cut_web, (ia, ib))
            else:
                note('pad_cut', d - rules.pad_cut, (ia, ib))
    outline = geom.board_outline().exterior
    plastic = shapely.unary_union(geom.header_plastic())
    hpads = shapely.unary_union(geom.header_pads())
    for i, k, n, p in items:
        e = p.distance(outline)
        if not geom.board_outline().contains(p):
            e = -e
        note('edge_' + k, e - (rules.edge_pad if k == 'pad' else rules.edge_cut), i)
        note('hdr_plastic', p.distance(plastic) - rules.hdr_plastic, i)
        note('hdr_pad' if k == 'pad' else 'hdr_pad_cut',
             p.distance(hpads) - (rules.hdr_pad if k == 'pad' else rules.hdr_pad_cut), i)
        for name, ko, clr in extra_keepouts:
            note(name, p.distance(ko) - clr, i)
    return worst, viol
