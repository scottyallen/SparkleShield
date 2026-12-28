"""Dump copper (pads, tracks, vias, filled pours) of DensityStudy.kicad_pcb to build/copper.json.
Run with KiCad's Python. Used by plot_copper.py for inspection."""
import json
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, '..'))
X0, Y0 = 100.0, 50.0
b = pcbnew.LoadBoard(os.path.join(PROJ, 'DensityStudy.kicad_pcb'))


def pts(chain):
    return [(pcbnew.ToMM(chain.CPoint(i).x) - X0, pcbnew.ToMM(chain.CPoint(i).y) - Y0) for i in range(chain.PointCount())]


out = {'zones': [], 'tracks': [], 'vias': [], 'pads': []}
for z in b.Zones():
    for lid, L in ((pcbnew.F_Cu, 'F'), (pcbnew.B_Cu, 'B')):
        if not z.IsOnLayer(lid):
            continue
        ps = z.GetFilledPolysList(lid)
        for k in range(ps.OutlineCount()):
            out['zones'].append(dict(layer=L, net=z.GetNetname(), outline=pts(ps.Outline(k)),
                                     holes=[pts(ps.Hole(k, h)) for h in range(ps.HoleCount(k))]))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        out['vias'].append(dict(x=pcbnew.ToMM(p.x) - X0, y=pcbnew.ToMM(p.y) - Y0, net=t.GetNetname()))
    else:
        s, e = t.GetStart(), t.GetEnd()
        out['tracks'].append(dict(layer='F' if t.GetLayer() == pcbnew.F_Cu else 'B', net=t.GetNetname(),
                                  w=pcbnew.ToMM(t.GetWidth()),
                                  a=(pcbnew.ToMM(s.x) - X0, pcbnew.ToMM(s.y) - Y0),
                                  b=(pcbnew.ToMM(e.x) - X0, pcbnew.ToMM(e.y) - Y0)))
for fp in b.GetFootprints():
    for p in fp.Pads():
        L = [n for n, lid in (('F', pcbnew.F_Cu), ('B', pcbnew.B_Cu)) if p.IsOnLayer(lid)]
        poly = p.GetEffectivePolygon(pcbnew.B_Cu if L == ['B'] else pcbnew.F_Cu, pcbnew.ERROR_INSIDE)
        out['pads'].append(dict(layers=L, net=p.GetNetname(), ref=fp.GetReference(), poly=pts(poly.Outline(0))))
json.dump(out, open(os.path.join(PROJ, 'build', 'copper.json'), 'w'))
print('zones', len(out['zones']), 'tracks', len(out['tracks']), 'vias', len(out['vias']))
