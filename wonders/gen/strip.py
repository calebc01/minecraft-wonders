"""Strip mines: a whole hillside dug away in steps, with a railway winding down to whatever they found at the bottom.

The pit is one height map. Everything above it is taken away and nothing is put back, so the walls are the world's own rock with
its own ore showing. Bench 1 is the highest step, bench K the floor. Each bench is reached from the one above by a ramp, and the
ramps go round the four sides in turn, so road and rails follow one line from the yard to the floor.

Places are given as (side, u, t): u blocks out from the middle towards that side, t blocks along it towards the next side.
"""
import math
import numpy as np
from scipy import ndimage as ndi
from .. import nbt
from ..blocks import AIR, B, STATES, Table, is_air, is_fluid, is_leaf, is_plant, by_name
from ..styles import BLACK, BRICK, STONE, surface_style
from ..voxel import Mix, Vox, noise, rubble
from ..world import Canvas
from .decay import weather
from .parts import building, column, full, skull

H, W = 8, 6.5                              # height and width of a bench
RAMP = 12                                  # a ramp runs this far to each side of the middle, falling one block in three
YARD, DEEP = 36, 24                        # the yard at the gate: half its width, and how far back it goes
EDGE = 31                                  # from the rim to the edge of the site
FRONT = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}
SHORT = {(0, -1): "north", (0, 1): "south", (-1, 0): "west", (1, 0): "east"}
ROAD = Mix("gravel*4 cobblestone*2 andesite packed_mud coarse_dirt")
WASTE = Mix("gravel*4 cobblestone*3 coarse_dirt*2 andesite")
SPOIL = Mix("gravel*4 cobblestone*3 stone coal_ore*.5 iron_ore*.3 copper_ore*.4")
is_rock = by_name("stone|deepslate|andesite|diorite|granite|tuff|calcite")
is_ore = by_name(".*_ore")


def benches(R): return int((R - 16) / W) + 1


def depth(R): return benches(R) * H


