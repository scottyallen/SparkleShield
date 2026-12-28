"""Lattice search: the largest rows x columns matrix of SK6812 MINI-E LEDs on the shield.

Method
------
An LED is a set of convex pieces (4 pads, cutout pieces). Piece B of a
neighbour translated by t violates a clearance c against piece A of the LED at
the origin exactly when t lies inside (A (+) -B) dilated by c (a convex set,
"forbidden set"). For a lattice, t = (px*di, py*dj) for integer offsets, so:

* square pitch p: t moves along the ray through (di, dj); its chord through a
  forbidden set is an interval of forbidden pitches;
* non-square (px, py): for each px, the vertical line x = px*di cuts the
  forbidden set in a y-interval, i.e. an interval of forbidden py.

The count of columns (rows) that fit between the header strips (board edges)
is non-increasing in the pitch, so only the smallest allowed pitch matters.

Rotation patterns (types per lattice site (i = column, j = row)):
  uniform  every LED at theta1
  checker  theta1 where i+j even, theta2 where odd
  rowalt   theta1 on even rows, theta2 on odd rows
  colalt   theta1 on even columns, theta2 on odd columns

Usage: search.py [--quick] -> writes ../results/search.json and prints tables.
"""
import argparse
import itertools
import json
import math
import os
import sys
import time

import numpy as np
from shapely.geometry import MultiPoint, Polygon

import geom
import rules as R

PMIN, PMAX = 3.0, 10.0
OUT_DIR = os.path.join(geom.STUDY, 'results')
PATTERNS = ('uniform', 'checker', 'rowalt', 'colalt')


def ntype(pattern, ta, di, dj):
    if pattern == 'uniform':
        return 0
    step = {'checker': di + dj, 'rowalt': dj, 'colalt': di}[pattern]
    return (ta + step) % 2


def clearance(ka, na, kb, nb, rules):
    if ka == 'pad' and kb == 'pad':
        if rules.net_aware and na == nb and na in ('GND', 'VDD'):
            return None
        return rules.pad_gap
    if ka == 'cut' and kb == 'cut':
        return rules.cut_web
    return rules.pad_cut


class Forbidden:
    """Forbidden translation sets between two rotated LEDs, cached per angle pair."""

    def __init__(self, shape):
        self.shape = shape
        self.cache = {}
        self.pieces = {}

    def _pieces(self, th):
        th = round(th % 180, 6)
        if th not in self.pieces:
            self.pieces[th] = self.shape.pieces(th)
        return self.pieces[th]

    def sets(self, tha, thb, rules):
        key = (round(tha % 180, 6), round(thb % 180, 6), rules)
        if key not in self.cache:
            out = []
            for ka, na, ca, ra in self._pieces(tha):
                for kb, nb, cb, rb in self._pieces(thb):
                    c = clearance(ka, na, kb, nb, rules)
                    if c is None:
                        continue
                    d = (ca[:, None, :] - cb[None, :, :]).reshape(-1, 2)
                    hull = MultiPoint(d).convex_hull
                    m = hull.buffer(ra + rb + c - 1e-9, quad_segs=6)
                    P = np.asarray(m.exterior.coords)
                    out.append((P, float(np.hypot(P[:, 0], P[:, 1]).max())))
            self.cache[key] = out
        return self.cache[key]


def chords_vertical(P, X):
    """y-interval where the vertical lines x = X (array) cross convex closed ring P."""
    x1, y1, x2, y2 = P[:-1, 0], P[:-1, 1], P[1:, 0], P[1:, 1]
    Xc = np.asarray(X, float)[:, None]
    dx = x2 - x1
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (Xc - x1) / dx
    ok = (t >= 0) & (t <= 1) & (dx != 0)
    y = y1 + t * (y2 - y1)
    lo = np.where(ok, y, np.inf).min(1)
    hi = np.where(ok, y, -np.inf).max(1)
    return lo, hi


def offsets(k=3):
    return [(di, dj) for di in range(-k, k + 1) for dj in range(-k, k + 1) if (di, dj) != (0, 0)]


