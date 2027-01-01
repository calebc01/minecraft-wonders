"""The last stretch of a road: from where it reaches the edge of a place, right up to the way in.

A road is surveyed before anything is built, so it can only aim for the edge of a site. Once both stand, this walks the real ground
between them, finds the easiest way to the entrance, and builds whatever that takes: paving, steps with landings, walled ramps,
arched bridges, and a drawbridge where the gate belongs to somebody with enemies.
"""
import heapq
import math
import numpy as np
from scipy import ndimage as ndi
from .. import nbt
from ..blocks import AIR, STATES, Table, is_air, is_fluid, is_ground, is_leaf, is_log, is_plant
from ..world import YMIN, Canvas, WorldError
from . import stairs
from .parts import full

STEP = 2                                                                       # blocks between the points the search looks at
WAYS = ((1, 0), (0, 1), (-1, 0), (0, -1))
FACE = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
ROUND = ("city", "nether", "ruins")                                          # open on every side: any street will do
STRONG = ("castle", "fortress", "carved")
open_ = Table(lambda i: bool(is_air.fn(i) or is_plant.fn(i) or is_leaf.fn(i)) or STATES[i][0].endswith(("_carpet", "_door", "torch", "_sign", "_banner", "_button", "_pressure_plate", "rail", "ladder", "cobweb")))


class _Before:
    """The land as it was before this run touched it."""
    def __init__(self, w): self.w = w

    def chunk(self, cx, cz):
        r = self.w.regions.get((cx >> 5, cz >> 5))
        raw = r.read((cx & 31) + (cz & 31) * 32) if r else None
        if raw is None: raise WorldError("no such chunk")
        return nbt.loads(raw)


class Ground:
    """What lies between the end of a road and the entrance: the lie of the land, and everything that has been built on it."""
    def __init__(self, world, r, x0, z0, x1, z1):
        self.c = c = Canvas(world, r, x0, z0, x1, z1)
        old = Canvas(_Before(world), r, x0, z0, x1, z1)
        self.g = old.ground()
        a = c.arr
        self.solid = ~open_[a] & ~is_fluid[a]
        self.made = self.solid & (a != old.orig)
        now = c.ground()                                                     # earth moved by a builder counts as the lie of the land
        lo = (now < self.g)
        self.g = np.where(lo, now, self.g)
        fl = is_fluid[a]
        top = a.shape[1] - 1 - np.argmax(fl[:, ::-1], axis=1) + YMIN
        self.wet = fl.any(1) & (top > self.g)
        self.water = np.where(self.wet, top, -999)
        self.tree = (is_log[a] & ~self.made).any(1)
        self.stand = np.zeros(a.shape, bool)
        self.stand[:, 1:-1] = ~self.solid[:, 1:-1] & ~self.solid[:, 2:] & self.solid[:, :-2] & ~fl[:, 1:-1]

    def reach(self, x, y, z, rad):
        """Every spot within *rad* of an entrance from which one can walk in. Keys are (x, z), values the heights of the feet."""
        ox, oz, S = self.c.o[0], self.c.o[2], self.stand
        near = []
        for a in range(-rad, rad + 1):
            for b in range(-rad, rad + 1):
                for h in (0, 1, -1):
                    i, j, k = x + a - ox, y + h - YMIN, z + b - oz
                    if 0 < i < S.shape[0] - 1 and 0 < k < S.shape[2] - 1 and S[i, j, k]: near.append((a * a + b * b + 3 * abs(h), (i, j, k)))
        if not near: return {}
        st = [min(near)[1]]
        seen = set(st)
        while st:
            i, j, k = st.pop()
            for dx, dz in WAYS:
                p, q = i + dx, k + dz
                if (p + ox - x) ** 2 + (q + oz - z) ** 2 > (rad + 5) ** 2 or not (0 < p < S.shape[0] - 1 and 0 < q < S.shape[2] - 1): continue
                for h in (j, j + 1, j - 1):
                    if abs(h + YMIN - y) < 9 and S[p, h, q] and (p, h, q) not in seen: seen.add((p, h, q)); st.append((p, h, q))
        out = {}
        for i, j, k in seen:
            if (i + ox - x) ** 2 + (k + oz - z) ** 2 <= rad * rad and abs(j + YMIN - y) < 4: out.setdefault((i + ox, k + oz), set()).add(j + YMIN)
        return out


