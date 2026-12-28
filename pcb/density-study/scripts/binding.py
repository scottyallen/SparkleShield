"""What stops one more column / one more row (square pitch, uniform rotation).

For each angle: the smallest legal pitch (LED-to-LED rules) versus the largest
pitch at which 8 columns (12 rows) would fit between the header strips (board
edges). One more column needs the first to be <= the second.

Usage: binding.py [hand|stock] [gap] -> prints the closest angles and writes results/binding-<variant>.json
"""
import json
import os
import sys

import numpy as np

import geom
import rules as R
import search as S


def largest_pitch_for(C, fn, n, lo=3.0, hi=10.0):
    if fn('uniform', lo)[0] < n:
        return None
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fn('uniform', mid)[0] >= n else (lo, mid)
    return lo


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else 'hand'
    gap = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    rules = R.PRIMARY.with_(pad_gap=gap)
    shape = geom.LedShape(variant)
    F = S.Forbidden(shape)
    rows = []
    for th in np.arange(0, 90.01, 0.5):
        segs = S.square_segments(F, 'uniform', (th, th), rules)
        pmin = segs[0][0]
        C = S.Counter(shape, (th, th), rules)
        rows.append(dict(theta=float(th), pmin=pmin, cols=C.cols('uniform', pmin)[0],
                         rows=C.rows('uniform', pmin)[0], C=C))
    best = max(rows, key=lambda r: (r['cols'] * r['rows'], -r['pmin']))
    bc, br = best['cols'], best['rows']
    print(f'{variant} gap {gap}: best uniform {br}r x {bc}c at {best["theta"]} deg, min pitch {best["pmin"]:.3f}')
    for r in rows:
        C = r.pop('C')
        r['n'] = r['cols'] * r['rows']
        r['p_for_cols'] = largest_pitch_for(C, C.cols, bc + 1)    # largest pitch giving bc+1 columns
        r['p_for_rows'] = largest_pitch_for(C, C.rows, br + 1)
        # with one more column, do the rows still fit? (and vice versa)
        r['rows_at_p_cols'] = C.rows('uniform', r['p_for_cols'])[0] if r['p_for_cols'] else 0
        r['cols_at_p_rows'] = C.cols('uniform', r['p_for_rows'])[0] if r['p_for_rows'] else 0
    for what, key, n_new in (('column', 'p_for_cols', bc + 1), ('row', 'p_for_rows', br + 1)):
        cand = [r for r in rows if r[key]]
        r = min(cand, key=lambda r: r['pmin'] - r[key])
        print(f'  {n_new} {what}s: closest at {r["theta"]} deg needs pitch <= {r[key]:.3f}, '
              f'LED-to-LED rules need >= {r["pmin"]:.3f} (short by {r["pmin"] - r[key]:.3f} mm)')
    json.dump(rows, open(os.path.join(geom.STUDY, 'results', f'binding-{variant}-gap{gap}.json'), 'w'), indent=0)


if __name__ == '__main__':
    main()