def min_allowed(lo, hi, pmin=PMIN, pmax=PMAX):
    """Smallest p in [pmin, pmax] not inside any open interval (lo, hi)."""
    keep = hi > lo
    lo, hi = lo[keep], hi[keep]
    order = np.argsort(lo)
    lo, hi = lo[order], hi[order]
    p = pmin
    for a, b in zip(lo, hi):
        if a >= p:
            break
        if b > p:
            p = b
    return p if p <= pmax else None


def allowed_segments(lo, hi, pmin=PMIN, pmax=PMAX):
    """Complement of the union of open intervals (lo, hi) within [pmin, pmax]."""
    keep = hi > lo
    order = np.argsort(lo[keep])
    lo, hi = lo[keep][order], hi[keep][order]
    segs, p = [], pmin
    for a, b in zip(lo, hi):
        if a > p:
            segs.append((p, min(a, pmax)))
        p = max(p, b)
        if p >= pmax:
            break
    if p < pmax:
        segs.append((p, pmax))
    return [(a, b) for a, b in segs if b >= a and a <= pmax]


# ---------------------------------------------------------------- counting
class Counter:
    """Max columns / rows for a pattern at a given pitch, with free grid offset."""

    def __init__(self, shape, thetas, rules):
        (cxl, cxr), (kxl, kxr) = R.x_limits(rules)
        (cyt, cyb), (kyt, kyb) = R.y_limits(rules)
        self.Lx, self.Rx, self.Ly, self.Ry = [], [], [], []
        for th in thetas:
            (a0, b0, a1, b1), (c0, d0, c1, d1) = geom.extents(shape, th)
            self.Lx.append(max(cxl - a0, kxl - c0))
            self.Rx.append(min(cxr - a1, kxr - c1))
            self.Ly.append(max(cyt - b0, kyt - d0))
            self.Ry.append(min(cyb - b1, kyb - d1))

    @staticmethod
    def _fit(p, L, Rr, types_at, nmax=40):
        best = (0, None)
        for s in (0, 1):
            for n in range(1, nmax):
                lo = max(max(L[t] for t in types_at(i, s)) - i * p for i in range(n))
                hi = min(min(Rr[t] for t in types_at(i, s)) - i * p for i in range(n))
                if lo > hi + 1e-9:
                    break
                if n > best[0]:
                    best = (n, (lo + hi) / 2, s)
        return best

    def cols(self, pattern, px):
        both = lambda i, s: (0, 1)
        if pattern == 'uniform':
            f = lambda i, s: (0,)
        elif pattern == 'colalt':
            f = lambda i, s: ((i + s) % 2,)
        else:
            f = both
        return self._fit(px, self.Lx, self.Rx, f)

    def rows(self, pattern, py):
        if pattern == 'uniform':
            f = lambda j, s: (0,)
        elif pattern == 'rowalt':
            f = lambda j, s: ((j + s) % 2,)
        else:
            f = lambda j, s: (0, 1)
        return self._fit(py, self.Ly, self.Ry, f)


# ---------------------------------------------------------------- square
def square_min_pitch(F, pattern, thetas, rules):
    segs = square_segments(F, pattern, thetas, rules)
    return segs[0][0] if segs else None


def square_segments(F, pattern, thetas, rules):
    lo, hi = [], []
    types = (0,) if pattern == 'uniform' else (0, 1)
    for ta in types:
        for di, dj in offsets():
            tb = ntype(pattern, ta, di, dj)
            if pattern == 'uniform' and (di < 0 or (di == 0 and dj < 0)):
                continue        # u and -u give the same constraints for identical LEDs
            n = math.hypot(di, dj)
            ux, uy = di / n, dj / n
            for P, rad in F.sets(thetas[ta], thetas[tb], rules):
                if n * PMIN >= rad:
                    continue
                along = P[:, 0] * ux + P[:, 1] * uy
                across = -P[:, 0] * uy + P[:, 1] * ux
                a, b = chords_vertical(np.column_stack((across, along)), [0.0])
                if a[0] < b[0]:
                    lo.append(a[0] / n)
                    hi.append(b[0] / n)
    return allowed_segments(np.array(lo), np.array(hi))


