"""Chooses where everything goes, from the surveyed height map."""
import math
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from . import lore, marvels
from .world import YMIN, WorldError
from .gen import aqueduct as aq_gen, carved, castle, cave, city, eyrie, fortress, foundations, giants, hermit, hold, nether, pieces, pit, pyramid, roads, sky, small, stairs, strip, survey

# End cities use a 20 chunk grid with an 11 chunk minimum, but much of the End cannot hold one, so the cities you
# actually find are about twice as far apart. Nearly every square fits something here, so the grid itself is doubled.
SPACING = 640
SEPARATION = 11 / 20
# Lesser finds per 1000 x 1000 blocks. Lighthouses need a coast, so most tries at one come to nothing.
LESSER = {"small": 3, "hut": 5, "cave": 1.6, "bones": .5, "lighthouse": .25, "monument": 2}
AROUND = {"city": (4, 7), "carved": (2, 4), "ruins": (2, 4), "castle": (1, 3), "fortress": (0, 1), "hold": (0, 2), "pyramid": (0, 2), "tree": (0, 1)}      # monuments near each
MARVELS = .95                                 # one-of-a-kind sights per 1000 x 1000 blocks; at least three, and never the same one twice in a world
LOST = {"castle": .42, "fortress": .4, "carved": .5}      # chance that one no star has hit stands in ruins all the same
AGED = .55                                    # chance that a city no star has hit has simply crumbled with age, and is all but gone
WATERED = .2                                  # chance that a city has an aqueduct; no world has more than one
EYRIES = .2                                   # mountain towers per 1000 x 1000 blocks, where there are mountains
# How often each great kind should turn up relative to the others.
GREAT = {"city": 1.1, "hold": 1, "pit": 1, "castle": 1, "ruins": 1, "fortress": 1, "strip": .8, "carved": 1.2, "pyramid": 1.2, "sky": .55, "tree": .6, "nether": .6}
INCURSION = .4                                  # chance that a world has a city from the Nether at all; never more than one
SPURS = {"small": .7, "hut": .55, "lighthouse": .8, "marvel": .65, "monument": .45, "bones": .4}      # chance that a side road leads to one within reach of a road
REACH = 420                                   # how far a side road will go
WILD = .08                                    # squares left empty on purpose
STRUCK = {"city": .07, "castle": .08}         # chance that a star has fallen on one: seldom, so that a crater is a surprise


class Site:
    major, lane = True, False                 # lane: a road runs right up to its gate

    def __init__(self, kind, x, z, box, y=0, **kw):
        self.kind, self.x, self.z, self.y, self.box = kind, int(x), int(z), y, box
        self.__dict__.update(kw)


