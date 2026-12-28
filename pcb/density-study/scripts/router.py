"""A small two-layer grid maze router (A*) for the density-study board.

Copper and keepouts are rasterised at GRID mm. Each layer keeps an "owner"
raster: 0 = free, net id = inside the clearance halo of that net's copper,
-1 = keepout for everyone (board edge, cutouts, halos of two different nets).
A track centre may enter a cell that is free or owned by its own net. A via
needs the same over a larger halo on both layers, so it has its own rasters.

All halos carry an extra SAFETY margin to absorb rasterisation error; the
real check is kicad-cli DRC on the finished board.
"""
import heapq
import math

import numpy as np
import shapely
from matplotlib.path import Path

GRID = 0.05
SAFETY = 0.06
LAYERS = ('F', 'B')


class Grid:
    def __init__(self, w, h, clearance, track_w, via_d, edge_clr):
        self.nx, self.ny = int(math.ceil(w / GRID)) + 1, int(math.ceil(h / GRID)) + 1
        self.clr, self.tw, self.vd, self.edge = clearance, track_w, via_d, edge_clr
        self.own = {L: np.zeros((self.ny, self.nx), np.int32) for L in LAYERS}
        self.vown = {L: np.zeros((self.ny, self.nx), np.int32) for L in LAYERS}
        xs = np.arange(self.nx) * GRID
        ys = np.arange(self.ny) * GRID
        self.X, self.Y = np.meshgrid(xs, ys)

    # ------------------------------------------------------------ rasterising
    def _mask(self, geom_):
        """Boolean mask of cells whose centre lies inside geom_ (polygon or multipolygon)."""
        m = np.zeros((self.ny, self.nx), bool)
        if geom_.is_empty:
            return m
        polys = getattr(geom_, 'geoms', [geom_])
        for p in polys:
            x0, y0, x1, y1 = p.bounds
            i0, i1 = max(0, int(x0 / GRID)), min(self.nx, int(x1 / GRID) + 2)
            j0, j1 = max(0, int(y0 / GRID)), min(self.ny, int(y1 / GRID) + 2)
            if i0 >= i1 or j0 >= j1:
                continue
            pts = np.column_stack((self.X[j0:j1, i0:i1].ravel(), self.Y[j0:j1, i0:i1].ravel()))
            inside = Path(np.asarray(p.exterior.coords)).contains_points(pts)
            for hole in p.interiors:
                inside &= ~Path(np.asarray(hole.coords)).contains_points(pts)
            m[j0:j1, i0:i1] |= inside.reshape(j1 - j0, i1 - i0)
        return m

    def _claim(self, raster, mask, net):
        cur = raster[mask]
        new = np.where((cur == 0) | (cur == net), net, -1)
        raster[mask] = new

    def add_copper(self, poly, layer, net):
        """Copper of net on layer: tracks of other nets and vias must keep clear."""
        for L in ([layer] if layer in LAYERS else LAYERS):
            self._claim(self.own[L], self._mask(poly.buffer(self.clr + self.tw / 2 + SAFETY)), net)
            self._claim(self.vown[L], self._mask(poly.buffer(self.clr + self.vd / 2 + SAFETY)), net)

    def add_keepout(self, poly, clr_track, clr_via, layers=LAYERS):
        """Edge or hole: nobody may come within the given distances."""
        for L in layers:
            self.own[L][self._mask(poly.buffer(clr_track + self.tw / 2 + SAFETY))] = -1
            self.vown[L][self._mask(poly.buffer(clr_via + self.vd / 2 + SAFETY))] = -1

    def add_outside(self, outline, clr_track, clr_via):
        """Everything outside the board outline (shrunk by the clearances) is a keepout."""
        for L in LAYERS:
            self.own[L][~self._mask(outline.buffer(-(clr_track + self.tw / 2 + SAFETY)))] = -1
            self.vown[L][~self._mask(outline.buffer(-(clr_via + self.vd / 2 + SAFETY)))] = -1

    def cell(self, x, y):
        return int(round(y / GRID)), int(round(x / GRID))

    # ------------------------------------------------------------ routing
    def route(self, net, start, goals, start_layers=('B',), goal_layers=('B',), via_cost=40,
              layer_cost=None, max_expand=2_000_000, allow_via=True, prefer=None):
        """A* from start (x, y) to any of goals [(x, y)] (or a callable goal test).

        Returns a list of (layer, x, y) nodes, or None.
        layer_cost: {'F': k} multiplies the step cost on that layer.
        """
        layer_cost = layer_cost or {}
        own, vown = self.own, self.vown
        ok = {L: (own[L] == 0) | (own[L] == net) for L in LAYERS}
        vok = (((vown['F'] == 0) | (vown['F'] == net)) & ((vown['B'] == 0) | (vown['B'] == net)))
        if callable(goals):
            goal_test = goals
            gcells = []
            h = lambda j, i: 0.0
        else:
            gcells = [self.cell(*g) for g in goals]
            gset = {(L, j, i) for (j, i) in gcells for L in goal_layers}
            goal_test = lambda L, j, i: (L, j, i) in gset

            def h(j, i):
                return min(math.hypot(j - gj, i - gi) for gj, gi in gcells)
        sj, si = self.cell(*start)
        openq = []
        best = {}
        came = {}
        for L in start_layers:
            best[(L, sj, si)] = 0.0
            heapq.heappush(openq, (h(sj, si), 0.0, L, sj, si))
        steps = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                 (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
        n = 0
        while openq:
            f, g, L, j, i = heapq.heappop(openq)
            if g > best.get((L, j, i), 1e18) + 1e-9:
                continue
            if goal_test(L, j, i):
                path = [(L, j, i)]
                while path[-1] in came:
                    path.append(came[path[-1]])
                path.reverse()
                return [(L, i * GRID, j * GRID) for L, j, i in path]
            n += 1
            if n > max_expand:
                return None
            k = layer_cost.get(L, 1.0)
            okL = ok[L]
            for dj, di, c in steps:
                jj, ii = j + dj, i + di
                if not (0 <= jj < self.ny and 0 <= ii < self.nx) or not okL[jj, ii]:
                    continue
                if dj and di and not (okL[j, ii] and okL[jj, i]):
                    continue
                ng = g + c * k
                if ng < best.get((L, jj, ii), 1e18) - 1e-9:
                    best[(L, jj, ii)] = ng
                    came[(L, jj, ii)] = (L, j, i)
                    heapq.heappush(openq, (ng + h(jj, ii), ng, L, jj, ii))
            if allow_via and vok[j, i]:
                L2 = 'F' if L == 'B' else 'B'
                ng = g + via_cost
                if ok[L2][j, i] and ng < best.get((L2, j, i), 1e18) - 1e-9:
                    best[(L2, j, i)] = ng
                    came[(L2, j, i)] = (L, j, i)
                    heapq.heappush(openq, (ng + h(j, i), ng, L2, j, i))
        return None


def path_to_items(path):
    """Collapse a node path into ('track', layer, [(x, y), ...]) runs and ('via', x, y) items."""
    items = []
    run = [path[0]]
    for node in path[1:]:
        if node[0] != run[-1][0]:
            items.append(('track', run[0][0], _simplify([(x, y) for _, x, y in run])))
            items.append(('via', node[1], node[2]))
            run = [node]
        else:
            run.append(node)
    items.append(('track', run[0][0], _simplify([(x, y) for _, x, y in run])))
    return [it for it in items if it[0] == 'via' or len(it[2]) > 1]


def _simplify(pts):
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for a, b in zip(pts[1:], pts[2:]):
        o = out[-1]
        d1 = (round((a[0] - o[0]) / GRID), round((a[1] - o[1]) / GRID))
        d2 = (round((b[0] - a[0]) / GRID), round((b[1] - a[1]) / GRID))
        g1, g2 = math.gcd(*map(abs, d1)) or 1, math.gcd(*map(abs, d2)) or 1
        if (d1[0] // g1, d1[1] // g1) != (d2[0] // g2, d2[1] // g2):
            out.append(a)
    out.append(pts[-1])
    return out


def track_polygon(pts, width):
    if len(pts) == 1:
        return shapely.Point(pts[0]).buffer(width / 2)
    return shapely.LineString(pts).buffer(width / 2, quad_segs=8)