def eval_square(shape, F, pattern, thetas, rules):
    segs = square_segments(F, pattern, thetas, rules)
    if not segs:
        return None
    p = segs[0][0]
    C = Counter(shape, thetas, rules)
    nc, x0, sc = C.cols(pattern, p)
    nr, y0, sr = C.rows(pattern, p)
    # Largest allowed pitch that still fits the same matrix (slack for routing).
    ok = lambda q: C.cols(pattern, q)[0] >= nc and C.rows(pattern, q)[0] >= nr
    p_max = p
    for a, b in segs:
        if not ok(a):
            break
        if ok(b):
            p_max = b
            continue
        lo_, hi_ = a, b
        for _ in range(40):
            mid = (lo_ + hi_) / 2
            lo_, hi_ = (mid, hi_) if ok(mid) else (lo_, mid)
        p_max = lo_
        break
    return dict(pattern=pattern, thetas=list(thetas), px=float(p), py=float(p), p_max=float(p_max),
                cols=nc, rows=nr, n=nc * nr, x0=float(x0), y0=float(y0), col_shift=sc, row_shift=sr)


# ---------------------------------------------------------------- non-square
def eval_nonsquare(shape, F, pattern, thetas, rules, pxs):
    types = (0,) if pattern == 'uniform' else (0, 1)
    m = len(pxs)
    px_bad = np.zeros(m, bool)
    lo_all, hi_all = [], []          # lists of (m,) arrays of forbidden py intervals
    for ta in types:
        for di, dj in offsets():
            tb = ntype(pattern, ta, di, dj)
            for P, rad in F.sets(thetas[ta], thetas[tb], rules):
                if abs(di) * PMIN >= rad or abs(dj) * PMIN >= rad:
                    continue
                if dj == 0:
                    # horizontal neighbour: forbidden px values directly
                    a, b = chords_vertical(P[:, ::-1], [0.0])
                    if a[0] < b[0]:
                        lo_, hi_ = sorted((a[0] / di, b[0] / di))
                        px_bad |= (pxs > lo_) & (pxs < hi_)
                    continue
                if di == 0:
                    a, b = chords_vertical(P, [0.0])
                    a, b = np.full(m, a[0]), np.full(m, b[0])
                else:
                    a, b = chords_vertical(P, pxs * di)
                l, h = a / dj, b / dj
                if dj < 0:
                    l, h = h, l
                lo_all.append(l)
                hi_all.append(h)
    LO, HI = np.array(lo_all), np.array(hi_all)
    C = Counter(shape, thetas, rules)
    best = None
    col_cache = {}
    for k, px in enumerate(pxs):
        if px_bad[k]:
            continue
        nc, x0, sc = C.cols(pattern, px)
        if best and nc * 40 < best['n']:
            continue
        py = min_allowed(LO[:, k], HI[:, k])
        if py is None:
            continue
        nr, y0, sr = C.rows(pattern, py)
        n = nc * nr
        if best is None or n > best['n'] or (n == best['n'] and px * py > best['px'] * best['py']):
            best = dict(pattern=pattern, thetas=list(thetas), px=float(px), py=float(py), cols=nc, rows=nr,
                        n=n, x0=x0, y0=y0, col_shift=sc, row_shift=sr)
    return best


# ---------------------------------------------------------------- driver
def instances(quick, square):
    if square:
        st, st2 = (1.0, 15) if quick else (0.5, 5)
    else:
        st, st2 = (2.0, 45) if quick else (1.0, 45)
    for t in np.arange(0, 90 + 1e-9, st):
        yield 'uniform', (float(t), float(t))
    for pat in ('checker', 'rowalt', 'colalt'):
        for t1 in range(0, 180, st2):
            for t2 in range(0, 180, st2):
                if t2 == t1:
                    continue
                if pat == 'checker' and t2 < t1:
                    continue        # checker (t1, t2) is checker (t2, t1) shifted by one site
                yield pat, (float(t1), float(t2))


def slack(r):
    return r.get('p_max', math.sqrt(r['px'] * r['py']))


def key(r):
    return (r['n'], slack(r))


def refine(res, evalf, span, step):
    """Local grid search around a result in angle space."""
    best = res
    t1, t2 = res['thetas']
    grid = np.arange(-span, span + 1e-9, step)
    for d1 in grid:
        for d2 in (grid if res['pattern'] != 'uniform' else [d1]):
            r = evalf(res['pattern'], (float(t1 + d1), float(t2 + d2)))
            if r and key(r) > key(best):
                best = r
    return best