def target(s, x, z):
    """(x, height of the feet or None, z, how near counts) for a road that ends at x, z."""
    if s.kind in ROUND:
        dx, dz = x - s.x, z - s.z
        f = (int(np.sign(dx)), 0) if abs(dx) > abs(dz) else (0, int(np.sign(dz)))
        return s.x + f[0] * (s.R - 5), None, s.z + f[1] * (s.R - 5), 4
    ex, ey, ez = map(int, s.entrance)
    if s.kind in ("pit", "hold"): return ex, ey, ez, stairs.REACH[s.plan["kinds"][0]][0] + 8
    return ex, ey, ez, 4 if s.kind in ("fortress", "carved", "strip", "pyramid", "tree", "castle") else 9


def route(G, a, La, goal, aim, room=3):
    """The cheapest way from a at road level La to any goal. Returns [(x, z, level)] every STEP blocks, or None."""
    ox, oz = G.c.o[0], G.c.o[2]
    n, m = G.g.shape
    si, sj = (a[0] - ox) % STEP, (a[1] - oz) % STEP
    si, sj = si + STEP, sj + STEP                                            # keep clear of the rim, where neighbours are missing
    gx, gz = np.arange(si, n - STEP, STEP), np.arange(sj, m - STEP, STEP)
    ys = [y for v in goal.values() for y in v]
    lo, hi = max(YMIN + 6, min(La, min(ys)) - 12), min(300, max(La, max(ys)) + 14)
    K = hi - lo + 1
    made = G.made[:, lo - YMIN:hi - YMIN + 5]
    wide = ndi.maximum_filter(made.astype(np.uint8), (room, 1, room))
    head = (wide[:, 1:K + 1] | wide[:, 2:K + 2] | wide[:, 3:K + 3]).astype(bool)[gx][:, :, gz]
    here = made[:, :K][gx][:, :, gz]
    b = G.made[:, lo - YMIN - 3:hi - YMIN + 1]
    under = (b[:, 2:K + 2] | b[:, 1:K + 1] | b[:, 0:K])[gx][:, :, gz]
    g, water = G.g[np.ix_(gx, gz)], G.water[np.ix_(gx, gz)]
    d = (np.arange(lo, hi + 1)[None, :, None] - g[:, None, :]).astype(float)
    cost = np.where(d < 0, -.3 * d, np.where(d <= 4, .12 * d, .5 + .05 * d)) + 1
    cost += .6 * (water > 0)[:, None, :] + .3 * ndi.maximum_filter(G.tree, 5)[np.ix_(gx, gz)][:, None, :]
    cost = np.where(here, .55, np.where(under, cost + 5, cost))
    shut = head | (~here & ((d < -12) | (d > 40))) | (np.arange(lo, hi + 1)[None, :, None] <= water[:, None, :]) & ~here
    N, M = len(gx), len(gz)
    cost, shut = cost.tolist(), shut.tolist()
    ends = {}
    for (x, z), v in goal.items():
        i, j = x - ox - si, z - oz - sj
        if i % STEP == 0 and j % STEP == 0 and 0 <= i // STEP < N and 0 <= j // STEP < M:
            for y in v:
                if lo <= y - 1 <= hi: ends[i // STEP, j // STEP, y - 1 - lo] = True
    if not ends: return None
    s = (a[0] - ox - si) // STEP, (a[1] - oz - sj) // STEP, La - lo, -1, 1       # where, how high, which way, and whether the last step was flat
    ai, aj = (aim[0] - ox - si) / STEP, (aim[1] - oz - sj) / STEP
    near = max(abs(e[0] - ai) + abs(e[1] - aj) for e in ends)
    guess = lambda i, j: 1.05 * max(0, abs(i - ai) + abs(j - aj) - near)
    best, came, heap = {s: 0}, {}, [(guess(*s[:2]), 0, s)]
    while heap:
        _, c, p = heapq.heappop(heap)
        if c > best[p]: continue
        i, j, k, w, flat = p
        if (i, j, k) in ends and flat:
            out = [p]
            while p in came: p = came[p]; out.append(p)
            return [(int(ox + si + STEP * q[0]), int(oz + sj + STEP * q[1]), q[2] + lo) for q in reversed(out)]
        if len(best) > 900000: return None
        for q, (dx, dz) in enumerate(WAYS):
            u, v = i + dx, j + dz
            if not (0 <= u < N and 0 <= v < M) or w >= 0 and (q - w) % 4 == 2: continue
            turn = w >= 0 and q != w
            if turn and not flat: continue
            for dl in ((0,) if turn else (0, 1, -1, 2, -2)):
                t = k + dl
                if not 0 <= t < K or shut[u][t][v]: continue
                e = c + cost[u][t][v] + (2.2 if turn else 0) + (0, .35, .9)[abs(dl)]
                y = (u, v, t, q, int(dl == 0))
                if e < best.get(y, 1e9): best[y] = e; came[y] = p; heapq.heappush(heap, (e + guess(u, v), e, y))
    return None


def spell(way):
    """One entry for every block of the way: [x, z, level, heading]."""
    out = []
    for (x, z, a), (u, v, b) in zip(way, way[1:]):
        f = (int(np.sign(u - x)), int(np.sign(v - z)))
        if not out: out.append([x, z, a, f])
        mid = a + int(np.sign(b - a))
        out += [[x + f[0], z + f[1], mid, f], [u, v, b, f]]
    return out


def soft(c, x, y, z):
    i = c.get(x, y, z)
    return bool(is_ground[i] or is_air[i] or is_fluid[i] or is_plant[i] or is_leaf[i])


def lay(G, ctx, st, line, care):
    """Build the way, without disturbing anything that is there already."""
    c, r, g = G.c, ctx.rng, G.g
    ox, oz = c.o[0], c.o[2]
    r.wear = .1 if care > .6 else 1.0
    n, cols, rims = len(line), {}, {}
    for i, (x, z, L, f) in enumerate(line):
        up = i and line[i - 1][2] < L
        down = i + 1 < n and line[i + 1][2] < L
        face = None if up and down else FACE[f] if up else FACE[-f[0], -f[1]] if down else None
        side = (-f[1], f[0])
        bend = i + 1 < n and line[i + 1][3] != f or i == 0
        for w in range(-2, 3):
            for v in range(-2, 3) if bend else (0,):
                q = x + side[0] * w + f[0] * v, z + side[1] * w + f[1] * v
                if q not in cols or abs(cols[q][3]) > abs(w) or bend: cols[q] = (L, None if bend else face, i, w)
        for w in range(-3, 4):
            for v in range(-3, 4) if bend else (0,):
                q = x + side[0] * w + f[0] * v, z + side[1] * w + f[1] * v
                if i > 2 and i < n - 2: rims.setdefault(q, (L, i))
    at = lambda q: (q[0] - ox, q[1] - oz)
    ok = lambda q: 2 < at(q)[0] < g.shape[0] - 3 and 2 < at(q)[1] < g.shape[1] - 3
    cols = {q: v for q, v in cols.items() if ok(q)}
    rims = {q: v for q, v in rims.items() if q not in cols and ok(q)}
    mask = np.zeros(g.shape, bool)
    for q in (*cols, *rims): mask[at(q)] = True
    mask &= ~(G.made & is_log[c.arr]).any(1)
    keep = c.arr.copy()
    c.clear_plants(mask, g)
    c.arr[G.made] = keep[G.made]
    tall = {i: L - int(g[at((x, z))]) for i, (x, z, L, f) in enumerate(line)}
    wet = {i: bool(G.wet[at((x, z))]) for i, (x, z, L, f) in enumerate(line)}
    span = np.array([tall[i] > 6 or wet[i] and tall[i] > 1 for i in range(n)])
    span = ndi.binary_closing(np.pad(span, 6), iterations=3)[6:-6]
    lab, k = ndi.label(span)
    size = np.bincount(lab)
    first = {j: int(np.argmax(lab == j)) for j in range(1, k + 1)}
    gap = {j: {b: r.pick([-1, 1]) for b in range(size[j] // 9 + 1) if not r.ch(.55 + 1.5 * care)} for j in first}
    made = lambda x, y, z: bool(G.made[x - ox, y - YMIN, z - oz])
    for (x, z), (L, face, i, w) in cols.items():
        e = int(g[at((x, z))])
        if made(x, L, z): continue                                           # a floor is here already
        if lab[i]:
            u = i - first[lab[i]]
            pier = u % 9 in (0, 1) or u >= size[lab[i]] - 1
            gone = gap[lab[i]].get(u // 9)
            if gone and not pier and w * gone > 0 and 2 <= u % 9 <= 8 and r.ch(.9): continue
            t = (u % 9 - 4.5) / 4.5
            low = e - 1 if pier else max(e + 1, L - 1 - int(min(5, max(2.2, (L - e) * .4)) * t * t))
            for y in range(low, L):
                if soft(c, x, y, z): c.set(x, y, z, st.wall)
        else:
            for y in range(min(e, L - 1) - 1, L):
                if (y > e or c.air(x, y, z) or is_fluid[c.get(x, y, z)]) and soft(c, x, y, z): c.set(x, y, z, st.wall)
        for y in range(L + 1, max(e, L + 4) + 1):
            if soft(c, x, y, z) and not made(x, y, z): c.set(x, y, z, AIR)
        if not soft(c, x, L, z): continue
        lost = abs(w) == 2 and not r.ch(.72 + .3 * care)
        if face: c.set(x, L, z, f"{st.stair}_stairs[facing={face}]" if not lost else st.rubble)
        else:
            c.set(x, L, z, st.rubble if lost else st.trim if abs(w) == 2 and i % 8 == 0 else st.road)
            if st.moss and r.ch(.07 * (1 - care)): c.set(x, L + 1, z, "moss_carpet")
    for (x, z), (L, i) in rims.items():
        e = int(g[at((x, z))])
        if made(x, L, z) or any(made(x, y, z) for y in range(L - 2, L + 4)): continue
        if any((x + a, z + b) in cols and cols[x + a, z + b][0] > L + 1 for a, b in WAYS): L = max(cols[x + a, z + b][0] for a, b in WAYS if (x + a, z + b) in cols)
        post = i % 8 == 0
        if e >= L + 2:                                                       # cut into the ground, and held back
            top = min(e, L + 12)
            for y in range(L, top + 1):
                if soft(c, x, y, z) and r.ch(.8 + .25 * care): c.set(x, y, z, st.trim if post and y == top else st.wall)
        elif L - e >= 3 or lab[i]:
            if lab[i] and gap[lab[i]].get((i - first[lab[i]]) // 9) and not post: continue
            for y in range(L - 1 if lab[i] and not post else e - 1, L + 1):
                if soft(c, x, y, z): c.set(x, y, z, full(st.stair) if y == L else st.wall)
            if r.ch(.55 + .5 * care): c.set(x, L + 1, z, st.trim if post else st.fence)
            if post and i % 16 == 0 and r.ch(.4 + .6 * care): c.set(x, L + 1, z, st.trim); c.set(x, L + 2, z, "lantern")
        elif L - e > 0:
            for y in range(e, L):
                if soft(c, x, y, z): c.set(x, y, z, "dirt")
            if soft(c, x, L, z): c.set(x, L, z, full(st.stair) if L - e > 1 else "coarse_dirt")
    return dict(steps=sum(1 for p, q in zip(line, line[1:]) if p[2] != q[2]), bridge=int(span.sum()))


def own(G, line, high=2):
    """Forget that the road itself was built, so that it can be built over. What stands beside or above it still counts."""
    ox, oz = G.c.o[0], G.c.o[2]
    for x, z, L, _ in line: G.made[max(0, x - 4 - ox):x + 5 - ox, :L + high - YMIN, max(0, z - 4 - oz):z + 5 - oz] = False


def drawbridge(G, ctx, st, line, care):
    """A timber span on chains over a ditch, in the last level stretch before a gate. *line* runs towards the gate."""
    c, r, g = G.c, ctx.rng, G.g
    ox, oz = c.o[0], c.o[2]
    n = len(line)
    def fits(k):
        q = line[k:k + 11]
        if len(q) < 11 or any(p[2] != q[0][2] or p[3] != q[0][3] for p in q): return False
        L, f = q[0][2], q[0][3]
        for x, z, _, _ in q[1:10]:
            for w in range(-3, 4):
                i, j = x - f[1] * w - ox, z + f[0] * w - oz
                if not (2 < i < g.shape[0] - 3 and 2 < j < g.shape[1] - 3) or G.made[i, L - 4 - YMIN:L + 7 - YMIN, j].any() or g[i, j] > L + 4: return False
        return True
    k = next((k for k in range(n - 12, max(-1, n - 46), -1) if fits(k)), None)
    if k is None: return False
    x0, z0, L, f = line[k]
    side = (-f[1], f[0])
    at = lambda v, w: (x0 + f[0] * v + side[0] * w, z0 + f[1] * v + side[1] * w)
    for v in range(2, 9):                                                    # the ditch runs out at both ends, so whoever falls in can walk out
        for w in range(-9, 10):
            x, z = at(v, w)
            i, j = x - ox, z - oz
            if not (2 < i < g.shape[0] - 3 and 2 < j < g.shape[1] - 3): continue
            e = int(g[i, j])
            deep = min(5, 10 - abs(w), 2 + 2 * min(v - 1, 9 - v))
            if G.made[i, e - deep - 1 - YMIN:e + 4 - YMIN, j].any(): continue
            floor = min(e, L) - deep
            for y in range(floor + 1, max(e, L + 4) + 1 if abs(w) < 4 else e + 1):
                if soft(c, x, y, z) or abs(w) < 4: c.set(x, y, z, AIR)
            c.set(x, floor, z, r.pick(["mud", "coarse_dirt", "gravel"]))
    wood = "dark_oak"
    for v in range(2, 9):
        for w in range(-2, 3):
            x, z = at(v, w)
            if care < .3 and w in (1, 2) and r.ch(.55) and v not in (2, 8): continue           # the near side always holds
            c.set(x, L, z, f"stripped_{wood}_log[axis={'x' if f[0] else 'z'}]" if abs(w) == 2 else f"{wood}_planks")
    for w in (-3, 3):                                                        # gateposts, and the chains that would have raised it
        for v, h in ((1, 1), (9, 5)):
            x, z = at(v, w)
            c.box(x, min(L, int(g[x - ox, z - oz])) - 1, z, x, L + h, z, st.wall); c.set(x, L + h, z, st.trim)
        x, z = at(9, w); c.set(x, L + 6, z, "lantern")
        for q in range(4):
            if care < .3 and q > 1 and w > 0: break
            x, z = at(8 - q, w); c.set(x, L + 4 - q, z, f"iron_chain[axis={'x' if f[0] else 'z'}]")
            if q < 3: c.set(x, L + 3 - q, z, "iron_chain[axis=y]")
    return [int(x0 + f[0] * 5), int(L), int(z0 + f[1] * 5)]


def finish(world, ctx, st, road, P, L, gates, care, leave=(0, 0)):
    """Carry both ends of a road in to the places they belong to, from the last steps that were really built. Returns (blocks changed, what was built)."""
    changed, got = 0, []
    for end, s in enumerate((road["a"], road["b"])):
        if s is None or s.kind in ("fork", "foot", "sky"): continue
        k = len(P) - 1 - leave[1] if end else leave[0]
        x, z, lv = int(round(P[k][0])), int(round(P[k][1])), math.floor(L[k] + .02)
        cr = float(care[k])                                                  # all 1 when the roads are laid unworn for a test
        try:
            if gates[end]:
                if s.kind not in STRONG: continue
                # The road already runs up to this gate. All it can want is something to keep people out.
                q = P[k - 14 if end else 14]
                d = (x - q[0], z - q[1])
                f = (int(np.sign(d[0])), 0) if abs(d[0]) > abs(d[1]) else (0, int(np.sign(d[1])))
                if abs(d[0] if f[1] else d[1]) > 1.5: continue
                G = Ground(world, ctx.rng, x - 24, z - 24, x + 24, z + 24)
                lvl = [math.floor(L[k - v if end else v] + .02) for v in range(15)]
                line = [[x - f[0] * v, z - f[1] * v, lvl[v], f] for v in range(14, -1, -1)]
                if abs(lvl[14] - lvl[0]) > 3: continue
                for v in range(1, 15): line[14 - v][2] = lvl[0] if v < 12 else line[15 - v][2] + int(np.sign(lvl[v] - line[15 - v][2]))      # level up to the bridge, then steps
                own(G, line, 4)
                lay(G, ctx, st, line, cr)
                if at := drawbridge(G, ctx, st, line, cr): changed += G.c.commit(); got.append(dict(to=s.name, drawbridge=at))
                continue
            tx, ty, tz, rad = target(s, x, z)
            G = None
            for m in (26, 14, 8):
                try: G = Ground(world, ctx.rng, min(x, tx) - m, min(z, tz) - m, max(x, tx) + m, max(z, tz) + m); break
                except WorldError: pass
            if G is None: continue
            if ty is None:
                col = np.nonzero(G.stand[tx - G.c.o[0], :, tz - G.c.o[2]])[0] + YMIN
                if not len(col): continue
                ty = int(col[np.argmin(np.abs(col - getattr(s, "ground", lv)))])
            way = None
            for back, more, room in ((0, 0, 3), (7, 0, 3), (7, 5, 1), (16, 5, 3), (16, 9, 1)):      # start further back if the end of the road is hemmed in
                j = max(0, k - back) if end else min(len(P) - 1, k + back)
                goal = G.reach(tx, ty, tz, rad + more)
                x, z, lv = int(round(P[j][0])), int(round(P[j][1])), math.floor(L[j] + .02)
                if not G.c.inside(x - 6, 0, z - 6) or not G.c.inside(x + 6, 0, z + 6): break
                way = route(G, (x, z), lv, goal, (tx, tz), room) if goal else None
                if way: break
            if not way: got.append(dict(to=s.name, failed=True)); continue
            if len(way) < 2: got.append(dict(to=s.name, length=0)); continue                                       # it is there already
            line = spell(way)
            did = lay(G, ctx, st, line, cr)
            n = G.c.commit()
            if s.kind in STRONG:
                G = Ground(world, ctx.rng, *(f(q[i] for q in line) + o for f, o, i in ((min, -20, 0), (min, -20, 1), (max, 20, 0), (max, 20, 1))))
                own(G, line)
                if at := drawbridge(G, ctx, st, line, cr): n += G.c.commit(); did["drawbridge"] = at
            changed += n
            got.append(dict(to=s.name, length=len(line), climb=line[-1][2] - line[0][2], **did))
        except WorldError: continue
    return changed, got
