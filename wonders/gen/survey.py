"""Finds routes a road builder would choose.

The search runs over position, road height and direction of travel at once. Height may change only gently from one cell to the
next, and leaving the natural ground costs more the further the road is cut in, banked up or bridged. Gentle curves, contour roads
and hairpins up a mountainside all follow from that.
"""
import math
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

CELL, RISE = 12, 2                         # blocks per cell, and per step of height: 1 in 6 at the very steepest
DOWN, UP = 6, 12                           # steps a road may lie below or above the ground
K = DOWN + UP + 1
SEA = 62
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
TURN = {0: 0, 1: 2.5, 2: 11}               # cost of swinging 45 or 90 degrees; sharper turns are not allowed


def heading(dx, dz):
    return int(round(math.atan2(dz, dx) / (math.pi / 4))) % 8


class Survey:
    def __init__(self, w, shut):
        n, m = (k // 3 for k in w.h4.shape)
        block = lambda a: a[:n * 3, :m * 3].reshape(n, 3, m, 3)
        self.o = (w.c0[0] * 16, w.c0[1] * 16)
        self.wet = block(w.w4.astype(float)).mean((1, 3)) > .3
        self.h = np.where(self.wet, SEA, block(w.h4.astype(float)).mean((1, 3)))
        self.shut = block(shut.astype(float)).mean((1, 3)) > .3
        self.steep = np.hypot(*np.gradient(self.h)) / CELL

    def cell(self, p): return int(p[0] - self.o[0]) // CELL, int(p[1] - self.o[1]) // CELL
    def at(self, i, j): return self.o[0] + i * CELL + CELL / 2, self.o[1] + j * CELL + CELL / 2
    def inside(self, c): return 0 <= c[0] < self.h.shape[0] and 0 <= c[1] < self.h.shape[1]

    def close(self, path):
        """Keep later roads from running into this one."""
        for x, z in path[::6, :2]:
            i, j = self.cell((x, z))
            if self.inside((i, j)): self.shut[i, j] = True

    def _solve(self, a, ya, way, x0, z0, x1, z1, free):
        """Costs from cell *a* at height *ya*, setting out near heading *way*, inside a window of cells."""
        x0, z0, x1, z1 = max(0, x0), max(0, z0), min(self.h.shape[0], x1), min(self.h.shape[1], z1)
        s = np.s_[x0:x1, z0:z1]
        h, wet, shut = self.h[s], self.wet[s], self.shut[s].copy()
        for f in free: shut[f[0] - x0, f[1] - z0] = False
        n, m = h.shape
        base = np.round(h / RISE).astype(int)
        lev = base[:, :, None] + np.arange(-DOWN, UP + 1)
        d = lev * RISE - h[:, :, None]
        cost = np.where(d > 6, 2.1 + .05 * d, np.where(d > 2, 1 + .13 * d, np.where(d >= -2, 1.0, np.where(d >= -9, 1 - .2 * d, 4.2))))
        cost = np.where(wet[:, :, None], 3.6 + .06 * d, cost) + np.minimum(.8, self.steep[s])[:, :, None]
        ok = ~shut[:, :, None] & (~wet[:, :, None] | ((d > 3.5) & (d < 16)))
        idx = np.arange(n * m * K).reshape(n, m, K)
        R, C, V = [], [], []
        for q, (da, db) in enumerate(DIRS):
            p = np.s_[max(0, -da):n - max(0, da), max(0, -db):m - max(0, db)]
            t = np.s_[max(0, da):n - max(0, -da), max(0, db):m - max(0, -db)]
            length = CELL * math.hypot(da, db)
            for up in (-1, 0, 1):
                k2 = lev[p] + up - base[t][:, :, None] + DOWN
                good = (k2 >= 0) & (k2 < K) & ok[p]
                i, j, k = np.nonzero(good)
                i2, j2, k2 = i + t[0].start, j + t[1].start, k2[good]
                i, j = i + p[0].start, j + p[1].start
                g2 = ok[i2, j2, k2]
                i, j, k, i2, j2, k2 = (v[g2] for v in (i, j, k, i2, j2, k2))
                v = length * (cost[i, j, k] + cost[i2, j2, k2]) / 2 + abs(up) * RISE * .9
                src, dst = idx[i, j, k] * 8, idx[i2, j2, k2] * 8 + q
                for turn in (-2, -1, 0, 1, 2):
                    R.append(src + (q - turn) % 8); C.append(dst); V.append(v + TURN[abs(turn)])
        N = n * m * K * 8
        G = coo_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), shape=(N, N)).tocsr()
        i, j = a[0] - x0, a[1] - z0
        k = int(np.clip(round(ya / RISE) - base[i, j] + DOWN, 0, K - 1))
        start = [int(idx[i, j, k] * 8 + (way + t) % 8) for t in (-1, 0, 1)]
        dist, prev, _ = dijkstra(G, indices=start, min_only=True, return_predecessors=True)
        return dist.reshape(n, m, K, 8), prev, (x0, z0), lev, d

    def _trace(self, prev, end, shape, org, lev):
        out = []
        while end >= 0:
            i, j, k, _ = np.unravel_index(end, shape)
            out.append((*self.at(i + org[0], j + org[1]), lev[i, j, k] * RISE))
            end = prev[end]
        return np.array(out[::-1], float)

    def link(self, a, ya, wa, b, yb, wb, limit=2.6):
        """Route between two gates: outer points *a*, *b*, their levels, and the headings that lead away from each."""
        ca, cb = self.cell(a), self.cell(b)
        if not self.inside(ca) or not self.inside(cb): return None
        pad = 17
        dist, prev, org, lev, _ = self._solve(ca, ya, wa, min(ca[0], cb[0]) - pad, min(ca[1], cb[1]) - pad, max(ca[0], cb[0]) + pad, max(ca[1], cb[1]) + pad, (ca, cb))
        i, j = cb[0] - org[0], cb[1] - org[1]
        k = int(np.clip(round(yb / RISE) - lev[i, j, 0], 0, K - 1))
        way = [(wb + 4 + t) % 8 for t in (-1, 0, 1)]
        q = min(way, key=lambda t: dist[i, j, k, t])
        if not np.isfinite(dist[i, j, k, q]): return None
        P = self._trace(prev, int(np.ravel_multi_index((i, j, k, q), dist.shape)), dist.shape, org, lev)
        return P if CELL * len(P) < limit * math.dist(a, b) + 250 else None

    def descend(self, a, ya, wa, reach=300, least=24):
        """Route from a summit gate down to the low ground around it."""
        ca = self.cell(a)
        if not self.inside(ca): return None
        n = reach // CELL
        dist, prev, org, lev, d = self._solve(ca, ya, wa, ca[0] - n, ca[1] - n, ca[0] + n + 1, ca[1] + n + 1, (ca,))
        s = np.s_[org[0]:org[0] + dist.shape[0], org[1]:org[1] + dist.shape[1]]
        h, dry = self.h[s], ~self.wet[s] & ~self.shut[s]
        if not dry.any(): return None
        drop = .8 * (ya - np.percentile(h[dry], 12))
        if drop < least: return None
        near = np.where((np.abs(d) <= 3)[..., None] & (dry & (h <= ya - drop) & (self.steep[s] < .3))[:, :, None, None], dist, np.inf)
        end = int(np.argmin(near))
        if not np.isfinite(near.flat[end]): return None
        P = self._trace(prev, end, dist.shape, org, lev)
        return P if len(P) > 8 else None


def smooth(cells, head, tail):
    """(x, z, level) for every block along the way. *head* and *tail* are the fixed points before and after the route."""
    P = np.vstack([head, cells[1:-1], tail] if len(tail) else [head, cells[1:]])
    for every, soft in ((1.0, 7.0), (1.0, 0)):
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))])
        keep = np.concatenate([[True], np.diff(s) > 1e-6])
        t = np.arange(0, s[-1], every)
        P = np.stack([np.interp(t, s[keep], P[keep, k]) for k in range(3)], 1)
        if soft:
            n = len(P)
            Q = np.stack([ndi.gaussian_filter1d(P[:, k], soft, mode="nearest") for k in range(3)], 1)
            edge = np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / 16, 0, 1)[:, None]       # leave the gates where they are
            P = P * (1 - edge) + Q * edge
    return P