def run(variant, rules, square, quick, log):
    shape = geom.LedShape(variant)
    F = Forbidden(shape)
    pxs = np.round(np.arange(PMIN, PMAX, 0.02), 4)
    if square:
        evalf = lambda pat, th: eval_square(shape, F, pat, th, rules)
    else:
        evalf = lambda pat, th: eval_nonsquare(shape, F, pat, th, rules, pxs)
    results = []
    for pat, th in instances(quick, square):
        r = evalf(pat, th)
        if r:
            results.append(r)
    results.sort(key=key, reverse=True)
    # refine the best few of each pattern
    top = []
    for pat in PATTERNS:
        for r in [r for r in results if r['pattern'] == pat][:2 if quick else 3]:
            if pat == 'uniform':
                rr = refine(r, evalf, 0.5, 0.1)
            elif square:
                rr = refine(refine(r, evalf, 4.0, 1.0), evalf, 0.75, 0.25)
            else:
                rr = r      # non-square alternating patterns stay on the 15 degree grid
            top.append(rr)
    top.sort(key=key, reverse=True)
    b = top[0]
    log(f"  {variant:5s} gap {rules.pad_gap} hdr {rules.hdr_plastic} {'square' if square else 'nonsq '}"
        f"{' net-aware' if rules.net_aware else ''}: best {b['rows']}r x {b['cols']}c = {b['n']}"
        f"  p=({b['px']:.3f},{b['py']:.3f}) slack {slack(b):.3f} {b['pattern']} {b['thetas']}")
    return top, results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--only', default='', help='substring filter on the combo key')
    ap.add_argument('--out', default='search.json')
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, args.out)
    out = json.load(open(path)) if os.path.exists(path) else {}   # resume
    t0 = time.time()

    def log(s):
        print(s, f'({time.time() - t0:.0f}s)', flush=True)

    # Sanity checks against the known v4 case: 7x10 at 6.35 mm, hand-solder pads.
    shape = geom.LedShape('hand')
    F = Forbidden(shape)
    sanity = {}
    for th in (45.0, 0.0, 90.0):
        segs = square_segments(F, 'uniform', (th, th), R.PRIMARY)
        ok = any(a <= 6.35 <= b for a, b in segs)
        C = Counter(shape, (th, th), R.PRIMARY)
        nc, nr = C.cols('uniform', 6.35)[0], C.rows('uniform', 6.35)[0]
        sanity[th] = dict(pitch_6p35_allowed=ok, cols=nc, rows=nr, min_pitch=segs[0][0] if segs else None)
        log(f'sanity: uniform {th:4.0f} deg at 6.35 mm: pitch allowed={ok}, fits {nc} cols x {nr} rows'
            f' -> 7x10 feasible={ok and nc >= 7 and nr >= 10}')
    out['sanity'] = sanity

    combos = []
    for variant in ('hand', 'stock'):
        for gap in (0.3, 0.5, 1.0):
            for square in (True, False):
                combos.append((variant, R.PRIMARY.with_(pad_gap=gap), square))
    # extra variants: strict 1.0 mm iron rule at the header plastic, and net-aware power pads
    for variant in ('hand', 'stock'):
        for square in (True, False):
            combos.append((variant, R.PRIMARY.with_(hdr_plastic=1.0), square))
        combos.append((variant, R.PRIMARY.with_(net_aware=True), True))
    for variant, rules, square in combos:
        k = f"{variant}|gap{rules.pad_gap}|hdr{rules.hdr_plastic}|{'sq' if square else 'nsq'}" + \
              ('|netaware' if rules.net_aware else '')
        if args.only and args.only not in k:
            continue
        if k in out:
            continue
        top, allr = run(variant, rules, square, args.quick, log)
        out[k] = dict(rules=rules.__dict__, top=top[:6],
                      per_pattern={pat: max((r for r in top if r['pattern'] == pat), key=key, default=None)
                                   for pat in PATTERNS})
        json.dump(out, open(os.path.join(OUT_DIR, args.out), 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
