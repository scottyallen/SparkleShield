"""Pick the layout to build and write build/layout.json for gen_pcb.py.

Usage: plan.py [--pattern uniform] [--t1 36.5] [--t2 36.5] [--pitch P] [--cols N] [--rows N]

LED positions come from the lattice search model (search.Counter centres the
grid in the allowed window). KiCad orientation of a back-mounted LED = model
angle + 180 (checked in gen_pcb.py: DOUT must end up below DIN).
"""
import argparse
import json
import os

import geom
import layout as L
import rules as R
import search as S

BUILD = os.path.join(geom.STUDY, 'build')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--variant', default='hand')
    ap.add_argument('--pattern', default='uniform')
    ap.add_argument('--t1', type=float, default=36.5)
    ap.add_argument('--t2', type=float, default=None)
    ap.add_argument('--pitch', type=float, default=None, help='square pitch (default: middle of the window)')
    ap.add_argument('--px', type=float, default=None)
    ap.add_argument('--py', type=float, default=None)
    ap.add_argument('--cols', type=int, default=None)
    ap.add_argument('--rows', type=int, default=None)
    ap.add_argument('--gap', type=float, default=0.5)
    args = ap.parse_args()
    rules = R.PRIMARY.with_(pad_gap=args.gap)
    shape = geom.LedShape(args.variant)
    F = S.Forbidden(shape)
    th = (args.t1, args.t2 if args.t2 is not None else args.t1)
    res = S.eval_square(shape, F, args.pattern, th, rules)
    px = args.px or args.pitch or (res['px'] + res['p_max']) / 2
    py = args.py or args.pitch or px
    C = S.Counter(shape, th, rules)
    nc, x0, _ = C.cols(args.pattern, px)
    nr, y0, _ = C.rows(args.pattern, py)
    cols, rows = args.cols or nc, args.rows or nr
    if cols < nc:     # stepped down: re-centre
        x0 += (nc - cols) * px / 2
    if rows < nr:
        y0 += (nr - rows) * py / 2
    r = dict(res, px=px, py=py, cols=cols, rows=rows, x0=x0, y0=y0, n=cols * rows)
    leds = L.place(r)
    worst, viol = R.check_layout(shape, [l[2:] for l in leds], rules)
    print(f'{rows} rows x {cols} cols = {rows * cols} at p=({px:.3f},{py:.3f}) {args.pattern} {th};'
          f' search window p {res["px"]:.3f}..{res["p_max"]:.3f}; violations {len(viol)}')
    print({k: round(v[0], 3) for k, v in worst.items()})
    assert not viol, viol[:5]
    out = dict(variant=args.variant, pattern=args.pattern, thetas=list(th), px=px, py=py, cols=cols, rows=rows,
               x0=x0, y0=y0, rules=rules.__dict__, search_window=[res['px'], res['p_max']],
               leds=[dict(ref='D%d' % (k + 1), col=c, row=rw, x=x, y=y, theta=t, kicad_rot=(t + 180) % 360)
                     for k, (c, rw, x, y, t) in enumerate(leds)])
    os.makedirs(BUILD, exist_ok=True)
    json.dump(out, open(os.path.join(BUILD, 'layout.json'), 'w'), indent=1)
    L.draw(shape, [l[2:] for l in leds], os.path.join(BUILD, 'layout.png'),
           f'{rows}x{cols} p={px:.3f} {args.pattern} {th}')


if __name__ == '__main__':
    main()