class Planner:
    def __init__(self, world, rng, near=None, radius=None):
        self.w, self.rng = world, rng
        self.sites, self.boxes, self.used, self.shown = [], [], set(), set()      # shown: marvels an earlier run put here
        # Centres of great sites, earlier runs included. Spawn counts as one: the first great thing should take a walk to find.
        self.great, self.apart, self.window = [tuple(near)] if near else [], 0, None
        self._cand, self.hm, self.lanes, self._tops = (0, None), None, [], None
        w = world
        self.ok = w.full.copy()
        if radius:
            X, Z = np.ogrid[0:self.ok.shape[0], 0:self.ok.shape[1]]
            cx, cz = near[0] / 16 - w.c0[0], near[1] / 16 - w.c0[1]
            self.ok &= np.hypot(X - cx, Z - cz) * 16 <= radius
        self.surf = np.clip((w.h4.reshape(w.full.shape[0], 4, w.full.shape[1], 4).mean(axis=(1, 3)) - YMIN) // 16, 0, 23).astype(int)

    def fits(self, x0, z0, x1, z1, ylo, yhi, gap=1):
        """Every chunk generated, unprotected through the needed heights, and clear of other sites."""
        w = self.w
        a0, b0, a1, b1 = (x0 >> 4) - w.c0[0], (z0 >> 4) - w.c0[1], (x1 >> 4) - w.c0[0], (z1 >> 4) - w.c0[1]
        if a0 < 0 or b0 < 0 or a1 >= self.ok.shape[0] or b1 >= self.ok.shape[1]:
            return False
        if not self.ok[a0:a1 + 1, b0:b1 + 1].all():
            return False
        k0, k1 = max(0, (ylo - YMIN) >> 4), min(23, (yhi - YMIN) >> 4)
        if w.prot[a0:a1 + 1, b0:b1 + 1, k0:k1 + 1].any():
            return False
        m = gap * 16
        return all(x1 + m < q[0] or x0 - m > q[2] or z1 + m < q[1] or z0 - m > q[3] for q in self.boxes if q not in self.lanes) \
            and all(x1 < q[0] or x0 > q[2] or z1 < q[1] or z0 > q[3] for q in self.lanes)

    def h(self, x0, z0, x1, z1):
        w = self.w
        s = np.s_[(x0 >> 2) - w.c0[0] * 4:(x1 >> 2) - w.c0[0] * 4 + 1, (z0 >> 2) - w.c0[1] * 4:(z1 >> 2) - w.c0[1] * 4 + 1]
        return w.h4[s], w.w4[s]

    def spots(self, n):
        w = self.w
        c = self._candidates()
        if not len(c): return
        for k in self.rng.g.integers(0, len(c), n):
            a, b = c[k]
            x, z = (int(a) + w.c0[0]) * 16 + self.rng.i(0, 15), (int(b) + w.c0[1]) * 16 + self.rng.i(0, 15)
            if self.window and any(math.hypot(x - q[0], z - q[1]) < self.apart for q in self.great): continue
            yield x, z

    def _candidates(self):
        """Usable chunks inside the current window, as array indices."""
        if self._cand[0] != self.window:
            i = j = 0
            ok = self.ok
            if self.window:
                x0, z0, x1, z1 = self.window
                i, j = max(0, (x0 >> 4) - self.w.c0[0]), max(0, (z0 >> 4) - self.w.c0[1])
                ok = ok[i:max(0, (x1 >> 4) - self.w.c0[0] + 1), j:max(0, (z1 >> 4) - self.w.c0[1] + 1)]
            self._cand = (self.window, np.argwhere(ok) + (i, j))
        return self._cand[1]

    def biome(self, x, z):
        return self.w.biome.get(((x >> 4) - self.w.c0[0], (z >> 4) - self.w.c0[1]), "plains")

    def add(self, kind, x, z, box, **kw):
        s = Site(kind, x, z, box, biome=self.biome(x, z), name=kw.pop("name", None) or lore.site_name(self.rng, kind, self.used), **kw)
        self.sites.append(s)
        self.boxes.append(box)
        return s

    def best(self, tries, score):
        top = None
        for x, z in self.spots(tries):
            s = score(x, z)
            if s is not None and (top is None or s[0] > top[0]):
                top = (*s, x, z)
        return top

    # -- one placer per kind ------------------------------------------------
    def city(self, kind="city"):
        for lo, hi in ((78, 92), (62, 76), (52, 60)) if kind == "city" else ((62, 72), (54, 60)):
            R = self.rng.i(lo, hi)
            m = R + (17 if kind == "city" else nether.EDGE + 1)

            def score(x, z):
                bx = (x - m, z - m, x + m, z + m)
                if not self.fits(*bx, -20 if kind == "city" else -64, 200): return None
                h, wet = self.h(*bx)
                if wet.mean() > .12 or np.median(h) < 60: return None
                rough = np.percentile(h, 92) - np.percentile(h, 8)
                if rough > 34: return None
                return (-rough - wet.mean() * 80 + self.rng.f(0, 6), bx)
            t = self.best(700, score)
            if t:
                _, bx, x, z = t
                if kind == "nether":
                    self.powers = getattr(self, "powers", None) or self.rng.shuffled(["piglin", "wither"])
                    return self.add("nether", x, z, bx, R=R, power=self.powers.pop())
                s = self.add("city", x, z, bx, R=R, aqueduct=None, crater=self.rng.ch(STRUCK["city"]))
                s.aged = not s.crater and self.rng.ch(AGED)
                if not s.aged and self.rng.ch(WATERED) and not any(getattr(q, "aqueduct", None) for q in self.sites): self.aqueduct(s)
                return s

    def nether(self): return self.city("nether")

    def aqueduct(self, s):
        """Find a hilltop spring with a clear L-shaped run to the plaza."""
        w = self.w
        ground = int(np.median(self.h(s.x - 12, s.z - 12, s.x + 12, s.z + 12)[0]))
        best = None
        for _ in range(900):
            a, q = self.rng.f(0, 6.283), self.rng.f(s.R + 45, s.R + 330)
            x, z = s.x + int(math.cos(a) * q), s.z + int(math.sin(a) * q)
            if abs(x - s.x) < 14: x = s.x
            if abs(z - s.z) < 14: z = s.z
            i, j = (x >> 2) - w.c0[0] * 4, (z >> 2) - w.c0[1] * 4
            if not (4 <= i < w.h4.shape[0] - 4 and 4 <= j < w.h4.shape[1] - 4) or not w.full[i // 4, j // 4]: continue
            top = int(w.h4[i, j]) + 1
            if top < ground + 22 or top > 230 or w.w4[i, j]: continue
            sc = min(top - ground, 90) - abs(q - 200) * .12 + self.rng.f(0, 8)
            if best and sc <= best[0]: continue
            for first in self.rng.shuffled("xz"):
                # The last leg runs down an avenue: never the northern one (the cathedral stands there),
                # and the first leg must pass wide of the city.
                dx, dz = x - s.x, z - s.z
                side = dx if first == "z" else dz
                if (first == "x" or dx == 0) and dz < 0: continue
                if dx and dz and abs(side) < s.R + 26: continue
                aq = dict(src=(x, z), dst=(s.x, s.z), first=first, top=top, end=min(ground + 24, top - 4))
                if self._clear(aq, s): best = (sc, aq); break
        if best:
            s.aqueduct = best[1]
            P = aq_gen.path(best[1])
            for k in range(0, len(P), 48):
                q = P[k:k + 48]
                self.boxes.append((min(p[0] for p in q) - 8, min(p[1] for p in q) - 8, max(p[0] for p in q) + 8, max(p[1] for p in q) + 8))

    def _clear(self, aq, s):
        P = aq_gen.path(aq)
        for k in range(0, len(P), 66):
            q = P[k:k + 66]
            pad = 22 if k == 0 else 7
            b = (min(p[0] for p in q) - pad, min(p[1] for p in q) - pad, max(p[0] for p in q) + pad, max(p[1] for p in q) + pad)
            others, self.boxes = self.boxes, [o for o in self.boxes if o is not s.box]
            ok = self.fits(*b, 48, 240, 0)
            self.boxes = others
            if not ok: return False
        # Do not tunnel through a mountain for most of the way, nor stride across an abyss.
        n = len(P)
        lv = np.linspace(aq["top"], aq["end"], n)
        w = self.w
        g = np.array([w.h4[(x >> 2) - w.c0[0] * 4, (z >> 2) - w.c0[1] * 4] for x, z in P])
        return (g > lv + 3).mean() < .3 and (lv - g).max() < 95

    def castle(self):
        R = self.rng.i(34, 50)
        m = R + 19
        if self.hm is None: self.hm = ndi.uniform_filter(self.w.h4.astype(np.float32), 90)
        hm = self.hm

        def score(x, z):
            bx = (x - m, z - m, x + m, z + m)
            if not self.fits(*bx, 40, 220): return None
            h, wet = self.h(x - R, z - R, x + R, z + R)
            if wet.mean() > .1 or np.median(h) < 62: return None
            rough = np.percentile(h, 90) - np.percentile(h, 10)
            lift = np.median(h) - hm[(x >> 2) - self.w.c0[0] * 4, (z >> 2) - self.w.c0[1] * 4]
            if rough > (58 if lift > 24 else 38): return None      # a mountaintop is worth some building up
            return (lift * 1.2 - rough * .4 + self.rng.f(0, 5), bx)
        t = self.best(700, score)
        if t:
            _, bx, x, z = t
            h, wt = self.h(x - R - 16, z - R - 16, x + R + 16, z + R + 16)
            k = R // 4
            sides = [h[k:-k, -4:].mean(), h[:4, k:-k].mean(), h[k:-k, :4].mean(), h[-4:, k:-k].mean()]
            mid = np.median(h)
            return self.add("castle", x, z, bx, R=R, rot=int(np.argmin([abs(q - mid) for q in sides])), crater=self.rng.ch(STRUCK["castle"]), lost=self.rng.ch(LOST["castle"]))

    def hold(self):
        W, L = hold.WIDE, hold.LONG
        for need in (30, 26):
            plan = hold.layout(self.rng)
            q = stairs.REACH[plan["kinds"][0]][0] + 7

            def score(x, z):
                rot = self.rng.i(0, 3)
                a, b = (W // 2, L // 2) if rot % 2 == 0 else (L // 2, W // 2)
                bx = (x - a, z - b, x + a, z + b)
                if not self.fits(*bx, -64, 40): return None
                dx, dz = pit.turn((0, -1), rot)
                hx, hz = x + dx * (L // 2 - 22), z + dz * (L // 2 - 22)          # the stair into the hall, and the one from the surface
                ex, ez = pit.turn(plan["at"][0], rot)
                ex, ez = hx + ex, hz + ez
                hs, ws = self.h(ex - q, ez - q, ex + q, ez + q)
                if ws.any() or hs.max() - hs.min() > 14 or hs.min() < 58: return None
                G = int(np.median(hs)) + 1
                F, up = hold.levels(G, int(self.h(*bx)[0].min()) - need - 14)
                if F < -26 or G - up < 20 or G > 120: return None
                ends = [pit.turn((i, j), rot) for i in (-pit.HALF - 4, pit.HALF + 4) for j in (plan["z"][0] - 4, plan["z"][1] + 4)]
                lv = (hx + min(p[0] for p in ends), hz + min(p[1] for p in ends), hx + max(p[0] for p in ends), hz + max(p[1] for p in ends))
                if up + 13 > self.h(*lv)[0].min() or not self.fits(*lv, 40, up + 13) or not self.fits(ex - q, ez - q, ex + q, ez + q, -64, 200): return None
                return (self.rng.f(0, 25) - max(G - up, up - F, F - hold.DIAMONDS), bx, rot, F, up, G)
            t = self.best(900, score)
            if t:
                _, bx, rot, F, up, G, x, z = t
                return self.add("hold", x, z, bx, y=F, rot=rot, plan=plan, upper=up, top=G)

    def pit(self, variant=None):
        variant = variant or self.rng.pick(["lava", "city"])
        for lo, hi in ((50, 58), (42, 49)) if variant == "city" else ((40, 50), (34, 39)):
            rad, plan = self.rng.i(lo, hi), pit.layout(self.rng)
            q = stairs.REACH[plan["kinds"][0]][0] + 7
            under, over = pit.CAVERN[variant]

            def score(x, z):
                rot = self.rng.i(0, 3)
                dx, dz = pit.turn((0, 1), rot)
                px, pz = x - dx * int(rad * .95), z - dz * int(rad * .95)
                ends = [pit.turn((i, j), rot) for i in (-pit.HALF - 4, pit.HALF + 4) for j in (plan["z"][0] - 4, plan["z"][1] + 10)]
                m = rad + 13
                bx = (min(x - m, *(px + p[0] for p in ends)), min(z - m, *(pz + p[1] for p in ends)), max(x + m, *(px + p[0] for p in ends)), max(z + m, *(pz + p[1] for p in ends)))
                if not self.fits(*bx, -64, 26): return None
                if not self.fits(min(px + p[0] for p in ends), min(pz + p[1] for p in ends), max(px + p[0] for p in ends), max(pz + p[1] for p in ends), 26, 70): return None
                ex, ez = pit.turn(plan["at"][0], rot)
                ex, ez = px + ex, pz + ez
                hs, ws = self.h(ex - q, ez - q, ex + q, ez + q)
                if ws.any() or hs.max() - hs.min() > 14 or hs.min() < 58: return None
                if not self.fits(ex - q, ez - q, ex + q, ez + q, -64, 200): return None
                G, low = int(np.median(hs)) + 1, int(self.h(*bx)[0].min())
                # As shallow as the land above the cavern and the levels allows.
                leg = next((k for k in range(15, 20) if G - 3 * k + over + 6 <= low and G - k + 13 <= low + 4), None)
                if leg is None or G - 3 * leg - under < -58: return None
                return (-(hs.max() - hs.min()) - leg + self.rng.f(0, 10), bx, rot, leg)
            t = self.best(900, score)
            if t:
                _, bx, rot, leg, x, z = t
                return self.add("pit", x, z, bx, rad=rad, rot=rot, variant=variant, plan=plan, leg=leg)

    def small(self):
        def score(x, z):
            bx = (x - 15, z - 15, x + 15, z + 15)
            if not self.fits(*bx, 40, 200, 6): return None
            h, wet = self.h(x - 9, z - 9, x + 9, z + 9)
            if wet.any() or h.max() - h.min() > 7: return None
            return (self.rng.f(), bx)
        t = self.best(25, score)
        if t:
            s = self.add("small", t[2], t[3], t[1], variant=self.rng.pick(list(small.KINDS)))
            s.major = False
            return s

    def ruins(self):
        R = self.rng.i(44, 64)
        m = R + 17

        def score(x, z):
            bx = (x - m, z - m, x + m, z + m)
            if not self.fits(*bx, 0, 200): return None
            h, wet = self.h(*bx)
            if wet.mean() > .1 or np.median(h) < 61: return None
            rough = np.percentile(h, 92) - np.percentile(h, 8)
            return None if rough > 26 else (-rough - wet.mean() * 60 + self.rng.f(0, 10), bx)
        t = self.best(500, score)
        if t: return self.add("ruins", t[2], t[3], t[1], R=R)

    def fortress(self):
        """A place where a mountain stands behind fairly level ground."""
        s = Site("fortress", 0, 0, None)

        def score(x, z):
            top = None
            for rot in self.rng.shuffled(range(4))[:2]:
                s.x, s.z, s.rot = x, z, rot
                bx = fortress.rect(s, -47, -78, 47, 62)
                if not self.fits(*bx, -64, 250): continue
                h, wet = self.h(*fortress.rect(s, -26, 10, 26, 42))
                back, _ = self.h(*fortress.rect(s, -26, -44, 26, -10))
                F = int(np.median(h)) + 1
                rise = float(np.percentile(back, 30)) - F
                rough = np.percentile(h, 90) - np.percentile(h, 10)
                if wet.mean() > .05 or rise < 15 or rough > 26 or not 62 < F < 190: continue
                q = min(rise, 50) - rough * .6 + self.rng.f(0, 5)
                if top is None or q > top[0]: top = (q, bx, rot, F)
            return top
        t = self.best(1600, score)
        if t:
            _, bx, rot, F, x, z = t
            return self.add("fortress", x, z, bx, rot=rot, y=F, lost=self.rng.ch(LOST["fortress"]))

    def carved(self):
        """A tall mountain with one steep side to live in, and level ground at its foot for a gate."""
        w = self.w
        if self._tops is None: self._tops = self._peaks()
        s, best = Site("carved", 0, 0, None), None
        for x, z in self._tops:
            if self.window and not (self.window[0] <= x <= self.window[2] and self.window[1] <= z <= self.window[3]): continue
            if any(math.hypot(x - q[0], z - q[1]) < self.apart for q in self.great): continue
            i, j = (x >> 2) - w.c0[0] * 4, (z >> 2) - w.c0[1] * 4
            T, luck = int(w.h4[i, j]), self.rng.f(0, 25)           # not the same mountain every time
            if T > 240: continue
            for rot, (dx, dz) in enumerate(((0, 1), (-1, 0), (0, -1), (1, 0))):
                a, b = i + dx * 30, j + dz * 30
                if not (4 <= a < w.h4.shape[0] - 4 and 4 <= b < w.h4.shape[1] - 4): continue
                at = lambda k, q=0: int(w.h4[i + dx * k + dz * q, j + dz * k + dx * q])
                line = [int(np.median([at(k, q) for q in (-3, -1, 0, 1, 3)])) for k in range(29)]
                for k in range(10, 23):                              # the gate: this many cells of 4 out from the peak
                    F = line[k] + 1
                    if not 62 < F < 170 or T - F < 36 or w.w4[i + dx * (k + 3), j + dz * (k + 3)]: continue
                    fall = max(abs(v - F) for v in line[k + 1:k + 5])
                    roof = np.mean([v >= F + 15 for v in line[3:k - 1]])
                    if fall > 14 or roof < .5: continue
                    q = min(T - F, 90) * .5 + (T - F) / k * 4 + roof * 20 - fall * 1.2 + luck
                    if best and q <= best[0]: continue
                    s.x, s.z, s.rot = x, z, rot
                    bx = carved.frame(s, k * 4)
                    m = max(carved.SIDE, k * 4 + 34)                      # it reads the whole square around the peak
                    q0, q1, q2, q3 = ((x - m) >> 4) - w.c0[0], ((z - m) >> 4) - w.c0[1], ((x + m) >> 4) - w.c0[0], ((z + m) >> 4) - w.c0[1]
                    if q0 < 0 or q1 < 0 or q2 >= w.full.shape[0] or q3 >= w.full.shape[1] or not w.full[q0:q2 + 1, q1:q3 + 1].all(): continue
                    if self.fits(*bx, 318, 319) and self._core(s, k * 4, F, T): best = (q, bx, rot, F, k * 4, x, z)
        if best:
            _, bx, rot, F, front, x, z = best
            return self.add("carved", x, z, bx, rot=rot, y=F, front=front, lost=self.rng.ch(LOST["carved"]))

    def _core(self, s, front, F, T):
        """The stair, hall, gate and pit of a carved city need clear rock. Its rooms can work around a few protected places."""
        w = self.w

        def held(x0, z0, x1, z1, y0, y1):
            f = lambda x, z: {0: (x, z), 1: (-z, x), 2: (-x, -z), 3: (z, -x)}[s.rot]
            (a, b), (c, d) = f(x0, z0), f(x1, z1)
            i0, i1 = sorted((((s.x + a) >> 4) - w.c0[0], ((s.x + c) >> 4) - w.c0[0])); k0, k1 = sorted((((s.z + b) >> 4) - w.c0[1], ((s.z + d) >> 4) - w.c0[1]))
            return w.prot[i0:i1 + 1, k0:k1 + 1, max(0, (y0 - YMIN) >> 4):min(23, (y1 - YMIN) >> 4) + 1]
        lo = carved.bottom(F)
        return not held(-18, -18, 18, 18, lo - 5, lo + 15).any() and not held(-10, -10, 10, 10, lo, 319).any() and not held(-26, 0, 26, front + 16, F - 6, F + 40).any() \
            and held(-carved.SIDE, -carved.BACK, carved.SIDE, front, F, T).mean() < .3

    def strip(self):
        """A hillside to dig away: dry land with a level place at one edge for the yard, and room to go down."""
        for lo, hi in ((60, 68), (50, 58), (42, 48)):
            R, turn = self.rng.i(lo, hi), self.rng.pick([-1, 1])
            long = self.rng.pick([(self.rng.i(6, 16), 0), (0, self.rng.i(6, 16))])
            e = R + strip.EDGE
            deep = strip.depth(R)

            def score(x, z):
                bx = (x - e - long[0], z - e - long[1], x + e + long[0], z + e + long[1])
                h, wet = self.h(*bx)
                if not h.size or wet.mean() > .1 or np.percentile(h, 90) - np.percentile(h, 10) > 44: return None
                rot = self.rng.i(0, 3)
                (ox, oz), n = strip.FRONT[rot], R + 13
                cx, cz = x + ox * (n + long[0]), z + oz * (n + long[1])
                a, b = (strip.YARD, 12) if oz else (12, strip.YARD)
                y, w = self.h(cx - a, cz - b, cx + a, cz + b)
                T = int(np.median(y)) + 1
                rough = np.percentile(y, 95) - np.percentile(y, 5)
                if w.any() or rough > 16 or T < 63 or T - deep < -50: return None
                if not self.fits(*bx, T - deep - 5, 250): return None
                within = self.h(x - R, z - R, x + R, z + R)[0]
                return (-rough * 1.5 - abs(np.median(within) - T - 5) - (within < T - 6).mean() * 60 + self.rng.f(0, 8), bx, rot, T)
            t = self.best(900, score)
            if t: return self.add("strip", t[4], t[5], t[1], R=R, y=t[3], rot=t[2], turn=turn, long=long)

    def pyramid(self):
        def score(x, z):
            if "jungle" not in self.biome(x, z): return None
            bx = (x - 50, z - 50, x + 50, z + 50)
            if not self.fits(*bx, 0, 200): return None
            h, wet = self.h(x - 38, z - 38, x + 38, z + 38)
            rough = np.percentile(h, 92) - np.percentile(h, 8)
            if wet.mean() > .06 or rough > 24 or np.median(h) < 62: return None
            return (-rough + self.rng.f(0, 8), bx, self.rng.i(0, 3))
        t = self.best(700, score)
        if t: return self.add("pyramid", t[3], t[4], t[1], rot=t[2])

    def sky(self):
        R = self.rng.i(50, 60)
        m = R + 62

        def score(x, z):
            bx = (x - m, z - m, x + m, z + m)
            if not self.fits(*bx, 140, 319): return None
            hi = int(self.h(*bx)[0].max())
            return None if hi > 130 else (self.rng.f(), bx, hi)
        t = self.best(200, score)
        if t: return self.add("sky", t[3], t[4], t[1], R=R, y=max(t[2] + 78, self.rng.i(186, 206)))

    def tree(self):
        green = ("forest", "jungle", "taiga", "plains", "meadow", "savanna", "grove", "swamp")

        def score(x, z):
            b = self.biome(x, z)
            if not any(k in b for k in green): return None
            bx = (x - 52, z - 52, x + 52, z + 52)
            if not self.fits(*bx, 16, 250): return None
            h, wet = self.h(x - 24, z - 24, x + 24, z + 24)
            if wet.any() or np.ptp(h) > 14 or np.median(h) > 130: return None
            return (self.rng.f(0, 8) - np.ptp(h) + (6 if "forest" in b or "jungle" in b or "taiga" in b else 0), bx)
        t = self.best(500, score)
        if t: return self.add("tree", t[2], t[3], t[1], H=self.rng.i(74, 92))

    def _lesser(self, kind, tries, half, reach, slope, gap, coast=False, **kw):
        a, b = half

        def score(x, z):
            bx = (x - a, z - b, x + a, z + b)
            if not self.fits(*bx, 40, 200, gap): return None
            h, wet = self.h(x - reach[0], z - reach[1], x + reach[0], z + reach[1])
            if wet.any() or np.ptp(h) > slope: return None
            if coast:
                w = self.h(x - 28, z - 28, x + 28, z + 28)[1].mean() if self.fits(x - 28, z - 28, x + 28, z + 28, 40, 200, 0) else 0
                if w < .3: return None
                return (w, bx)
            return (self.rng.f(), bx)
        t = self.best(tries, score)
        if t:
            s = self.add(kind, t[2], t[3], t[1], **kw)
            s.major = False
            return s

    def hut(self): return self._lesser("hut", 25, (17, 17), (11, 11), 5, 3)

    def cave(self):
        """A steep mountainside with room behind it for the size of cave wanted."""
        for size in dict.fromkeys((self.rng.wpick({"small": 5, "medium": 3, "large": 2.5}), "medium", "small")):
            a = cave.SIZE[size][0]

            def score(x, z):
                bx = (x - a, z - a, x + a, z + a)
                if not self.fits(*bx, 40, 220, 1): return None
                h, wet = self.h(*bx)
                n = h.shape[0] // 2
                if np.ptp(h) < 20 or wet[n - 2:n + 3, n - 2:n + 3].any(): return None
                here, top = int(h[n, n]), None
                for rot, (dx, dz) in enumerate(((0, 1), (-1, 0), (0, -1), (1, 0))):       # the way out of the mountain
                    at = lambda k, w=0: int(h[np.clip(n - dx * k + dz * w, 0, h.shape[0] - 1), np.clip(n - dz * k + dx * w, 0, h.shape[1] - 1)])
                    rise = min(at(3, w) for w in (-1, 0, 1)) - here
                    deep = np.mean([at(k, w) - here for k in range(2, max(4, a // 4 - 1)) for w in (-3, 0, 3)])
                    drop = here - at(-2)
                    if rise < 8 or drop > 9 or drop < -4 or deep < {"small": 7, "medium": 11, "large": 17}[size]: continue
                    q = min(rise, 16) + min(deep, 24) * .6 - abs(drop)
                    if top is None or q > top[0]: top = (q + self.rng.f(0, 6), bx, rot)
                return top
            t = self.best(260, score)
            if t:
                s = self.add("cave", t[3], t[4], t[1], rot=t[2], size=size)
                s.major = False
                return s

    def monument(self, near=None, stock=None):
        """One piece of architecture on its own: on the outskirts of *near*, or far from anything."""
        r = self.rng
        name = (stock or pieces.Stock(r, near.biome if near else "")).draw(*((19, 19) if r.ch(.5) else (15, 15)))
        w, d = pieces.CATALOGUE[name][1:3]
        w, d = min(21, w + 2 * r.i(0, 3)), min(21, d + 2 * r.i(0, 3))
        m = max(w, d) // 2

        def score(x, z):
            bx = (x - m - 9, z - m - 9, x + m + 9, z + m + 9)
            if not self.fits(*bx, 40, 220, 0 if near else 3): return None
            h, wet = self.h(x - m - 2, z - m - 2, x + m + 2, z + m + 2)
            if wet.any() or np.ptp(h) > 6: return None
            return (r.f() - np.ptp(h) * .12, bx)
        if near:
            x0, z0, x1, z1 = near.box
            top = None
            for _ in range(70):
                a, b = r.f(8, 100), r.f(-60, 60)
                x, z = {0: (x1 + a, near.z + b), 1: (x0 - a, near.z + b), 2: (near.x + b, z1 + a), 3: (near.x + b, z0 - a)}[r.i(0, 3)]
                x, z = int(x), int(z)
                s = score(x, z)
                if s and (top is None or s[0] > top[0]): top = (*s, x, z)
        else: top = self.best(30, score)
        if not top: return None
        _, bx, x, z = top
        if near:                                                           # its front to whoever would have come to see it
            dx, dz = near.x - x, near.z - z
            rot = (3 if dx > 0 else 1) if abs(dx) > abs(dz) else (0 if dz > 0 else 2)
        else: rot = r.i(0, 3)
        for _ in range(60):
            title = pieces.title(r, name, near)
            if title not in self.used: break
        self.used.add(title)
        s = self.add("monument", x, z, bx, name=title, piece=name, size=(w, d), rot=rot, near=near)
        s.major = False
        return s

    def lighthouse(self): return self._lesser("lighthouse", 700, (19, 19), (6, 6), 8, 2, True)

    def bones(self):
        rot = self.rng.i(0, 1)
        f = lambda a, b: (a, b) if rot == 0 else (b, a)
        return self._lesser("bones", 160, f(37, 16), f(32, 10), 7, 2, rot=rot)

    def marvels(self, n):
        """Up to n different one-of-a-kind sights, each on the best ground for it and well away from the others."""
        r, w, at = self.rng, self.w, []
        cat = marvels.CATALOGUE
        for key in sorted((k for k in cat if k not in self.shown), key=lambda k: -r.f() ** (1 / cat[k].weight)):
            if len(at) >= n: break
            m = cat[key]
            M, inner = m.size, max(8, int(m.size * .62))

            def score(x, z):
                if m.biome and not any(b in self.biome(x, z) for b in m.biome): return None
                if any(math.hypot(x - q[0], z - q[1]) < 230 for q in at) or self.great and math.hypot(x - self.great[0][0], z - self.great[0][1]) < 110: return None
                bx = (x - M, z - M, x + M, z + M)
                if not self.fits(*bx, 40, 110, 1): return None
                h, wet = self.h(*bx)
                mid, midwet = self.h(x - inner, z - inner, x + inner, z + inner)
                if h.max() + m.rise > 312: return None
                q = r.f(0, 6)
                if m.at in ("shallow", "sea"):
                    deep = 62 - float(np.median(mid))
                    if midwet.mean() < .97 or wet.mean() < .85 or not m.depth[0] <= deep <= m.depth[1] or 62 - mid.max() < min(4, m.depth[0] - 1): return None
                    q -= np.ptp(mid) * .3 + (deep * .25 if m.at == "shallow" else 0)
                elif m.at == "flat":
                    rough = np.percentile(mid, 95) - np.percentile(mid, 5)
                    if midwet.mean() > .01 or wet.mean() > .12 or rough > m.slope or np.median(mid) < 62 or np.median(mid) - h.min() > 16: return None
                    q -= rough
                elif m.at == "shore":
                    if not .25 < midwet.mean() < .7 or 62 - mid.min() > m.depth[1] or mid.max() > 62 + m.slope: return None
                lo = int(np.percentile(mid, 5)) - m.down
                return (q, bx) if self.fits(*bx, lo, int(h.max()) + m.rise, 1) else None
            t = self.best(900 if m.biome or m.at in ("sea", "shallow") else 350, score)
            if t:
                s = self.add("marvel", t[2], t[3], t[1], name=m.title, piece=key, M=M, rot=r.i(0, 3))
                s.major = False
                at.append((s.x, s.z))

    # -- roads --------------------------------------------------------------------
    def gates(self, s):
        """(outer, inner) points where a road could arrive: clear of the site, and at the edge of what is built there."""
        x0, z0, x1, z1 = s.box
        if s.kind == "sky": return []
        d = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        front = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}
        if s.kind in ("castle", "fortress", "pyramid", "carved", "strip"): d = [front[s.rot]]
        if s.kind == "hold": d = [(-front[s.rot][0], -front[s.rot][1])] + [(front[s.rot][1], front[s.rot][0]), (-front[s.rot][1], -front[s.rot][0])]
        at = lambda dx, dz, e: ((x1 + e if dx > 0 else x0 - e) if dx else s.x, (z1 + e if dz > 0 else z0 - e) if dz else s.z)
        deep = {"city": -11, "nether": -nether.EDGE + 5, "ruins": -14, "pyramid": -5, "strip": -7}.get(s.kind, 0)
        return [(at(*q, 14), at(*q, deep)) for q in d]

    def summit_gate(self, s):
        """(point, level, heading) from which a road leaves a site that stands on high ground."""
        fx, fz = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}[s.rot]
        q = int(s.R * .82) + 12 if s.kind == "castle" else eyrie.R + 6
        n = int(s.R * .8) if s.kind == "castle" else eyrie.R
        h = self.h(s.x - n, s.z - n, s.x + n, s.z + n)[0]
        lv = max(np.percentile(h, 65), np.percentile(h, 95) - 9) if s.kind == "castle" else eyrie.level(h)
        return (s.x + fx * q, s.z + fz * q), float(lv), survey.heading(fx, fz)

    def _doorstep(self, sv, s, open_):
        """Let a road use the ground around a summit site, outside its walls."""
        x0, z0, x1, z1 = s.box
        rad = s.R + 12 if s.kind == "castle" else eyrie.R + 7
        (ax, az), _, way = self.summit_gate(s)
        dx, dz = survey.DIRS[way]
        lane = {sv.cell((ax + dx * k, az + dz * k)) for k in range(0, 40, 6)}
        a, b = sv.cell((x0 - 12, z0 - 12)), sv.cell((x1 + 12, z1 + 12))
        for i in range(max(0, a[0]), min(sv.shut.shape[0], b[0] + 1)):
            for j in range(max(0, a[1]), min(sv.shut.shape[1], b[1] + 1)):
                p = sv.at(i, j)
                if not open_[i, j] and ((i, j) in lane or math.hypot(p[0] - s.x, p[1] - s.z) > rad): sv.shut[i, j] = False

    def _peaks(self):
        """Mountaintops, the most commanding first."""
        w = self.w
        h = ndi.uniform_filter(w.h4.astype(np.float32), 5)
        lift = h - ndi.uniform_filter(w.h4.astype(np.float32), 70)
        top = (ndi.maximum_filter(h, 31) == h) & (lift > 22) & (h > 88)
        q = np.argwhere(top)
        q = q[np.argsort(-lift[top])]
        return [((int(i) + w.c0[0] * 4) * 4 + 2, (int(j) + w.c0[1] * 4) * 4 + 2) for i, j in q]

    def eyries(self, sv, natural, n):
        """Towers on mountaintops, kept only where a road can be brought up to them."""
        out = []
        for x, z in self._peaks()[:40]:
            if len(out) >= n: break
            bx = (x - 22, z - 22, x + 22, z + 22)
            if not self.fits(*bx, 48, 250) or not self.fits(x - 27, z - 27, x + 27, z + 27, 318, 319, 0) or any(math.hypot(x - q.x, z - q.z) < 260 for q in self.sites if q.major or q.kind == "eyrie"): continue
            h, wet = self.h(x - eyrie.R, z - eyrie.R, x + eyrie.R, z + eyrie.R)
            if wet.any() or np.ptp(h) > 34: continue
            far = self.h(x - 34, z - 34, x + 34, z + 34)[0]
            m = far.shape[0] // 2
            sides = [far[m - 3:m + 4, -5:].mean(), far[:5, m - 3:m + 4].mean(), far[m - 3:m + 4, :5].mean(), far[-5:, m - 3:m + 4].mean()]
            shut = sv.shut.copy()
            for rot in np.argsort([-v for v in sides])[:2]:                # the gentlest side
                t = Site("eyrie", x, z, bx, rot=int(rot), R=eyrie.R)
                self._doorstep(sv, t, natural)
                p, y, way = self.summit_gate(t)
                path = sv.descend(p, y, way)
                sv.shut = shut.copy()
                if path is None: continue
                s = self.add("eyrie", x, z, bx, rot=int(rot), R=eyrie.R, lane=True)
                s.major = False
                self._shut(sv.shut, s.box, sv)
                out.append(self._lane(s, None, path, [(*p, y)], []))
                sv.close(path)
                break
        return out

    def _shut(self, shut, box, sv):
        a, b = sv.cell(box[:2]), sv.cell(box[2:])
        shut[max(0, a[0]):b[0] + 1, max(0, a[1]):b[1] + 1] = True

    def _lane(self, a, b, path, head, tail):
        stub = [int(math.dist(e[0][:2], e[-1][:2])) if len(e) > 1 else 0 for e in (head, tail)]
        return dict(a=a, b=b, path=survey.smooth(path, np.array(head, float), np.array(tail, float)), stub=stub, biome=self.biome)

    def roads(self, spacing, pairs_too=True, towers=0):
        """Roads up to high places first, then some between neighbouring great sites, wherever one could sensibly have run."""
        w = self.w
        n4 = w.h4.shape
        shut = ~np.repeat(np.repeat(self.ok, 4, 0), 4, 1)
        guard = np.zeros(self.ok.shape, bool)
        i, j = np.indices(self.ok.shape)
        for dy in (-1, 0, 1): guard |= w.prot[i, j, np.clip(self.surf + dy, 0, 23)]
        shut |= np.repeat(np.repeat(guard, 4, 0), 4, 1)
        natural = survey.Survey(w, shut).shut                          # closed by nature or by players, whatever is built
        for x0, z0, x1, z1 in self.boxes:
            shut[max(0, ((x0 - 3) >> 2) - w.c0[0] * 4):max(0, ((x1 + 3) >> 2) - w.c0[0] * 4 + 1), max(0, ((z0 - 3) >> 2) - w.c0[1] * 4):max(0, ((z1 + 3) >> 2) - w.c0[1] * 4 + 1)] = True
        shut |= ~ndi.binary_erosion(~shut, iterations=1)
        sv = survey.Survey(w, shut)
        good = lambda q: sv.inside(sv.cell(q)) and not sv.shut[sv.cell(q)]
        ground = lambda q: float(w.h4[np.clip((int(q[0]) >> 2) - w.c0[0] * 4, 0, n4[0] - 1), np.clip((int(q[1]) >> 2) - w.c0[1] * 4, 0, n4[1] - 1)])
        out = self.eyries(sv, natural, towers)
        self.net = sv, ground, good, out, {}
        if not pairs_too: return out
        great = [s for s in self.sites if s.major]

        def clear(p, d):
            """The first open, dry spot straight out from a gate, or a little to one side of that."""
            for k in (0, 6, 12, 18, 24):
                for t in (0, 8, -8):
                    c = (p[0] + d[0] * k - d[1] * t, p[1] + d[1] * k + d[0] * t)
                    if good(c) and not sv.wet[sv.cell(c)] and abs(ground(c) - ground(p)) < 3 + k * .4: return c
        # Each end: outer point, level, heading outwards, and the fixed points from the site to it.
        ends = {}
        for s in great:
            if s.kind == "castle":
                p, y, way = self.summit_gate(s)
                self._doorstep(sv, s, natural)
                ends[s] = [(p, y, way, [(*p, y)])]
            else:
                ends[s] = [(p, ground(p), survey.heading(*d), [(*q, ground(q)), (*p, ground(p))]) for g, q in self.gates(s)
                           for d in [(np.sign(round(g[0] - q[0])), np.sign(round(g[1] - q[1])))] for p in [clear(g, d)] if p]
        room = {s: min(3, len(ends[s])) for s in great}
        self.net = sv, ground, good, out, ends

        def join(a, b):
            e, f = min(((e, f) for e in ends[a] for f in ends[b]), key=lambda t: math.dist(t[0][0], t[1][0]))
            if math.dist(e[0], f[0]) < 60: return False
            path = sv.link(e[0], e[1], e[2], f[0], f[1], f[2])
            if path is None: return False
            wet = np.array([sv.wet[sv.cell(q)] for q in path[:, :2]])
            lab, n = ndi.label(wet)
            if wet.mean() > .4 or (n and np.bincount(lab)[1:].max() * survey.CELL > 180): return False      # nobody bridged a sea
            lane = self._lane(a, b, path, e[3], f[3][::-1])
            if self._runs_into(lane["path"], out): return False
            for s, t in ((a, e), (b, f)):
                room[s] -= 1; ends[s].remove(t)
                if s.kind == "castle": s.lane = True
            out.append(lane)
            sv.close(path)
            return True
        near = lambda a: sorted((b for b in great if b is not a and room[b] > 0), key=lambda b: math.hypot(a.x - b.x, a.z - b.z))
        for s in great:                                                # a castle on a height always has its road
            if s.kind != "castle" or not room[s]: continue
            p, y, way, head = ends[s][0]
            around = self.h(max(s.x - 260, w.c0[0] * 16), max(s.z - 260, w.c0[1] * 16), s.x + 260, s.z + 260)[0]
            if y - np.percentile(around, 12) < 28: continue
            if self.rng.ch(.6) and any(join(s, b) for b in near(s)[:2] if math.hypot(s.x - b.x, s.z - b.z) < spacing * 1.4): continue
            path = sv.descend(p, y, way)
            if path is None: continue
            room[s] = 0; s.lane = True
            out.append(self._lane(s, None, path, head, []))
            sv.close(path)
        pairs = sorted((math.hypot(a.x - b.x, a.z - b.z), i, j) for i, a in enumerate(great) for j, b in enumerate(great) if i < j)
        for d, i, j in pairs:
            a, b = great[i], great[j]
            if d > spacing * 1.7 or room[a] < 1 or room[b] < 1 or not self.rng.ch(.85): continue
            join(a, b)
        for s in great:                                                # whoever is still cut off is reached from the nearest road
            if ends[s] and not any(s in (q["a"], q["b"]) for q in out): self._fork(s, ends[s], spacing * 1.1)
        for q in [q for q in out if q["b"] is None]: self._onward(q)
        return out

    @staticmethod
    def _runs_into(P, out, skip=(0, 0), near=11):
        """Would this way cross or crowd a road that is already there?"""
        if not out: return False
        d, _ = cKDTree(np.vstack([q["path"][:, :2] for q in out])).query(P[skip[0]:len(P) - skip[1], :2])
        return len(d) == 0 or d.min() < near

    def _junctions(self, q):
        """Places along a road where another could leave it: level with the ground, dry, and not close to an end or another fork."""
        sv, P = self.net[0], q["path"]
        if "flat" not in q:
            c = [sv.cell(p) for p in P[:, :2]]
            good = np.array([sv.inside(t) and not sv.wet[t] and sv.steep[t] < .22 and abs(sv.h[t] - y) < 2.5 for t, y in zip(c, P[:, 2])])
            good = ndi.minimum_filter1d(good.astype(np.uint8), 31, mode="constant")
            good[:q["stub"][0] + 50] = 0; good[max(0, len(P) - q["stub"][1] - 50):] = 0
            q["flat"] = good.astype(bool)
        at = np.nonzero(q["flat"])[0][::6]
        for f in q.get("forks", []): at = at[np.abs(at - f["i"]) > 110]
        return at

    def _fork(self, s, ends, reach):
        """Bring a side road to *s* from the nearest road that has somewhere to leave it. *ends* as in roads()."""
        sv, ground, good, out, _ = self.net
        try_ = sorted((float(d), k, int(i)) for k, q in enumerate(out) if q["a"] is not s and q["b"] is not s
                      for i in self._junctions(q) for d in [math.hypot(q["path"][i, 0] - s.x, q["path"][i, 1] - s.z)] if 60 < d < reach)
        seen = []
        for d, k, i in try_:
            q = out[k]; P = q["path"]
            if any(k == a and abs(i - b) < 60 for a, b in seen): continue
            if len(seen) == 4: break
            seen.append((k, i))
            t = P[i + 4, :2] - P[i - 4, :2]
            t /= np.hypot(*t)
            side = 1 if (s.x - P[i, 0]) * -t[1] + (s.z - P[i, 1]) * t[0] > 0 else -1
            nx, nz = -t[1] * side, t[0] * side
            p = (P[i, 0] + nx * 14, P[i, 1] + nz * 14)
            if not sv.inside(sv.cell(p)) or sv.wet[sv.cell(p)] or abs(ground(p) - P[i, 2]) > 3: continue
            e = min(ends, key=lambda e: math.dist(e[0], p))
            if math.dist(e[0], p) < 30: continue
            path = sv.link(p, ground(p), survey.heading(nx, nz), e[0], e[1], e[2], 1.5)
            if path is None or len(path) < 3: continue
            wet = np.array([sv.wet[sv.cell(c)] for c in path[:, :2]])
            if wet.mean() > .3: continue
            a = Site("fork", P[i, 0], P[i, 1], None, name="a fork in the road", major=False, lane_of=q)
            lane = self._lane(a, s, path, [(P[i, 0], P[i, 1], P[i, 2]), (*p, ground(p))], e[3][::-1])
            if self._runs_into(lane["path"], out, (20, 0)): continue
            q.setdefault("forks", []).append(dict(i=i, x=float(P[i, 0]), z=float(P[i, 1]), t=(float(t[0]), float(t[1])), side=side, to=s))
            out.append(lane); sv.close(path)
            ends.remove(e)
            if s.kind == "castle": s.lane = True
            return lane

    def _onward(self, q):
        """A mountain road comes down to the lowlands. Carry it on to the nearest other road, if there is one."""
        sv, ground, good, out, _ = self.net
        P = q["path"]
        t = P[-1, :2] - P[-9, :2]
        t /= np.hypot(*t)
        p = tuple(P[-1, :2] + t * 14)
        if not good(p) or sv.wet[sv.cell(p)] or abs(ground(p) - P[-1, 2]) > 3: return
        s = Site("foot", P[-1, 0], P[-1, 1], None, name=f"the foot of {q['a'].name}", major=False, lane_of=q, leads=q["a"])
        keep = [o for o in out if o is not q]
        self.net = sv, ground, good, keep, _
        n = len(keep)
        lane = self._fork(s, [(p, ground(p), survey.heading(*t), [(P[-1, 0], P[-1, 1], P[-1, 2]), (*p, ground(p))])], 650)
        self.net = sv, ground, good, out, _
        if lane and self._runs_into(lane["path"], [q], (0, 20)):           # it doubled back on itself
            f = lane["a"].lane_of["forks"]; f.pop(); lane = None
        if lane: out.append(lane); q["on"] = True

    def spurs(self):
        """Side roads from the great roads to lesser finds, and old ways out of great places that lead to one."""
        sv, ground, good, out, ends = self.net
        for s in self.sites:
            if s.major or s.kind == "eyrie": continue
            self._shut(sv.shut, s.box, sv)
        deep = {"small": 5, "monument": 7, "hut": 3}
        def doors(s):
            x0, z0, x1, z1 = s.box
            e = []
            for dx, dz in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                at = lambda k: ((x1 + k if dx > 0 else x0 - k) if dx else s.x, (z1 + k if dz > 0 else z0 - k) if dz else s.z)
                p, q = at(12), at(-deep.get(s.kind, 1))
                if good(p) and not sv.wet[sv.cell(p)] and abs(ground(p) - ground(q)) < 5: e.append((p, ground(p), survey.heading(dx, dz), [(*q, ground(q)), (*p, ground(p))]))
            return e
        lesser = [s for s in self.sites if not s.major and s.kind in SPURS and not getattr(s, "near", None)]
        done = set()
        for s in [s for s in self.sites if s.major and ends.get(s)]:       # a great place no road goes to has at least an old track out
            if any(s in (q["a"], q["b"]) for q in out): continue
            tries = 0
            for t in sorted(lesser, key=lambda t: math.hypot(t.x - s.x, t.z - s.z)):
                d = math.hypot(t.x - s.x, t.z - s.z)
                if t in done or d < 170: continue
                if d > 620 or tries == 5: break
                e = doors(t)
                if not e: continue
                tries += 1
                a, b = min(((a, b) for a in ends[s] for b in e), key=lambda k: math.dist(k[0][0], k[1][0]))
                path = sv.link(*a[:3], *b[:3], 1.7)
                if path is None or np.mean([sv.wet[sv.cell(c)] for c in path[:, :2]]) > .3: continue
                lane = self._lane(s, t, path, a[3], b[3][::-1])
                if self._runs_into(lane["path"], out): continue
                if s.kind == "castle": s.lane = True
                out.append(lane); sv.close(path); done.add(t)
                break
        for s in self.rng.shuffled(lesser):
            if s not in done and self.rng.ch(SPURS[s.kind]):
                e = doors(s)
                if e: self._fork(s, e, REACH)

    def plan(self, spacing=SPACING, only=None):
        """Scatter the great sites the way the game scatters End cities.

        The world is cut into squares *spacing* blocks wide. Each square gets at most one great site, kept out of its
        far edge so that neighbours are never closer than SEPARATION of the spacing. A square with no fitting land stays wild.
        """
        w = self.w
        kinds = [k for k in GREAT if not only or k in only]
        lone = not only or len(kinds) > 1                                     # asked for by itself, it may come as often as it likes
        if lone and "nether" in kinds and not only and not self.rng.ch(INCURSION): kinds.remove("nether")
        room = int(spacing * (1 - SEPARATION))
        self.apart = spacing * SEPARATION
        ox, oz = self.rng.i(0, spacing - 1), self.rng.i(0, spacing - 1)
        x0, z0 = w.c0[0] * 16, w.c0[1] * 16
        x1, z1 = x0 + w.full.shape[0] * 16, z0 + w.full.shape[1] * 16
        cells = [(a * spacing + ox, b * spacing + oz) for a in range((x0 - ox) // spacing, (x1 - ox) // spacing + 1)
                 for b in range((z0 - oz) // spacing, (z1 - oz) // spacing + 1)] if kinds else []
        built, variants = {k: 0 for k in kinds}, self.rng.shuffled(["lava", "city"])

        def attempt(window):
            self.window = window
            if not self._candidates().size: return False
            # The kind most overdue goes first, so even a small world gets variety. Some kinds fit almost anywhere;
            # rather than let them fill every gap, give up after a few and leave that square wild.
            order = sorted(kinds, key=lambda k: (built[k] + self.rng.f(0, .9)) / GREAT[k])
            x0_, z0_ = (window[0] + room // 2, window[1] + room // 2) if window else (0, 0)
            if "pyramid" in kinds and window and "jungle" in self.biome(x0_, z0_) and built["pyramid"] <= min(built.values()) + 1:
                order.sort(key=lambda k: k != "pyramid")          # jungle is too rare to spend on a castle
            if "carved" in kinds and window and built["carved"] < max(1, len(cells) // 12):
                order.sort(key=lambda k: k != "carved")           # so are mountains tall enough to live in
            if lone and built.get("nether") and "nether" in order: order.remove("nether")
            for kind in order[:5]:
                got = (self.pit(variants[built["pit"] % 2]) or self.pit(variants[(built["pit"] + 1) % 2])) if kind == "pit" else getattr(self, kind)()
                if got:
                    built[kind] += 1
                    self.great.append((got.x, got.z))
                    return True
            return False
        if "carved" in kinds and len(cells) > 6:           # few mountains will do, so one is claimed before the grid can miss them all
            got = self.carved()
            if got: built["carved"] += 1; self.great.append((got.x, got.z))
        for x, z in self.rng.shuffled(cells):
            if len(cells) > 6 and self.rng.ch(WILD): continue
            attempt((x, z, x + room, z + room))
        if kinds and not self.sites: attempt(None)       # a tiny world still deserves one
        self.window = None
        lanes, n = [], self.ok.sum() / 4000 * EYRIES * (SPACING / spacing) ** 2
        if not only or only & {"road", "eyrie"}:
            lanes = self.roads(spacing, not only or "road" in only, max(1, round(n)) if not only or "eyrie" in only else 0)
        built_on = len(self.boxes)
        self._claim(lanes)
        self.lanes = self.boxes[built_on:]                              # lesser finds may stand close to a road, but not on it
        if not only or "marvel" in only:
            n = self.ok.sum() / 4000 * MARVELS * (SPACING / spacing) ** 2
            self.marvels(99 if only and len(only) == 1 else max(3, int(n) + (self.rng.f() < n % 1)))
        if not only or "monument" in only:
            for s in [s for s in self.sites if s.major and s.kind in AROUND]:
                stock = pieces.Stock(self.rng, s.biome)
                for _ in range(self.rng.i(*AROUND[s.kind])): self.monument(s, stock)
        for kind, per in LESSER.items():
            if only and kind not in only: continue
            n = self.ok.sum() / 4000 * per * (SPACING / spacing) ** 2      # 4000 chunks is about 1000 x 1000 blocks
            for _ in range(int(n) + (self.rng.f() < n % 1)): getattr(self, kind)()
        if not only or "road" in only:
            n = len(lanes)
            self.spurs()                                                  # adds to lanes
            self._claim(lanes[n:])
        return self.sites, lanes

    def _claim(self, lanes):
        for q in lanes:
            P = q["path"]
            P = P[q["stub"][0]:len(P) - q["stub"][1]]
            for k in range(0, len(P), 24):
                t = P[k:k + 25]
                self.boxes.append((int(t[:, 0].min()) - 9, int(t[:, 1].min()) - 9, int(t[:, 0].max()) + 9, int(t[:, 1].max()) + 9))


BUILD = {"city": city.build, "nether": nether.build, "hold": hold.build, "pit": pit.build, "castle": castle.build, "small": small.build,
         "ruins": foundations.build, "fortress": fortress.build, "carved": carved.build, "pyramid": pyramid.build, "sky": sky.build, "tree": giants.tree,
         "strip": strip.build, "hut": hermit.build, "cave": cave.build, "bones": giants.bones, "eyrie": eyrie.build, "lighthouse": giants.lighthouse, "monument": pieces.build, "marvel": marvels.build}