class Mine:
    def __init__(self, world, ctx, site):
        self.ctx, self.r, self.s = ctx, ctx.rng, site
        r = self.r
        self.R, self.T, self.K = site.R, site.y, benches(site.R)
        self.turn = site.turn
        ex, ez = site.long
        self.c = c = Canvas(world, r, site.x - self.R - ex - EDGE, site.z - self.R - ez - EDGE, site.x + self.R + ex + EDGE, site.z + self.R + ez + EDGE)
        self.g = c.ground()
        self.st = surface_style(r, site.biome) if r.ch(.4) else r.pick([STONE, BRICK])()
        self.kept = r.wear < .8                                  # somebody still works here, or at least greases the wheels
        self.sound = max(0, 1 - max(0, r.wear - .1) * .75)       # chance that any one plank, rail or post is still there
        self.wood = "spruce" if r.ch(.6) else "dark_oak"
        self.bend = [(r.f(-5, 4), r.f(-2.5, 2.5)) for _ in range(4)]
        self.level = lambda k: self.T - H * k
        self.rim = lambda k: self.R - (k - 1) * W
        self.face = 3 if (self.K - 1) % 4 == 1 else 1             # the side being dug when it all stopped: never the one the last ramp comes down
        self.info = {}

    # -- where things are -------------------------------------------------------------------
    def side(self, n):
        k = (self.s.rot + self.turn * n) % 4
        return FRONT[k], FRONT[(k + self.turn) % 4]

    def at(self, n, u, t):
        (ox, oz), (tx, tz) = self.side(n)
        e = abs(ox) * self.s.long[0] + abs(oz) * self.s.long[1]
        return round(self.s.x + ox * (u + e) + tx * t), round(self.s.z + oz * (u + e) + tz * t)

    def uv(self, n, X, Z):
        (ox, oz), (tx, tz) = self.side(n)
        e = abs(ox) * self.s.long[0] + abs(oz) * self.s.long[1]
        return (X - self.s.x) * ox + (Z - self.s.z) * oz - e, (X - self.s.x) * tx + (Z - self.s.z) * tz

    def out(self, n): return SHORT[self.side(n)[0]]
    def into(self, n): return SHORT[tuple(-v for v in self.side(n)[0])]
    def ix(self, x, z): return x - self.c.o[0], z - self.c.o[2]

    def rho(self, X, Z):
        """How far out a point lies, counted in the shape of the pit: straight sides, uneven rounded corners."""
        dx, dz = X - self.s.x, Z - self.s.z
        a, b = np.maximum(np.abs(dx) - self.s.long[0], 0.0), np.maximum(np.abs(dz) - self.s.long[1], 0.0)
        p = (a ** 4 + b ** 4) ** .25
        s = (2 * a * b / np.maximum(a * a + b * b, 1e-6)) ** 2
        q = (dx > 0) * 1 + (dz > 0) * 2
        A, C = np.array([v[0] for v in self.bend])[q], np.array([v[1] for v in self.bend])[q]
        return p * (1 + s * (A + C * np.sin(6 * np.arctan2(b, a))) / self.R)

    # -- digging ------------------------------------------------------------------------------
    def dig(self):
        c, r, R, T, K, g = self.c, self.r, self.R, self.T, self.K, self.g
        X, Z = np.meshgrid(np.arange(c.o[0], c.hi[0] + 1), np.arange(c.o[2], c.hi[2] + 1), indexing="ij")
        self.X, self.Z = X, Z
        self.D = D = self.rho(X, Z)
        band = np.clip(np.floor((R - D) / W) + 1, -3, K).astype(int)
        F = (T - H * band).astype(float)
        for k in range(1, K + 1):                                  # ramps, left standing against the wall
            u, t = self.uv(k - 1, X, Z)
            m = (band >= k) & (u >= round(self.rim(k) - 2.5) - 2) & (t >= -RAMP - 5) & (t <= RAMP)
            F[m] = self.level(k - 1) - np.ceil(np.maximum(t[m] + RAMP, 0) / 3)
        u, t = self.uv(0, X, Z)
        far = np.hypot(np.maximum(u - R - DEEP, 0), np.maximum(np.abs(t) - YARD, 0))
        yard = (D > R) & (u > R - 6)
        lift = np.where(yard, T + np.ceil(far * 1.4), 999)
        F = np.where(band > -3, np.minimum(F, lift), lift)
        self.F = F = np.where(F > 900, g + 1, F).astype(int)
        self.pad = yard & (far == 0)
        self.path = self.line()
        c.clear_plants((D < R + 3 * W) | (yard & (far < 6)), g)
        Y = np.arange(c.arr.shape[1])[None, :, None] + c.o[1]
        a = c.arr
        cut = (D <= R) | (F <= g)
        a[cut[:, None, :] & (Y >= F[:, None, :])] = AIR
        # The yard is levelled, filled where the land falls away.
        low = np.where(yard, np.where(far == 0, T, T - np.ceil(far * 1.2)), -99).astype(int)
        fill = (Y < low[:, None, :]) & (Y > g[:, None, :])
        a[fill] = Mix("dirt*3 stone cobblestone coarse_dirt").sample(r, int(fill.sum()))
        self.L = np.maximum(np.minimum(np.where(cut, F, g + 1), g + 1), low)            # walking level of every column
        # Bare rock underfoot, with waste lying about and the turf creeping back; never over ore.
        n = noise(r, D.shape, 9, 2)
        i, j = np.nonzero(self.pad)
        tops = c.orig[i, np.clip(g[i, j] - c.o[1], 0, None), j]
        turf = STATES[int(np.bincount(tops).argmax())][0]
        if turf not in ("grass_block", "podzol", "sand", "red_sand", "snow_block", "mud", "moss_block"): turf = "coarse_dirt"
        for m, mat in ((cut & (n > .3) & (D <= R + 1), WASTE), (cut & (D > R + 1), Mix(f"coarse_dirt*2 {turf}*4 gravel dirt")), (self.pad, Mix(f"coarse_dirt*4 gravel*2 packed_mud*2 {turf}"))):
            i, j = np.nonzero(m)
            y = self.L[i, j] - 1 - c.o[1]
            ok = ~is_ore[a[i, y, j]] & ~is_air[a[i, y, j]] & ~is_air[a[i, y - 1, j]] & ~is_fluid[a[i, y, j]]
            a[i[ok], y[ok], j[ok]] = mat.sample(r, int(ok.sum()))
        self.busy = np.zeros(D.shape, bool)
        self.lay_road()

    def line(self):
        """The one way down, as neighbouring cells from the back of the yard to the floor."""
        P = [self.at(0, self.R + DEEP - 2, 0), self.at(0, self.R + 4, 0), self.at(0, self.R + 4, -RAMP - 3)]
        for k in range(1, self.K + 1):
            u = round(self.rim(k) - 2.5)
            P += [self.at(k - 1, u, -RAMP - 3), self.at(k - 1, u, RAMP + 1)]
            if k < self.K:                                         # along the bench to the next side
                nxt = round(self.rim(k + 1) - 2.5)
                a, b = self.at(k - 1, u, RAMP + 1), self.at(k, self.rim(k + 1) + 4, -RAMP - 3)
                P += self.contour(self.rim(k + 1) + 4, a, b) + [b]
            else: P += [self.at(k - 1, u, RAMP + 3), self.at(k - 1, 0, RAMP + 3) if self.rim(k) > RAMP + 6 else self.at(k - 1, 2, RAMP)]
        out = [P[0]]
        for x, z in P[1:]:
            while out[-1] != (x, z):
                a, b = out[-1]
                q = (a + (x > a) - (x < a), b) if abs(x - a) >= abs(z - b) else (a, b + (z > b) - (z < b))
                if len(out) > 1 and q == out[-2]: out.pop()
                else: out.append(q)
        seen, clean = {}, []
        for q in out:                                              # no loops
            if q in seen:
                for p in clean[seen[q] + 1:]: del seen[p]
                clean = clean[:seen[q] + 1]
            else: seen[q] = len(clean); clean.append(q)
        return clean

    def contour(self, d, a, b):
        cx, cz = self.s.x, self.s.z
        s, e = math.atan2(a[1] - cz, a[0] - cx), math.atan2(b[1] - cz, b[0] - cx)
        (ox, oz), (tx, tz) = self.side(0)
        w = 1 if ox * tz - oz * tx > 0 else -1
        span = ((e - s) * w) % (2 * math.pi)
        out = []
        for i in range(1, 60):
            t = s + w * span * i / 60
            lo, hi = 0.0, d * 2 + 40
            for _ in range(22):
                m = (lo + hi) / 2
                if self.rho(np.float64(cx + math.cos(t) * m), np.float64(cz + math.sin(t) * m)) < d: lo = m
                else: hi = m
            out.append((round(cx + math.cos(t) * lo), round(cz + math.sin(t) * lo)))
        return out

    def lay_road(self):
        """Roadway and rails. Over a cave or a hollow in the hill it is carried on stone."""
        c, r, a = self.c, self.r, self.c.arr
        self.road = road = np.zeros(self.D.shape, bool)
        for x, z in self.path:
            i, j = self.ix(x, z)
            y = self.F[i, j]
            s = np.s_[i - 2:i + 3, j - 2:j + 3]
            road[s] |= abs(self.F[s] - y) <= 1
        for i, j in np.argwhere(road).tolist():
            x, z, y, k = i + c.o[0], j + c.o[2], int(self.F[i, j]), 0
            while k < 70 and (k < 2 or self.g[i, j] < y - 1 - k or (x // 3 + z // 3) % 3 == 0) and (c.air(x, y - 1 - k, z) or is_fluid[c.get(x, y - 1 - k, z)] or is_plant[c.get(x, y - 1 - k, z)]):
                c.set(x, y - 1 - k, z, self.st.wall); k += 1
            c.set(x, y - 1, z, ROAD if not c.air(x, y - 2, z) else "cobblestone")
            c.box(x, y, z, x, y + 3, z, AIR)
        self.L[road] = self.F[road]
        P = [(x, int(self.F[self.ix(x, z)]), z) for x, z in self.path]
        gap = 0
        self.rails, straight = {}, []
        for i, (x, y, z) in enumerate(P):
            p, q = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
            d = [(o[0] - x, o[2] - z) for o in (p, q) if o != (x, y, z)]
            up = next((SHORT[(o[0] - x, o[2] - z)] for o in (p, q) if o[1] > y), None)
            if up: shape = "ascending_" + up
            elif len(d) == 1 or d[0][0] == -d[1][0] and d[0][1] == -d[1][1]: shape = "east_west" if d[0][0] else "north_south"
            else:
                v, h = next(SHORT[q_] for q_ in d if q_[1]), next(SHORT[q_] for q_ in d if q_[0])
                shape = f"{v}_{h}"
            self.rails[x, z] = y
            if gap: gap -= 1; continue
            if r.ch((1 - self.sound) * .06): gap = r.i(1, 4); continue      # washed out, or carried off
            c.set(x, y - 1, z, "cobblestone")
            if i % 9 == 3 and "_" in shape and shape.split("_")[0] in ("ascending", "east", "north") and shape not in ("north_east", "north_west"):
                c.set(x, y - 1, z, "redstone_block"); c.set(x, y, z, f"powered_rail[powered=true,shape={shape}]")
            else: c.set(x, y, z, f"rail[shape={shape}]")
            if shape in ("east_west", "north_south"): straight.append((x, y, z))
        for i in range(8, len(P), 13):                               # lamps on the outer edge of the way
            x, y, z = P[i]
            for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                a_, b_ = self.ix(x + dx, z + dz)
                if road[a_, b_] and self.F[a_, b_] == y and (x + dx, z + dz) not in self.rails and self.D[a_, b_] < self.D[self.ix(x, z)] - 1 and c.air(x + dx, y, z + dz):
                    c.set(x + dx, y, z + dz, f"{self.wood}_fence"); c.set(x + dx, y + 1, z + dz, "lantern" if r.ch(self.sound) else f"{self.wood}_fence"); break
        for x, y, z in r.shuffled(straight)[:r.i(3, 6)]: self.cart(x, y, z)
        self.info["track"] = len(P)

    def cart(self, x, y, z):
        r = self.r
        e = {"id": nbt.s("minecraft:minecart"), "Pos": nbt.lst(nbt.DOUBLE, [x + .5, y + .0625, z + .5]), "Rotation": nbt.lst(nbt.FLOAT, [0.0, 0.0]), "Motion": nbt.lst(nbt.DOUBLE, [0.0, 0.0, 0.0]),
             "UUID": (nbt.INTS, np.array([r.i(-2 ** 31, 2 ** 31 - 1) for _ in range(4)], ">i4")), "OnGround": nbt.b(1)}
        self.c.w.mobs.setdefault((x >> 4, z >> 4), []).append(e)

    # -- ore ------------------------------------------------------------------------------------
    def ore(self):
        """What the walls already show stays. A seam or two and some fair-sized veins are added to make it plain why they dug here."""
        c, r = self.c, self.r
        lo, hi = self.level(self.K) - 1 - c.o[1], self.T + 2 * H - c.o[1]
        a = c.arr[:, lo:hi]
        gone = np.pad(is_air[a] & (self.D <= self.R + 2 * W)[:, None, :], 1)
        face = gone[:-2, 1:-1, 1:-1] | gone[2:, 1:-1, 1:-1] | gone[1:-1, 1:-1, :-2] | gone[1:-1, 1:-1, 2:] | gone[1:-1, 2:, 1:-1]
        self.info["ore showing"] = int((face & is_ore[a]).sum())
        bare = face & is_rock[a] & ~self.road[:, None, :]
        Y = np.arange(lo, hi)[None, :, None] + c.o[1]
        skin = ndi.binary_dilation(bare) & is_rock[a]
        paint = lambda m, ore: a.__setitem__(m, np.where(np.isin(a[m], self.dark), B("deepslate_" + ore), B(ore)))
        self.dark = [B("deepslate"), B("tuff")]
        for ore, y, much in (("coal_ore", self.T - r.i(9, 15), .3), (r.pick(["copper_ore", "iron_ore"]), self.T - r.i(26, 36), .42)):
            t, s = r.f(0, 6.28), r.f(.04, .1)
            dip = y + ((self.X - self.s.x) * math.cos(t) + (self.Z - self.s.z) * math.sin(t)) * s + noise(r, self.D.shape, 14) * 1.5
            n = noise(r, self.D.shape, 12, 2)                       # short stretches, pinching out at either end
            thick = np.where(n > much, np.clip(.45 + (n - much) * 2, 0, 1), 0)
            paint(skin & (np.abs(Y - dip[:, None, :]) < thick[:, None, :]), ore)
        P = np.argwhere(bare)
        for n in range(r.i(150, 210)):
            x, y, z = P[r.i(0, len(P) - 1)].tolist()
            h = y + lo + c.o[1]
            kind = r.wpick({"coal_ore": 4, "copper_ore": 4, "iron_ore": 4, "emerald_ore": .1} if h > 40 else {"iron_ore": 4, "copper_ore": 2, "gold_ore": 2, "lapis_ore": 1.2, "redstone_ore": 1} if h > 14
                           else {"iron_ore": 2, "gold_ore": 2.5, "redstone_ore": 3, "lapis_ore": 1.2, "diamond_ore": .35})
            for _ in range(2 if kind in ("diamond_ore", "emerald_ore") else r.i(8, 22)):
                if 0 <= x < a.shape[0] and 0 <= y < a.shape[1] and 0 <= z < a.shape[2] and is_rock[a[x, y, z]] and skin[x, y, z]:
                    a[x, y, z] = B(("deepslate_" if a[x, y, z] in self.dark else "") + kind)
                x, y, z = x + r.i(-1, 1), y + r.i(-1, 1), z + r.i(-1, 1)

    # -- finding room ---------------------------------------------------------------------------
    def spot(self, k, e, clear=0, tries=400):
        """The middle of a level, empty square of bench k reaching e each way."""
        m = (self.L == self.level(k)) & ~self.road & ~self.busy & (self.D <= self.rim(k)) & (self.D > (self.rim(k + 1) if k < self.K else -1))
        m = ndi.binary_erosion(m, np.ones((2 * e + 1,) * 2))
        P = np.argwhere(m)
        if not len(P): return None
        i, j = P[self.r.i(0, len(P) - 1)].tolist()
        self.busy[i - e - clear:i + e + clear + 1, j - e - clear:j + e + clear + 1] = True
        return i + self.c.o[0], j + self.c.o[2]

    def legs(self, x, y, z, mat):
        """A post from y down to whatever is there."""
        c, n = self.c, 0
        while n < 90 and (c.air(x, y - n, z) or is_fluid[c.get(x, y - n, z)] or is_plant[c.get(x, y - n, z)]): c.set(x, y - n, z, mat); n += 1

    # -- the works --------------------------------------------------------------------------------
    def yard(self):
        c, r, ctx, st, R, T = self.c, self.r, self.ctx, self.st, self.R, self.T
        back = (self.s.rot + 2) % 4
        lots = [("office", 13, 9, 2, "gable", "library"), ("bunkhouse", 13, 9, r.i(1, 2), "gable", "home"), ("smelter", 11, 9, 1, "flat", "smith"), ("store", 9, 9, 1, "gable", "barracks")]
        for (name, w, d, fl, roof, theme), t in zip(r.shuffled(lots), (-28, -13, 13, 28)):
            p = building(ctx, st, w, d, fl, 5, roof, theme, r.f(.2, .5), 4, 6, False, .8, .5)
            q = p.rotated(back)
            x, z = self.at(0, R + 15, t)
            c.stamp(p, x - q.arr.shape[0] // 2, T, z - q.arr.shape[2] // 2, back)
            if name == "smelter":
                for s in (-3, 3):                                     # chimneys, and the heap they are fed from
                    x, z = self.at(0, R + 22, t + s)
                    top = T + r.i(14, 20)
                    c.box(x - 1, T - 2, z - 1, x + 1, top, z + 1, Mix("bricks*4 granite")); c.box(x, T + 1, z, x, top, z, AIR)
                    c.set(x, top - 1, z, f"campfire[lit={'true' if self.kept else 'false'},signal_fire=true]"); c.box(x - 1, top, z - 1, x + 1, top, z + 1, full(st.stair)); c.set(x, top, z, AIR)
        for t, k in ((-20, 2), (20, 3), (-6, 2), (7, 2)):             # heaps of ore waiting for the furnaces
            x, z = self.at(0, R + (20 if abs(t) > 10 else 18), t)
            rubble(c, x, T, z, k, SPOIL)
        x, z = self.at(0, R + 9, 4)
        ctx.lectern(c, x, T, z, self.out(0))
        for t in (-3, 3):
            x, z = self.at(0, R + DEEP - 3, t)
            c.box(x, T, z, x, T + 5, z, f"stripped_{self.wood}_log"); c.set(x, T + 6, z, "lantern")
        a, b = self.at(0, R + DEEP - 3, -4), self.at(0, R + DEEP - 3, 4)
        c.box(a[0], T + 5, a[1], b[0], T + 5, b[1], f"{self.wood}_slab[type=top]")
        for t in (-1, 1):                                             # buffers at the end of the line
            x, z = self.at(0, R + DEEP - 1, t)
            c.box(x, T, z, x, T + 1, z, f"stripped_{self.wood}_log")
        x, z = self.at(0, R + DEEP - 1, 0); c.box(x, T, z, x, T + 1, z, "hay_block")

    def fence(self):
        c, r = self.c, self.r
        m = (self.D > self.R) & (self.D <= self.R + 1.2) & (self.L == self.T) & ~self.road & ~self.busy
        for i, j in np.argwhere(m).tolist():
            x, z = i + c.o[0], j + c.o[2]
            if c.air(x, self.T, z) and not c.air(x, self.T - 1, z) and r.ch(self.sound + .1):
                c.set(x, self.T, z, f"{self.wood}_fence")
                if r.ch(.07 * self.sound): c.set(x, self.T + 1, z, "lantern")

    def scaffolds(self):
        """Up the faces, from each bench to the one above."""
        c, r, n = self.c, self.r, 0
        for k in range(1, self.K + 1):
            want = r.i(2, 4) if self.kept else r.i(1, 3)
            for _ in range(80):
                if not want: break
                s = r.i(0, 3)
                e = self.rim(k) + self.s.long[0 if self.side(s)[0][0] else 1] * .5
                t = r.i(-int(e * .7), int(e * .7))
                wide = r.i(2, 5)
                cells = []
                for d in range(wide):
                    u = next((u for u in range(int(self.rim(k)) + 2, int(self.rim(k)) - 5, -1) if self.L[self.ix(*self.at(s, u, t + d))] == self.level(k)), None)
                    if u is None: break
                    back = self.at(s, u + 1, t + d)
                    two = [self.at(s, u - q, t + d) for q in (0, 1)]
                    if self.L[self.ix(*back)] != self.level(k - 1) or c.air(back[0], self.level(k - 1) - 1, back[1]): break
                    if any(self.L[self.ix(*q)] != self.level(k) or q in self.rails or self.busy[self.ix(*q)] or c.air(q[0], self.level(k) - 1, q[1]) or not c.air(q[0], self.level(k), q[1]) for q in two): break
                    cells.append((two, back))
                if len(cells) < wide: continue
                want -= 1; n += 1
                for i, (two, (bx, bz)) in enumerate(cells):
                    for j, (x, z) in enumerate(two):
                        top = self.level(k - 1) - 1
                        if not self.kept and i and r.ch(.35): top -= r.i(1, 5)
                        c.box(x, self.level(k), z, x, top, z, "scaffolding[distance=0,bottom=false]")
                        self.busy[self.ix(x, z)] = True
                    if "fence" in STATES[c.get(bx, self.level(k - 1), bz)][0]: c.box(bx, self.level(k - 1), bz, bx, self.level(k - 1) + 1, bz, AIR)
        self.info["scaffolds"] = n

    def shovel(self):
        """The great steam shovel, still leaning into the wall it was digging."""
        c, r, ctx = self.c, self.r, self.ctx
        v = Vox(r, -6, 0, -8, 6, 25, 17)
        skin = "waxed_cut_copper" if self.kept else "waxed_weathered_cut_copper"
        dark, arm = "polished_blackstone", "waxed_exposed_cut_copper" if self.kept else "waxed_oxidized_cut_copper"
        for s in (-1, 1):                                             # crawler tracks
            v.box(s * 3, 0, -6, s * 5, 2, 5, "black_concrete"); v.box(s * 3, 0, -6, s * 5, 0, -6, AIR); v.box(s * 3, 0, 5, s * 5, 0, 5, AIR)
            for z in range(-4, 5, 3): v.set(s * 5, 1, z, "chiseled_polished_blackstone")
        v.box(-2, 1, -5, 2, 2, 4, dark); v.box(-5, 3, -7, 5, 3, 5, dark)
        v.box(-4, 4, -7, 4, 9, 2, skin); v.box(-3, 4, -6, 3, 8, 1, AIR); v.box(-4, 10, -7, 4, 10, 2, "cut_copper_slab" if self.kept else "waxed_weathered_cut_copper_slab")
        v.box(-4, 6, -5, -4, 7, 0, "iron_bars"); v.box(4, 6, -5, 4, 7, 0, "iron_bars")
        v.box(1, 4, 3, 4, 8, 5, "light_gray_stained_glass_pane"); v.box(2, 4, 2, 3, 6, 4, AIR); v.box(1, 9, 3, 4, 9, 5, skin); v.box(1, 3, 3, 5, 3, 5, dark)
        v.set(3, 4, 4, "lever[face=floor,facing=south]"); v.set(2, 4, 4, f"{self.wood}_stairs[facing=north]")
        for x in (-3, -2): v.box(x, 4, -6, x, 5, -6, "blast_furnace[facing=south]"); v.set(x, 6, -6, "hopper")
        v.box(-1, 4, -1, 1, 5, -1, "polished_basalt[axis=x]"); v.set(0, 5, -1, "grindstone[face=floor,facing=south]"); v.box(3, 4, -6, 3, 5, -5, "coal_block")
        v.box(-3, 10, -6, -2, 16, -5, dark); v.set(-3, 17, -6, f"campfire[lit={'true' if self.kept else 'false'}]"); v.set(-2, 17, -5, "iron_trapdoor[half=bottom]")
        v.box(0, 4, -7, 0, 5, -7, AIR); v.box(0, 1, -6, 0, 2, -6, dark); v.box(0, 0, -7, 0, 3, -7, dark); v.box(0, 0, -8, 0, 3, -8, "ladder[facing=north]")
        for x, f in ((-1, "west"), (1, "east")):                      # and a way up over either track
            v.box(x * 5, 0, -2, x * 5, 2, -2, dark); v.box(x * 6, 0, -2, x * 6, 3, -2, f"ladder[facing={f}]"); v.box(x * 4, 4, -2, x * 4, 5, -2, AIR)
        for x in (-1, 1): v.line((x, 8, 3), (x, 22, 11), arm)         # boom, dipper stick and bucket
        for k in range(3, 14, 3): v.box(-1, 8 + round(k), 3 + round(k * 8 / 14), 1, 8 + round(k), 3 + round(k * 8 / 14), arm)
        v.box(-1, 22, 11, 1, 23, 12, dark); v.line((0, 15, 7), (0, 5, 14), arm); v.line((0, 16, 7), (0, 6, 14), arm)
        v.box(-2, 2, 13, 2, 5, 16, dark); v.box(-1, 3, 14, 1, 5, 16, AIR); v.box(-1, 3, 14, 1, 3, 15, "gravel"); v.set(0, 4, 14, "iron_ore")
        for x in (-2, 0, 2): v.set(x, 1, 16, "pointed_dripstone[thickness=tip,vertical_direction=down]")
        for x in (-1, 1): v.box(x, 6, 12, x, 21, 12, "iron_chain[axis=y]"); v.set(x, 5, 12, dark)
        ctx.chest(v, 3, 4, 0, "west", "mine", 1)
        if not self.kept:
            for _ in range(9): v.set(r.pick([-4, 4]), r.i(5, 9), r.i(-6, 1), AIR)
        q = self.rim(self.K)
        x, z = self.at(self.face, max(-2, q - 20), -5)
        rot = {"south": 0, "west": 1, "north": 2, "east": 3}[self.out(self.face)]
        t = v.rotated(rot)
        # Turned about the middle of its tracks.
        ox, oz = {0: (-6, -8), 1: (-17, -6), 2: (-6, -17), 3: (-8, -6)}[rot]
        y = self.level(self.K)
        i, j = self.ix(x + ox, z + oz)
        s = np.s_[i:i + t.arr.shape[0], j:j + t.arr.shape[2]]
        for a in range(x + ox - 1, x + ox + t.arr.shape[0] + 1):       # firm ground to stand on, if there is a cave under it
            for b in range(z + oz - 1, z + oz + t.arr.shape[2] + 1):
                if self.L[self.ix(a, b)] <= y:
                    for h in range(y - 1, y - 13, -1):
                        if not (c.air(a, h, b) or is_fluid[c.get(a, h, b)] or is_plant[c.get(a, h, b)]): break
                        c.set(a, h, b, WASTE if h == y - 1 and not c.air(a, h - 1, b) else "cobbled_deepslate")
        c.stamp(v, x + ox, y, z + oz, rot, only=lambda a: is_air[a] | is_plant[a])
        self.busy[s] = True

    def conveyor(self):
        """A belt on trestles from the floor to the loading house on the rim."""
        c, r, ctx, st, R, T = self.c, self.r, self.ctx, self.st, self.R, self.T
        n, t = 2, 5
        y0, y1, u0, u1 = self.level(self.K) + 1, T + 9, 3, R + 5
        post = f"stripped_{self.wood}_log"
        gone = {k for k in range(3, 7) if r.ch((1 - self.sound) * .3)}      # bays that have come down
        last = None
        for u in range(u0, u1 + 1):
            y = round(y0 + (y1 - y0) * (u - u0) / (u1 - u0))
            bay = (u - u0) // 9
            for w in (-2, -1, 0, 1, 2):
                x, z = self.at(n, u, t + w)
                if bay in gone and (u - u0) % 9 not in (0, 8): continue
                b = f"{self.wood}_planks" if abs(w) == 2 else "black_concrete"
                c.box(x, min(y, (last or y) + 1), z, x, y, z, b)
                if abs(w) == 2 and r.ch(.9): c.set(x, y + 1, z, f"{self.wood}_fence")
                elif abs(w) < 2 and r.ch(.16): c.set(x, y + 1, z, r.pick(["gravel", "gravel", "cobblestone", "coal_ore", "iron_ore", "copper_ore"]))
            if (u - u0) % 9 == 0:
                for w in (-2, 2):
                    x, z = self.at(n, u, t + w)
                    if (x, z) in self.rails: x, z = self.at(n, u, t + w + 1)
                    self.legs(x, y - 1, z, post)
                for h in range(y - 6, self.L[self.ix(*self.at(n, u, t))] + 4, -7):
                    p, q = self.at(n, u, t - 1), self.at(n, u, t + 1); c.box(p[0], h, p[1], q[0], h, q[1], f"{self.wood}_slab[type=top]", only=lambda a: is_air[a])
            last = y
        self.info["belt"] = u1 - u0
        # The loading house.
        a, b = self.at(n, R + 4, t - 4), self.at(n, R + 12, t + 4)
        x0, x1, z0, z1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
        for x in (x0, (x0 + x1) // 2, x1):
            for z in (z0, z1): self.legs(x, T + 6, z, post)
        c.box(x0, T + 7, z0, x1, T + 7, z1, f"{self.wood}_planks"); c.shell(x0, T + 8, z0, x1, T + 13, z1, f"{self.wood}_planks"); c.box(x0 + 1, T + 8, z0 + 1, x1 - 1, T + 13, z1 - 1, AIR)
        for x in (x0, x1):
            for z in (z0, z1): c.box(x, T + 8, z, x, T + 14, z, post)
        for h, e in ((14, 1), (15, 0), (16, -1), (17, -2)): c.box(x0 - e, T + h, z0 - e, x1 + e, T + h, z1 + e, full(st.roof) if h < 17 else f"{st.roof}_slab[type=bottom]")
        for w in (-1, 0, 1): x, z = self.at(n, R + 4, t + w); c.box(x, T + 9, z, x, T + 11, z, AIR)
        for w in (-1, 0, 1):
            for u in (R + 5, R + 6, R + 7): x, z = self.at(n, u, t + w); c.set(x, T + 8, z, SPOIL)
        x, z = self.at(n, R + 11, t); lx, lz = self.at(n, R + 13, t); wx, wz = self.at(n, R + 12, t)
        ctx.chest(c, *self.at(n, R + 11, t - 3)[:1], T + 8, self.at(n, R + 11, t - 3)[1], self.into(n), "smith", 1)
        foot = min(int(self.L[self.ix(lx, lz)]), T + 8)
        c.box(wx, foot - 1, wz, wx, T + 7, wz, post); c.box(lx, foot, lz, lx, T + 7, lz, f"ladder[facing={self.out(n)}]"); c.box(wx, T + 8, wz, wx, T + 9, wz, AIR)
        for i in range(14):                                           # dug in: steps up through the bank to daylight
            x, z = self.at(n, R + 13 + i, t)
            if i and self.L[self.ix(x, z)] <= T + 7 + i: break
            c.box(x, T + 8 + i, z, x, T + 11 + i, z, AIR)
        for w in (-1, 1):
            x, z = self.at(n, R + 8, t + w); c.set(x, T + 6, z, "hopper")
        x, z = self.at(n, R + 8, t); rubble(c, x, int(self.L[self.ix(x, z)]), z, 3, SPOIL, 3)

    def crane(self):
        """A derrick on the rim, with its load still on the hook."""
        c, r, T, R = self.c, self.r, self.T, self.R
        n, post = 1, f"stripped_{self.wood}_log"
        for w in (-2, 2):
            for u in (R + 2, R + 6):
                x, z = self.at(n, u, w); self.legs(x, T + 10, z, post)
        a, b = self.at(n, R + 1, -3), self.at(n, R + 7, 3)
        c.box(a[0], T + 11, a[1], b[0], T + 11, b[1], f"{self.wood}_planks")
        for u in (R + 2, R + 6):
            for w in (-2, 2): x, z = self.at(n, u, w); c.box(x, T + 12, z, x, T + 17 if u < R + 4 else T + 14, z, post)
        for h in (5,):
            for (u, w), (u2, w2) in (((R + 2, -2), (R + 2, 2)), ((R + 6, -2), (R + 6, 2))):
                p, q = self.at(n, u, w), self.at(n, u2, w2); c.box(p[0], T + h, p[1], q[0], T + h, q[1], f"{self.wood}_slab[type=top]", only=lambda a: is_air[a])
        reach = r.i(14, 22)
        (sx, sz), (ex, ez) = self.at(n, R + 9, 0), self.at(n, R - reach, 0)
        c.box(sx, T + 18, sz, ex, T + 18, ez, post + ("[axis=x]" if sz == ez else "[axis=z]"))
        p, q = self.at(n, R + 2, -2), self.at(n, R + 2, 2); c.box(p[0], T + 17, p[1], q[0], T + 17, q[1], f"{self.wood}_planks")
        x, z = self.at(n, R + 8, 0); c.box(x - 1, T + 15, z - 1, x + 1, T + 17, z + 1, "polished_andesite")          # counterweight
        floor = int(self.L[self.ix(ex, ez)])
        drop = floor + r.i(5, 9)
        c.box(ex, drop + 2, ez, ex, T + 17, ez, "iron_chain[axis=y]")
        c.box(ex - 1, drop - 1, ez - 1, ex + 1, drop - 1, ez + 1, f"{self.wood}_planks"); c.set(ex, drop + 1, ez, post)
        for dx, dz in ((-1, 0), (1, 0), (0, 1), (0, 0)): c.set(ex + dx, drop, ez + dz, r.pick(["barrel[facing=up]", "coal_block", "cobblestone", "hay_block"]))
        x, z = self.at(n, R + 4, 0)
        c.set(x, T + 12, z, "grindstone[face=floor,facing=north]"); c.set(x, T + 12, z + 1, "lever[face=floor]")
        for k in range(T, T + 12): x, z = self.at(n, R + 7, 2); c.set(x, k, z, f"ladder[facing={self.out(n)}]")

    def rigs(self):
        """Drills on the benches, boxes of tools, and what fell from above."""
        c, r = self.c, self.r
        n = 0
        for k in r.shuffled(range(1, self.K + 1))[:r.i(4, 6)]:
            q = self.spot(k, 2, 1)
            if not q: continue
            (x, z), y, n = q, self.level(k), n + 1
            for dx in (-2, 2):
                for dz in (-2, 2):
                    c.box(x + dx, y, z + dz, x + dx, y + 2, z + dz, f"{self.wood}_fence"); c.box(x + dx // 2, y + 3, z + dz // 2, x + dx // 2, y + 5, z + dz // 2, f"{self.wood}_fence")
            c.box(x - 1, y + 3, z - 1, x + 1, y + 3, z + 1, f"{self.wood}_slab[type=top]", only=lambda a: is_air[a])
            c.box(x, y + 1, z, x, y + 7, z, "lightning_rod"); c.set(x, y, z, "pointed_dripstone[thickness=tip,vertical_direction=down]"); c.set(x, y - 1, z, "cobblestone")
            c.set(x, y + 6, z, "polished_blackstone"); c.set(x, y + 3, z, "piston[facing=down]")
            c.set(x + 1, y, z, "blast_furnace[facing=east]")
        self.info["rigs"] = n
        for _ in range(r.i(9, 15)):
            q = self.spot(r.i(1, self.K), 1)
            if not q: continue
            (x, z), y = q, int(self.L[self.ix(*q)])
            t = r.wpick({"heap": 5, "timber": 2, "barrels": 1.5, "powder": .5, "lamp": 2})
            if t == "heap": rubble(c, x, y, z, 2, SPOIL)
            elif t == "timber":
                c.box(x - 1, y, z - 1, x + 1, y, z + 1, f"{self.wood}_log[axis=x]"); c.box(x - 1, y + 1, z, x + 1, y + 1, z, f"{self.wood}_log[axis=x]")
            elif t == "barrels": c.set(x, y, z, "barrel[facing=up]"); c.set(x + 1, y, z, "crafting_table"); c.set(x, y, z + 1, "cauldron")
            elif t == "powder": c.set(x, y, z, "tnt"); c.set(x + 1, y, z, "tnt"); c.set(x, y, z + 1, "barrel[facing=up]")
            else: c.box(x, y, z, x, y + 2, z, f"{self.wood}_fence"); c.set(x, y + 3, z, "lantern")

    def sump(self):
        """The lowest corner is under water, with the pump that was meant to see to it."""
        c, r = self.c, self.r
        e = 4 if self.kept else 6
        q = self.spot(self.K, e, 0) or self.spot(self.K, 3, 0)
        if not q: return
        (x, z), y = q, self.level(self.K)
        c.cyl(x, z, e - 1, y - 5, y - 1, "stone", only=lambda a: is_air[a] | is_fluid[a] | (a == B("gravel")))
        for k in range(1, 4): c.cyl(x, z, e - 1 - k * .8, y - k, y - k, "water")
        i, o = "polished_blackstone", "waxed_cut_copper" if self.kept else "waxed_weathered_cut_copper"
        a = x + e
        c.box(a, y - 1, z - 1, a, y - 1, z + 1, i); c.box(a, y, z - 1, a, y + 2, z + 1, o); c.set(a, y + 1, z, "blast_furnace[facing=west]"); c.set(a, y + 3, z, "lightning_rod")
        c.line((a - 1, y + 1, z), (a - 2, y + 1, z), i); c.box(a - 2, y - 1, z, a - 2, y, z, i)

    def ledge(self, k):
        """The part of bench k one can walk to from the road: caves have opened in some of them and left pieces standing alone."""
        y = self.level(k)
        a = self.c.arr
        j = y - self.c.o[1]
        firm = (self.L == y) & ~is_air[a[:, j - 1]] & ~is_fluid[a[:, j - 1]] & ~is_plant[a[:, j - 1]]
        lab, n = ndi.label(firm)
        on = np.zeros(n + 1, bool)
        on[np.unique(lab[self.road & firm])] = True
        on[0] = False
        return on[lab]

    def drifts(self):
        """Where a vein went on into the hill, so did they."""
        c, r, ctx = self.c, self.r, self.ctx
        want, n = r.i(3, 5), 0
        ledge = {k: self.ledge(k) for k in range(1, self.K)}
        for _ in range(160):
            if n >= want: break
            k, s = r.i(1, self.K - 1), r.i(0, 3)
            if s == self.face and k > self.K - 4 or s == (k - 1) % 4: continue        # the ramp is there, or the last chamber
            y, t, deep = self.level(k), r.pick([-1, 1]) * r.i(6, 18), r.i(12, 18)
            u0 = int(self.rim(k)) - 1
            X = [self.at(s, u, t + w) for u in range(u0 + 3, u0 + deep + 5) for w in range(-4, 5)]
            mouth = [self.at(s, u0 - 1, t + w) for w in (-1, 0, 1)]
            if any(self.busy[self.ix(*q)] for q in X + mouth) or min(self.L[self.ix(*q)] for q in X) < y + 7 or not all(ledge[k][self.ix(*q)] for q in mouth): continue
            for q in X + mouth: self.busy[self.ix(*q)] = True
            n += 1
            (ox, oz), _ = self.side(s)
            ax = "x" if oz else "z"
            hall = lambda u, w, a, b, m, **kw: (lambda q: None if self.rails.get(q) == y else c.box(q[0], y + a, q[1], q[0], y + b, q[1], m, **kw))(self.at(s, u, t + w))
            loose = lambda a: is_air[a] | is_fluid[a] | is_plant[a]
            for u in range(u0 - 1, u0 + deep):
                room = u > u0 + deep - 6
                for w in range(-3, 4) if room else (-1, 0, 1):
                    hall(u, w, 0, 3 if room else 2, AIR); hall(u, w, -1, -1, "cobblestone", only=loose)
                if (u - u0) % 4 == 1 and not room:
                    for w in (-1, 1): hall(u, w, 0, 1, f"{self.wood}_fence")
                    for w in (-1, 0, 1): hall(u, w, 2, 2, f"{self.wood}_planks")
                elif r.ch(.12): hall(u, r.pick([-1, 1]), 2, 2, "cobweb")
                if not room and r.ch(self.sound): hall(u, 0, 0, 0, f"rail[shape={'east_west' if ox else 'north_south'}]")
                if (u - u0) % 8 == 2 and r.ch(self.sound): hall(u, 0, 1, 1, "lantern[hanging=true]")
            x, z = self.at(s, u0 + deep - 1, t); ctx.chest(c, x, y, z, self.into(s), "mine", 1)
            for _ in range(7):                                        # the vein itself, what is left of it
                w, u, h = r.pick([-4, 4]), u0 + deep - r.i(1, 5), r.i(0, 3)
                p = self.at(s, u, t + w)
                if is_rock[c.get(p[0], y + h, p[1])]: c.set(p[0], y + h, p[1], ("deepslate_" if c.get(p[0], y + h, p[1]) in self.dark else "") + r.pick(["iron_ore", "gold_ore", "copper_ore"]))
            if not self.kept or r.ch(.4): x, z = self.at(s, u0 + deep - 3, t + 2); ctx.spawner(c, x, y, z, "mine", .8)
        self.info["drifts"] = n

    def found(self):
        """Why the digging stopped."""
        c, r, ctx, n = self.c, self.r, self.ctx, self.face
        y, q, t = self.level(self.K), int(self.rim(self.K)), 7
        what = r.pick(["geode", "door", "bones"])
        x, z = self.at(n, q + 18, t)
        shell = {"geode": Mix("calcite*2 smooth_basalt"), "door": BLACK().wall, "bones": Mix("deepslate*3 tuff cobbled_deepslate")}[what]
        c.where((x - 12, y - 4, z - 12, x + 12, y + 13, z + 12), lambda X, Y, Z: ((X - x) / 11.5) ** 2 + ((Z - z) / 11.5) ** 2 + ((Y - y) / 12.5) ** 2 <= 1, shell)
        inner = lambda X, Y, Z: ((X - x) / 9.6) ** 2 + ((Z - z) / 9.6) ** 2 + ((Y - y) / 10.5) ** 2 <= 1
        if what == "geode":
            c.where((x - 11, y - 3, z - 11, x + 11, y + 12, z + 11), lambda X, Y, Z: ((X - x) / 10.6) ** 2 + ((Z - z) / 10.6) ** 2 + ((Y - y) / 11.5) ** 2 <= 1, Mix("amethyst_block*5 budding_amethyst*.2"))
        c.where((x - 10, y, z - 10, x + 10, y + 11, z + 10), inner, AIR)
        for u in range(q - 2, q + 11):                                 # the way in, broken rather than built
            for w in (-2, -1, 0, 1, 2):
                a, b = self.at(n, u, t + w)
                if self.rails.get((a, b)) == y: continue
                if u < q + 9: c.box(a, y - 1, b, a, y - 1, b, "cobbled_deepslate", only=lambda s: is_air[s] | is_fluid[s])
                if abs(w) < 2 or r.ch(.4): c.box(a, y, b, a, y + (3 if abs(w) < 2 else r.i(0, 2)), b, AIR)
        for u in range(q - 3, 0, -1):                                 # and a causeway back to firm floor, where a cavern has opened in front of it
            row = [self.at(n, u, t + w) for w in (-1, 0, 1)]
            gap = [k for k in row if self.rails.get(k) != y and (c.air(k[0], y - 1, k[1]) or is_fluid[c.get(k[0], y - 1, k[1])])]
            if not gap and u < q - 8: break
            for a, b in gap: c.set(a, y - 1, b, "cobbled_deepslate")
        face = self.into(n)
        P = [(i, j) for i in range(x - 9, x + 10) for j in range(z - 9, z + 10) if 4 < math.hypot(i - x, j - z) < 9 and c.air(i, y, j)]
        if what == "geode":
            for i, j in r.shuffled(P)[:34]: c.set(i, y, j, "amethyst_cluster[facing=up]" if r.ch(.7) else "amethyst_block")
            for _ in range(60):
                a, e = r.f(0, 6.28), r.f(.2, 1.3)
                p = [x + math.cos(a) * math.cos(e) * 8.6, y + math.sin(e) * 9.4, z + math.sin(a) * math.cos(e) * 8.6]
                i, h, j = map(round, p)
                while c.air(i, h, j) and h < y + 13: h += 1
                if h > y + 3 and c.air(i, h - 1, j) and "amethyst" in STATES[c.get(i, h, j)][0]: c.set(i, h - 1, j, "amethyst_cluster[facing=down]")
            c.box(x - 1, y, z - 1, x + 1, y, z + 1, "smooth_basalt")
            ctx.hoard(c, x, y + 1, z, face)
        elif what == "door":
            st = BLACK()
            c.cyl(x, z, 9, y - 1, y - 1, st.floor)
            for k in range(8):
                a = k * math.pi / 4 + math.pi / 8
                i, j = x + round(math.cos(a) * 7), z + round(math.sin(a) * 7)
                h = y
                while h < y + 12 and c.air(i, h, j): h += 1
                c.box(i, y, j, i, h, j, st.pillar); c.set(i, y, j, st.trim); c.set(i, y + 3, j, "crying_obsidian" if k % 2 else st.trim)
            c.cyl(x, z, 3, y, y, full(st.stair)); c.cyl(x, z, 2, y, y, st.trim)
            ctx.hoard(c, x, y + 1, z, face)
            for s in (-5, 5): i, j = self.at(n, q + 18, t + s); ctx.spawner(c, i, y, j, "deep", .9)
        else:
            for k in range(-3, 4):                                      # ribs of something, standing in a ring of rock
                rr = 7.5 - abs(k) * .7
                for a in range(0, 181, 6):
                    p, h = self.at(n, q + 18 + k * 2.4, t + math.cos(math.radians(a)) * rr), y + round(math.sin(math.radians(a)) * rr)
                    if abs(k) < 3 or a < 60 or a > 120: c.set(p[0], h, p[1], "bone_block")
                p = self.at(n, q + 18 + k * 2.4, t); c.set(p[0], y + round(rr), p[1], "bone_block")
            c.where((x - 9, y - 1, z - 9, x + 9, y - 1, z + 9), lambda X, Y, Z: (X - x) ** 2 + (Z - z) ** 2 < 82, Mix("sculk*3 deepslate*2 soul_soil"))
            for i, j in r.shuffled(P)[:6]: skull(c, i, y, j) if c.air(i, y, j) else None
            ctx.hoard(c, x, y, z, face); i, j = self.at(n, q + 24, t); ctx.spawner(c, i, y, j, "crypt", 1)
        self.info["found"] = what
        ctx.secret = "dug"

    def forgotten(self):
        """What happens to a hole that nobody looks after: slips, saplings and moss."""
        c, r = self.c, self.r
        if r.wear < .9: return
        for _ in range(r.i(7, 12)):
            k = r.i(1, self.K)
            q = self.spot(k, 1)
            if q: rubble(c, q[0], self.level(k), q[1], 3, WASTE, 4)
        m = np.argwhere((self.D <= self.R) & (noise(r, self.D.shape, 11, 2) > .25) & ~self.busy)
        dry = any(k in self.s.biome for k in ("desert", "badlands"))
        for i, j in m[r.g.random(len(m)) < .35].tolist():
            x, z, y = i + c.o[0], j + c.o[2], int(self.L[i, j])
            if (x, z) in self.rails or not c.air(x, y, z) or c.air(x, y - 1, z) or is_ore[c.get(x, y - 1, z)] or is_fluid[c.get(x, y - 1, z)]: continue
            if dry: c.set(x, y, z, "dead_bush") if r.ch(.2) and "dirt" in STATES[c.get(x, y - 1, z)][0] else None
            elif y > self.T - 5 * H: c.set(x, y - 1, z, "moss_block" if r.ch(.4) else "grass_block"); c.set(x, y, z, r.pick(["short_grass", "fern", "moss_carpet"])) if r.ch(.6) else None


    def bulkheads(self):
        """Where the digging broke into a flooded cave they walled it off: masonry in a frame of dressed stone. Dry caves stay open."""
        c, r, a = self.c, self.r, self.c.arr
        def beside(m, up=True):
            n = np.zeros_like(m)
            n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, :, 1:] |= m[:, :, :-1]; n[:, :, :-1] |= m[:, :, 1:]
            if up: n[:, 1:] |= m[:, :-1]
            return n
        dug = is_air[a] & (a != c.orig)
        wall = is_fluid[a] & (a == c.orig) & beside(dug)
        lab, n = ndi.label(wall, np.ones((3, 3, 3)))
        big = np.bincount(lab.ravel(), minlength=n + 1) >= 3                # a mere trickle is stopped with plain stone
        big[0] = False
        wall = big[lab]
        frame = ndi.binary_dilation(wall, np.ones((3, 3, 3))) & ~wall & is_rock[a] & beside(is_air[a], False)
        brick = Mix("stone_bricks*7 cracked_stone_bricks") if self.kept else Mix("stone_bricks*3 mossy_stone_bricks*2 cracked_stone_bricks*2")
        a[frame] = B("polished_andesite")
        a[wall] = brick.sample(r, int(wall.sum()))
        self.info["bulkheads"] = int(big.sum())

    def loose(self):
        """Lumps of hill that the digging cut free of everything else come down."""
        c = self.c
        a = c.arr
        solid = ~(is_air[a] | is_plant[a] | is_fluid[a] | is_leaf[a])
        lab, n = ndi.label(solid, np.ones((3, 3, 3)))
        size = np.bincount(lab.ravel(), minlength=n + 1)
        cut = np.unique(lab[(a != c.orig) | ndi.binary_dilation(is_air[a] & ~is_air[c.orig])])      # only what was touched
        go = np.zeros(n + 1, bool)
        go[cut] = True
        go[0] = False
        go &= size < 2500
        a[go[lab]] = AIR
        for k in [k for k in c.be if c.get(*k) == AIR]: del c.be[k]


def build(world, ctx, site):
    m = Mine(world, ctx, site)
    m.dig(); m.ore()
    m.yard(); m.fence()
    m.shovel(); m.found(); m.conveyor(); m.crane()
    m.drifts(); m.sump(); m.rigs(); m.scaffolds(); m.forgotten(); m.loose(); m.bulkheads()
    m.info.update(weather(m.c, ctx, np.where(m.pad, m.T - 1, m.g), m.pad))
    x, z = m.at(0, m.R + 7, 0)
    site.entrance = site.home = (x, m.T, z)
    m.info.update(benches=m.K, floor=m.level(m.K), across=2 * (m.R + max(site.long)))
    return m.c.commit(), m.info
