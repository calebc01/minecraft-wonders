"""A city cut into a mountain: gate and great hall at the foot, storeys of narrow passages and rooms up through the rock with
windows on the cliffs, dungeons far below, and one spiral stair joining all of it to a tower on the peak."""
import math
import numpy as np
from .decay import breach, hollow, weather
from ..blocks import AIR, B, is_air, is_ground
from ..styles import DEEP, STONE, TUFF, WHITE
from ..voxel import FACE, Mix, Vox, arch, helix, landing, noise, overgrow, rubble, ruin
from .eyrie import level, terrace
from .local import Local
from .parts import candles, full, furnish, gallery, lantern, maze, round_tower, sarcophagus, skull, stairwell, statue, vaulted

CELL, STOREY, SIDE, BACK, WELL = 12, 8, 54, 54, 4
STRAW = "hay_block"


def frame(site, front):
    """World box of a carved city whose gate lies *front* blocks out from the peak."""
    q = lambda x, z: {0: (x, z), 1: (-z, x), 2: (-x, -z), 3: (z, -x)}[site.rot]
    (a, b), (c, d) = q(-SIDE, -BACK), q(SIDE, front + 34)
    return site.x + min(a, c), site.z + min(b, d), site.x + max(a, c), site.z + max(b, d)


def bottom(F):
    """Floor of the lowest room under a gate at level F."""
    return max(-40, min(F - 74, 8))


class City:
    def __init__(self, v, ctx, site, st):
        self.v, self.ctx, self.r, self.site, self.st = v, ctx, ctx.rng, site, st
        self.F, self.gate = site.y, site.front
        self.hall = (13, min(13 + 44, self.gate - 8))                     # the great hall, from the stair to the gate
        self.storeys, self.shell = [], np.zeros(v.arr.shape, bool)

    # -- the grid of rooms ----------------------------------------------------
    def taken(self, x, z, y):
        """Does a room here run into the great hall or the gate?"""
        F, b = self.F, self.hall[1]
        return F - 9 < y < F + 21 and abs(x) < 21 and 7 < z < b + 8 or F - 9 < y < F + 28 and abs(x) < 25 and z > self.gate - 12

    def allowed(self, x, z, y):
        if math.hypot(x, z) > 50 or z > self.gate - 5 or self.taken(x, z, y): return False
        if self.v.guarded(x - 6, y - 3, z - 6, x + 6, y + 7, z + 6): return False
        g = self.v.heights(x - 5, z - 5, x + 5, z + 5)
        if y < self.F - 10: return g.min() > y + 9
        return (g >= y + 6).mean() > .42 and g.min() >= y - 7             # partly out of the slope is fine: it is walled there

    def storey(self, y, theme):
        """Pick the cells that exist on this level and join them into one network around the stair."""
        r, v = self.r, self.v
        ok = {}
        def can(n):
            if n not in ok: ok[n] = n == (0, 0) or (self.allowed(n[0] * CELL, n[1] * CELL, y) and r.ch(.9))
            return ok[n]
        def join(a, b):
            m = [(a[0] + (b[0] - a[0]) * t) * CELL for t in (.35, .5, .65)], [(a[1] + (b[1] - a[1]) * t) * CELL for t in (.35, .5, .65)]
            return all(v.ground_at(round(x), round(z)) >= y - 6 for x, z in zip(*m))
        seen, edge, links = {(0, 0)}, [(0, 0)], []
        while edge:
            a = edge[-1] if r.ch(.6) else r.pick(edge)
            opts = [n for n in ((a[0] + 1, a[1]), (a[0] - 1, a[1]), (a[0], a[1] + 1), (a[0], a[1] - 1)) if n not in seen and can(n) and join(a, n)]
            if not opts: edge.remove(a); continue
            n = r.pick(opts)
            seen.add(n); edge.append(n); links.append((a, n))
        for a in seen:
            for n in ((a[0] + 1, a[1]), (a[0], a[1] + 1)):
                if n in seen and (a, n) not in links and (n, a) not in links and r.ch(.2) and join(a, n): links.append((a, n))
        deg = {n: sum(n in e for e in links) for n in seen}
        rooms = {}
        for n in sorted(seen):
            if n == (0, 0) or (deg[n] > 1 and r.ch(.22)): continue
            rooms[n] = (r.i(3, 4), r.i(3, 4), r.i(4, 5))
        bays = [b for b in (self.bay(n, d, y) for n in sorted(seen) for d in FACE.values() if (n[0] + d[0], n[1] + d[1]) not in seen) if b] if theme != "prison" else []
        if len(seen) > 1: self.storeys.append(dict(y=y, theme=theme, links=links, rooms=rooms, seen=seen, bays=bays))
        return len(seen)

    def bay(self, n, d, y):
        """A lookout at the end of a passage, right behind the face of the mountain. (x, z, rx, rz, height, dx, dz, node x, node z)"""
        v, (dx, dz), (nx, nz) = self.v, d, (n[0] * CELL, n[1] * CELL)
        t = next((t for t in range(4, 24) if v.ground_at(nx + dx * t, nz + dz * t) < y + 2), None)
        if t is None or t < 12: return None                              # nearer than that, the room itself has windows
        x, z = nx + dx * (t - 3), nz + dz * (t - 3)
        if max(abs(x), abs(z)) > 50 or self.taken(x, z, y) or v.guarded(x - 5, y - 3, z - 5, x + 5, y + 7, z + 5) or v.heights(x - 3, z - 3, x + 3, z + 3).min() < y - 9: return None
        w, e = 3, 2
        return (x, z, e if dx else w, w if dx else e, self.r.i(3, 4), dx, dz, nx, nz)

    def spaces(self, s):
        """Every room of a storey: (x, z, rx, rz, height, directions a window may face)."""
        for n, (rx, rz, h) in s["rooms"].items():
            yield n[0] * CELL, n[1] * CELL, rx, rz, h, [d for d in FACE.values() if not any(n in q and (n[0] + d[0], n[1] + d[1]) in q for q in s["links"]) and not any(b[5:9] == (*d, n[0] * CELL, n[1] * CELL) for b in s["bays"])]
        for x, z, rx, rz, h, dx, dz, _, _ in s["bays"]: yield x, z, rx, rz, h, [(dx, dz), (dz, dx), (-dz, -dx)]

    def wide(self, a, b):
        return 1 if a[0] == b[0] == 0 or a[1] == b[1] == 0 else 0

    def wall_up(self, x0, y0, z0, x1, y1, z1):
        """Masonry wherever the box is not already rock, and piers under it down to the slope."""
        v, st = self.v, self.st
        o, M = v.o, v.M
        s = np.s_[max(x0, -M) + M:min(x1, M) + M + 1, y0 - o[1]:y1 - o[1] + 1, max(z0, -M) + M:min(z1, M) + M + 1]
        a = v.arr[s]
        m = ~is_ground[a] & ~self.shell[s]
        a[m] = st.wall.sample(self.r, int(m.sum()))
        Y = np.arange(y0, y1 + 1)[None, :, None]
        self.shell[s] |= m & (Y > v.g[s[0], s[2]][:, None, :])
        for x in range(max(x0, -M), min(x1, M) + 1):
            for z in range(max(z0, -M), min(z1, M) + 1):
                g = v.ground_at(x, z)
                if y0 - 12 < g < y0 - 1: v.box(x, g + 1, z, x, y0 - 1, z, st.wall)

    def shells(self):
        for s in self.storeys:
            y = s["y"]
            for b in s["bays"]:
                self.wall_up(min(b[0], b[7]) - 1, y - 1, min(b[1], b[8]) - 1, max(b[0], b[7]) + 1, y + 3, max(b[1], b[8]) + 1)
            for x, z, rx, rz, h, _ in self.spaces(s):
                self.wall_up(x - rx - 1, y - 1, z - rz - 1, x + rx + 1, y + h, z + rz + 1)
            for a, b in s["links"]:
                w = self.wide(a, b) + 1
                self.wall_up(min(a[0], b[0]) * CELL - w, y - 1, min(a[1], b[1]) * CELL - w, max(a[0], b[0]) * CELL + w, y + 3 + (w > 1), max(a[1], b[1]) * CELL + w)

    def crown(self):
        """Parapets along the tops of whatever stands out of the slope, then weather and time."""
        v, st, r = self.v, self.st, self.r
        a, sh = v.arr, self.shell
        top = np.zeros_like(sh)
        top[:, :-1] = sh[:, :-1] & ~is_ground[a[:, 1:]]
        inner = np.ones_like(sh)
        for ax, d in ((0, 1), (0, -1), (2, 1), (2, -1)): inner &= np.roll(is_ground[a], d, ax)
        for x, y, z in np.argwhere(top & ~inner & sh):
            X, Y, Z = int(x) + v.o[0], int(y) + v.o[1], int(z) + v.o[2]
            v.set(X, Y, Z, st.trim)
            if (X + Z) % 3: v.set(X, Y + 1, Z, st.wall); v.set(X, Y + 2, Z, st.slab + "_slab")
        q = np.argwhere(sh)
        if not len(q): return
        lo, hi = q.min(0), q.max(0) + 1
        s = tuple(slice(p, e) for p, e in zip(lo, hi))
        n = noise(r, a[s].shape, 8, 2)
        floors = np.zeros(a.shape[1], bool)
        for t in self.storeys: floors[[t["y"] - 1 - v.o[1], t["y"] - 2 - v.o[1]]] = True
        m = sh[s] & (n > .62) & ~floors[s[1]][None, :, None]
        a[s][m] = AIR

    def cut(self):
        v, st, r = self.v, self.st, self.r
        for s in self.storeys:
            y, prison = s["y"], s["theme"] == "prison"
            for a, b in s["links"]:
                w = self.wide(a, b)
                x0, x1 = sorted((a[0] * CELL, b[0] * CELL)); z0, z1 = sorted((a[1] * CELL, b[1] * CELL))
                v.box(x0 - w, y - 1, z0 - w, x1 + w, y - 1, z1 + w, st.floor)
                v.box(x0 - w, y, z0 - w, x1 + w, y + 2, z1 + w, AIR)
                if w: v.box(x0 - (z1 > z0) * 0 - (x1 > x0), y + 3, z0 - (z1 > z0), x1 + (x1 > x0), y + 3, z1 + (z1 > z0), AIR)
            for b in s["bays"]:
                q = min(b[0], b[7]), min(b[1], b[8]), max(b[0], b[7]), max(b[1], b[8])
                v.box(q[0], y - 1, q[1], q[2], y - 1, q[3], st.floor); v.box(q[0], y, q[1], q[2], y + 2, q[3], AIR)
            for x, z, rx, rz, h, _ in self.spaces(s):
                if r.ch(.45) or prison:                                     # some rooms are dressed in cut stone, some left as they were hewn
                    v.box(x - rx - 1, y, z - rz - 1, x + rx + 1, y + h, z + rz + 1, st.wall, only=lambda q: is_ground[q])
                v.box(x - rx, y, z - rz, x + rx, y + h - 1, z + rz, AIR)
                v.box(x - rx, y - 1, z - rz, x + rx, y - 1, z + rz, st.floor)
                for sx in (-1, 1):
                    for sz in (-1, 1): v.box(x + sx * rx, y, z + sz * rz, x + sx * rx, y + h - 1, z + sz * rz, st.pillar)
            for b in s["bays"]: v.box(min(b[0], b[7]), y, min(b[1], b[8]), max(b[0], b[7]), y + 2, max(b[1], b[8]), AIR)
            for a, b in s["links"]:                                         # doorways again, through the dressed walls
                w = self.wide(a, b)
                x0, x1 = sorted((a[0] * CELL, b[0] * CELL)); z0, z1 = sorted((a[1] * CELL, b[1] * CELL))
                v.box(x0 - w * (x0 == x1), y, z0 - w * (z0 == z1), x1 + w * (x0 == x1), y + 2, z1 + w * (z0 == z1), AIR)
                if r.ch(.45):
                    x, z = (x0 + x1) // 2, (z0 + z1) // 2
                    if not v.air(x, y + 3 + w, z): v.set(x, y + 2 + w, z, f"{st.light}[hanging=true]")

    # -- light and air ----------------------------------------------------------
    def windows(self):
        """From each room, cut through to daylight, or to the great hall, wherever either is close."""
        v, st, r = self.v, self.st, self.r
        F, (h0, h1), n = self.F, self.hall, dict(windows=0, balconies=0)
        for s in self.storeys:
            y = s["y"]
            if s["theme"] == "prison": continue
            for X, Z, rx, rz, h, ways in self.spaces(s):
                for dx, dz in ways:
                    e = rx if dx else rz
                    x, z, cut, sky = X + dx * (e + 1), Z + dz * (e + 1), [], None
                    for _ in range(11):
                        if v.outdoors(x, y + 1, z) and v.outdoors(x, y + 2, z): sky = True; break
                        if abs(x) <= 12 and h0 <= z <= h1 and F <= y < F + 14: sky = False; break
                        if v.air(x, y + 1, z): break
                        cut.append((x, z)); x += dx; z += dz
                    if sky is None or not cut: continue
                    fx, fz = cut[-1]
                    if sky and len(cut) < 7 and v.ground_at(x + 2 * dx, z + 2 * dz) < y - 2 and r.ch(.35): self.balcony(cut, x, y, z, dx, dz); n["balconies"] += 1; continue
                    glass = r.pick([AIR, AIR, st.glass, "iron_bars"]) if sky else "iron_bars"
                    for o in ((-2, 0, 2) if r.ch(.6) else (0,)) if len(cut) < 4 else (-1, 0, 1):
                        if abs(o) > (rz if dx else rx) - 1: continue
                        for cx, cz in cut: v.box(cx + dz * o, y + 1, cz + dx * o, cx + dz * o, y + 2, cz + dx * o, AIR)
                        if glass != AIR and r.ch(.8): v.box(fx + dz * o, y + 1, fz + dx * o, fx + dz * o, y + 2, fz + dx * o, glass)
                        if sky:                                                 # a sill and a lintel standing out from the cliff
                            for yy, half in ((y, "top"), (y + 3, "bottom")):
                                if v.air(fx + dx + dz * o, yy, fz + dz + dx * o): v.set(fx + dx + dz * o, yy, fz + dz + dx * o, f"{st.slab}_slab[type={half}]")
                    n["windows"] += 1
        return n

    def balcony(self, cut, x, y, z, dx, dz):
        v, st = self.v, self.st
        for cx, cz in cut: v.box(cx, y, cz, cx, y + 2, cz, AIR); v.set(cx, y - 1, cz, st.floor)
        back = {(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}[(dx, dz)]
        for q in range(3):
            for w in range(-2, 3):
                X, Z = x + dx * q + dz * w, z + dz * q + dx * w
                v.box(X, y, Z, X, y + 2, Z, AIR); v.set(X, y - 1, Z, st.floor)
                if q < 2 and v.air(X, y - 2, Z) and abs(w) != 1: v.set(X, y - 2, Z, f"{st.stair}_stairs[facing={back},half=top]")
                if q == 2 or abs(w) == 2: v.set(X, y, Z, st.fence)

    # -- the great hall and the gate ------------------------------------------------
    def front(self):
        r, st, ctx, G = self.r, self.st, self.ctx, self.gate
        a, b = self.hall
        M = self.v.M
        v = Vox(r, -M, -8, -M, M, 48, M)
        # The face of the city.
        H = r.i(24, 28)
        v.box(-20, -8, G - 4, 20, H, G, st.wall); v.box(-10, H, G - 4, 10, H + 7, G, st.wall)
        for x, h in ((6, H + 9), (12, H + 3), (20, H - 2)):
            for s in (-1, 1):
                v.box(s * x - 1, -8, G + 1, s * x + 1, h, G + 2, st.pillar); v.box(s * x - 1, h + 1, G + 1, s * x + 1, h + 1, G + 2, st.trim)
                v.box(s * x - 1, -8, G + 3, s * x + 1, h // 2, G + 3, st.pillar)
        for y, w in ((11, 19), (H, 20), (H + 7, 10)):
            v.box(-w, y - 1, G + 1, w, y - 1, G + 1, f"{st.stair}_stairs[facing=north,half=top]", only=lambda q: q == 0)
        for x0, x1, y in ((-20, -11, H + 1), (11, 20, H + 1), (-10, 10, H + 8)):
            for x in range(x0, x1 + 1):
                v.set(x, y, G, full(st.stair))
                if x % 3: v.box(x, y + 1, G, x, y + 2, G, st.wall)
        # A wall walk behind the upper windows, with a stair up from beside the gate.
        v.box(-19, 12, G - 3, 19, 15, G - 1, AIR); v.box(-19, 11, G - 3, 19, 11, G - 1, st.floor)
        for x in range(-18, 19, 4): v.box(x, 13, G, x + 1, 15, G, AIR if r.ch(.7) else st.glass)
        ruin(v, r.f(.03, .13), 6, 12, 9)
        overgrow(v, r, .015, .03)
        s_ = statue(r, r.pick(["dwarf", "robed", "robed"]), "polished_deepslate" if st.dark else "stone_bricks", st.trim, "polished_tuff")
        for x in (-19, 7): v.stamp(s_, x, 0, G + 4)
        # The hall.
        nz = max(2, round((b - a) / 9))
        zb = [a + round(k * (b - a) / nz) for k in range(nz + 1)]
        ceil = vaulted(v, [-12, -6, 6, 12], zb, 0, 10, 6, st.wall, st.floor, full(st.stair), st.pillar, st.trim, 2, pr=1, glow=.5)
        for z in zb[:-1]:
            for x in (-9, 0, 9):
                q = z + (zb[1] - zb[0]) // 2
                if r.ch(.75): lantern(v, x, int(ceil(x, q)) + 1, q, 5, st.light)
        # The way in, under the wall walk, and tall lights over it.
        arch(v, "x", -2, 2, b + 1, G + 1, 0, 5, st.wall, 9, st.trim)
        v.box(-2, -2, b, 2, -1, G + 3, st.floor)
        for x in range(-2, 3): v.box(x, 6, G - 5, x, 8, G - 5, "iron_bars", only=lambda q: q == AIR)
        for x in (-8, -4, 4, 8): v.box(x, 4, b + 1, x, 9, G, AIR); v.box(x, 4, G - 1, x, 9, G - 1, st.glass); v.box(x, 3, b + 1, x, 3, G, st.wall)
        s = r.pick([-1, 1])                                                   # up to the wall walk
        v.box(s * 3, -1, G - 3, s * 18, 11, G - 1, st.wall, only=lambda q: q != AIR)
        for k in range(12):
            x = s * (4 + k)
            v.box(x, k, G - 2, x, k + 4, G - 2, AIR); v.set(x, k, G - 2, f"{st.stair}_stairs[facing={'east' if s > 0 else 'west'}]")
            v.set(x, k - 1, G - 2, st.wall)
        v.box(s * 3, 0, G - 2, s * 3, 3, G - 2, AIR); v.box(s * 16, 12, G - 2, s * 16, 14, G - 2, AIR)
        for q in (-15, 15): ctx.chest(v, q, 12, G - 3, "south", "barracks", .5)
        self.feast(v, a, b)
        # Behind the throne a cross passage leads round to the stair.
        v.box(-10, -2, 6, 10, 5, 12, st.wall, only=lambda q: q == 0)
        v.box(-9, 0, 8, 9, 3, 9, AIR); v.box(-9, -1, 8, 9, -1, 9, st.floor)
        for q in (-1, 1):
            v.box(q * 7, 0, 10, q * 9, 3, 12, AIR); v.box(q * 7, -1, 10, q * 9, -1, 12, st.floor)
        v.box(-1, 0, 5, 1, 3, 8, AIR); v.box(-1, -1, 5, 1, -1, 8, st.floor)
        self.v.stamp(v, -M, self.F, -M)

    def feast(self, v, a, b):
        r, st, ctx = self.r, self.st, self.ctx
        v.box(-4, 0, a, 4, 0, a + 5, full(st.stair)); v.box(-3, 1, a, 3, 1, a + 3, st.trim)
        for x in range(-4, 5): v.set(x, 0, a + 6, f"{st.stair}_stairs[facing=north]")
        for x in range(-3, 4): v.set(x, 1, a + 4, f"{st.stair}_stairs[facing=north]")
        v.set(0, 2, a + 1, f"{st.stair}_stairs[facing=north]"); v.box(-1, 2, a, 1, 5, a, st.pillar); v.box(0, 6, a, 0, 7, a, "gold_block" if r.ch(.3) else st.trim)
        for s in (-1, 1): v.set(s, 2, a + 1, full(st.stair)); candles(v, s * 3, 2, a)
        ctx.lectern(v, 2, 2, a + 3, "south")
        end = b - 6
        for s in (-1, 1):
            for z in range(a + 10, end):
                if r.ch(.85) and v.get(s * 3, 0, z) == AIR:
                    v.set(s * 3, 0, z, f"{st.wood}_slab[type=top]")
                    if r.ch(.2): candles(v, s * 3, 1, z)
                    elif r.ch(.06): v.set(s * 3, 1, z, "skeleton_skull[rotation=%d]" % r.i(0, 15))
                if r.ch(.6) and z % 9: v.set(s * 5, 0, z, f"{st.wood}_stairs[facing={'east' if s > 0 else 'west'}]") if v.get(s * 5, 0, z) == AIR else None
        for z in range(a + 12, end - 2, 7): v.box(0, 0, z, 0, 0, z + 1, "campfire[lit=%s]" % r.pick(["true", "false"]))
        col = r.pick(["red", "blue", "green", "purple", "black"])
        for s in (-1, 1):
            for z in range(a + 3, b - 1, 5): v.box(s * 12, 5, z, s * 12, 8, z, f"{col}_wool") if r.ch(.7) and v.get(s * 12, 5, z) == AIR else None
            ctx.chest(v, s * 11, 0, a + 1, "south", "common", .6)
        furnish(v, ctx, st, -12, a, 12, b, 0, 6, "hall", .35)
        if r.ch(.6): ctx.spawner(v, r.pick([-9, 9]), 0, b - 3, "hall")

    def forecourt(self):
        """A paved terrace at the gate, and a causeway from it to the natural ground."""
        v, st, G, F = self.v, self.st, self.gate, self.F
        for x in range(-22, 23):
            for z in range(G + 1, G + 17):
                if abs(x) + (z - G) > 34: continue
                g = v.ground_at(x, z)
                v.box(x, F, z, x, max(F + 26, g + 1), z, AIR)
                v.box(x, g - 2, z, x, F - 2, z, st.wall) if g < F - 1 else None
                v.set(x, F - 1, z, st.road)
                if (abs(x) == 22 or z == G + 16 or abs(x) + z - G == 34) and abs(x) > 3 and self.r.ch(.85): v.box(x, F, z, x, F + (x % 3 > 0), z, st.wall)
        y = F - 1
        for z in range(G + 17, v.M + 1):
            g = v.ground_at(0, z)
            if z > G + 18 and abs(g - y) <= 1: break
            y += (g > y) - (g < y) if z % 2 else 0
            v.box(-2, min(g, y) - 2, z, 2, y - 1, z, st.wall); v.box(-2, y, z, 2, y, z, st.road); v.box(-2, y + 1, z, 2, max(y + 5, g + 1), z, AIR)

    # -- below and above ---------------------------------------------------------------
    def prison(self, y, rooms, links):
        """Cells: bars across a corner of each room, and what was left behind them."""
        v, st, r, ctx = self.v, self.st, self.r, self.ctx
        for (i, k), (rx, rz, h) in rooms.items():
            x, z, s = i * CELL, k * CELL, r.pick([-1, 1])
            for t in (-1, 1):
                if any((i, k) in e and (i, k + t) in e for e in links): continue      # a passage leaves on this side
                q = z + t * 2                                               # two cells, either side of the way through
                v.box(x - rx, y, q, x + rx, y + h - 1, q, "iron_bars", only=lambda a: is_air[a])
                shut = r.ch(.3)
                if not shut: v.box(x + s * 2, y, q, x + s * 2, y + 1, q, AIR)
                a, b = z + t * rz, x + r.pick([-1, 1]) * (rx - 1)
                if v.air(b, y, a): r.pick([lambda: skull(v, b, y, a), lambda: v.set(b, y, a, STRAW), lambda: v.set(b, y, a, "bone_block[axis=x]"), lambda: v.set(b, y, a, "cauldron")])()
                if not shut and r.ch(.2) and v.air(x, y, a): ctx.chest(v, x, y, a, "north" if t > 0 else "south", "crypt")
            for _ in range(2): v.set(x + r.i(-rx, rx), y + h - 1, z + r.i(-rz, rz), r.pick(["cobweb", "iron_chain[axis=y]"]))
            if r.ch(.07): ctx.spawner(v, x + s * (rx - 1), y, z - 3, "crypt")

    def oubliette(self, y):
        """The round black room at the bottom of the stair, and the thing kept in it."""
        v, st, r, ctx = self.v, self.st, self.r, self.ctx
        v.cyl(0, 0, 17, y - 4, y + 10, st.wall); v.dome(0, y + 9, 0, 17, 5, st.wall, 1.5, AIR); v.cyl(0, 0, 15, y, y + 9, AIR)
        v.cyl(0, 0, 15, y - 1, y - 1, st.floor); v.cyl(0, 0, 13, y - 2, y - 1, "water", 9); v.cyl(0, 0, 13, y - 3, y - 3, "sea_lantern" if r.ch(.3) else "obsidian", 9)
        for dx, dz in FACE.values(): v.box(dx * 9 - abs(dz), y - 1, dz * 9 - abs(dx), dx * 14 + abs(dz), y - 1, dz * 14 + abs(dx), st.floor)
        for k in range(12):
            a = k * math.pi / 6 + math.pi / 12
            x, z = round(math.cos(a) * 14.4), round(math.sin(a) * 14.4)
            v.box(x, y, z, x, y + 8, z, st.pillar); v.set(x, y + 4, z, st.trim)
        x, z = 0, 14
        v.box(-1, y, z, 1, y, z, st.trim); ctx.hoard(v, 0, y + 1, z, "north")
        for s in (-1, 1): candles(v, s, y + 1, z)
        for (dx, dz), f in (((14, 0), "west"), ((-14, 0), "east"), ((0, -14), "south")):
            if r.ch(.7): sarcophagus(v, ctx, dx, y, dz, "x" if dz else "z", st.pillar, st.slab + "_slab", .6)
            else: ctx.chest(v, dx, y, dz, f, "crypt", .8)
        ctx.spawner(v, 11, y, 11, "crypt"); ctx.spawner(v, -11, y, -11, "hall", .6)

    def people(self):
        """What the rooms were for."""
        v, st, r, ctx = self.v, self.st, self.r, self.ctx
        lived = [s for s in self.storeys if s["theme"] != "prison"]
        total = sum(len(s["rooms"]) + len(s["bays"]) for s in lived) or 1
        p, books = min(.5, 26 / total), 0
        for s in lived:
            y = s["y"]
            for b in s["bays"]:
                x, z, rx, rz = b[:4]
                furnish(v, ctx, st, x - rx, z - rz, x + rx, z + rz, y, b[4], r.pick(["home", "home", "library", "barracks"]), p, (), .2)
            for (i, k), (rx, rz, h) in r.shuffled(s["rooms"].items()):
                x, z = i * CELL, k * CELL
                kind = r.wpick({"home": 6, "library": 1.2, "smith": 1.2, "barracks": 2, "hall": 1.2, "chapel": .8, "well": .7, "den": .25, "fallen": .7})
                lane = lambda a, b: any((i, k) in q for q in s["links"]) and (abs(a - x) < 2 or abs(b - z) < 2)
                if kind == "home":
                    col = r.pick(["red", "blue", "green", "brown", "gray", "white"])
                    for sx, sz in r.shuffled([(-1, -1), (1, -1), (-1, 1), (1, 1)])[:r.i(1, 2)]:
                        bx, bz = x + sx * (rx - 1), z + sz * rz
                        if rx > 2 and v.air(bx, y, bz) and v.air(bx, y, bz - sz) and not lane(bx, bz):
                            f = "south" if sz > 0 else "north"
                            v.set(bx, y, bz, f"{col}_bed[facing={f},part=head]"); v.set(bx, y, bz - sz, f"{col}_bed[facing={f},part=foot]")
                if kind in ("home", "library", "smith", "barracks", "hall"):
                    furnish(v, ctx, st, x - rx, z - rz, x + rx, z + rz, y, h, kind, p, (), .2)
                elif kind == "chapel":
                    sx = r.pick([-1, 1]); a, b = x + sx * (rx - 1), z - rz
                    if v.air(a, y, b): v.set(a, y, b, st.trim); candles(v, a, y + 1, b)
                    furnish(v, ctx, st, x - rx, z - rz, x + rx, z + rz, y, h, "crypt", p, (), .25)
                    if books < 4 and v.air(x - sx * (rx - 1), y, z + rz): ctx.lectern(v, x - sx * (rx - 1), y, z + rz, "north"); books += 1
                elif kind == "well":
                    for sx in (-1, 1):
                        a = x + sx * (rx - 1)
                        v.line_with(a - 1, y - 3, z + rz - 2, a + 1, y - 2, z + rz, st.wall); v.box(a, y - 1, z + rz - 1, a, y - 1, z + rz - 1, "water")
                    furnish(v, ctx, st, x - rx, z - rz, x + rx, z + rz, y, h, "home", p, (), .1)
                elif kind == "den":
                    ctx.spawner(v, x + 2, y, z + 2, "hall")
                    for _ in range(5): v.set(x + r.i(-rx, rx), y + h - 1, z + r.i(-rz, rz), "cobweb")
                    ctx.chest(v, x - rx + 1, y, z - rz, "south", "common", .9)
                else:                                                       # the roof has come down in one corner
                    rubble(v, x + r.pick([-1, 1]) * (rx - 1), y, z + r.pick([-1, 1]) * (rz - 1), 2, st.rubble, 2.5)
                if r.ch(.35) and v.air(x, y + h - 1, z) and not v.air(x, y + h, z): v.set(x, y + h - 1, z, f"{st.light}[hanging=true]")
        return total


def build(world, ctx, site):
    r = ctx.rng
    st = r.pick([STONE, STONE, WHITE, TUFF, DEEP])()
    G, F = site.front, site.y
    v = Local(world, r, site, max(SIDE, G + 34))
    q = City(v, ctx, site, st)
    X, Z = np.ogrid[-v.M:v.M + 1, -v.M:v.M + 1]
    D = np.hypot(X, Z)
    P = level(v.g[D < 13])                                                  # the terrace the tower stands on
    n, k = 0, 0
    while F + k * STOREY < P - 9 and k < 14:
        n += q.storey(F + k * STOREY, "city"); k += 1
    top = k
    y0 = bottom(F)                                           # the bottom of everything
    jail = [y for y in (F - 20, F - 28) if y > y0 + 26]
    for y in jail: q.storey(y, "prison")
    q.shells(); q.crown(); q.cut()
    q.forecourt(); q.front()
    for s in q.storeys:                                                     # side doors from the city into the hall
        if s["y"] != F: continue
        for (i, j), (rx, rz, h) in s["rooms"].items():
            z = j * CELL
            if abs(i) == 2 and q.hall[0] + 2 < z < q.hall[1] - 2:
                a, b = sorted((i * CELL - (1 if i > 0 else -1) * rx, (12 if i > 0 else -12)))
                v.line_with(a, F - 1, z - 1, b, F + 3, z + 1, st.wall); v.box(a, F, z, b, F + 2, z, AIR); v.box(a, F - 1, z, b, F - 1, z, st.floor)
    seen = q.windows()
    rooms = q.people()
    for s in q.storeys:
        if s["theme"] == "prison": q.prison(s["y"], s["rooms"], s["links"])
    # Under the cells lie the crypts, and under the crypts the pit.
    crypt = []
    if (jail[-1] if jail else F) - y0 > 30:
        y = (y0 + (jail[-1] if jail else F)) // 2 + 2
        maze(v, ctx, st, -33, -33, 7, 7, 11, y, "crypt", 1, lambda a, b: math.hypot(a, b) < 40 and not v.guarded(a - 7, y - 3, b - 7, a + 7, y + 7, b + 7) and v.heights(a - 6, b - 6, a + 6, b + 6).min() > y + 9, (3, 3))
        crypt.append(y)
    q.oubliette(y0)
    # The tower on the peak.
    terrace(v, v.g, D, 13, P, st, r, 0, 0)
    H = P + 1
    p = round_tower(ctx, st, 9, r.i(5, 7), 5, r.pick(["cone", "cone", "flat"]), r.f(.04, .2), 12, ("south",), .55, r.pick(["library", "barracks", "home"]))
    v.box(p.o[0], H, p.o[2], p.hi[0], H + 5, p.hi[2], AIR, only=lambda a: ~is_ground[a])
    v.stamp(p, p.o[0], H, p.o[2])
    ly = H + 5
    for x, z, f in ((4, 0, "west"), (-4, 0, "east"), (0, -4, "south")):
        if not v.air(x, ly - 1, z) and v.air(x, ly, z): ctx.lectern(v, x, ly, z, f); break
    # The stair last, so that nothing blocks it.
    for a, b in ((y0, H),):
        v.cyl(0, 0, WELL + 1, y0 + 14, H - 2, st.wall, WELL)
        v.cyl(0, 0, WELL, y0, H + 2, AIR); v.cyl(0, 0, 0, y0, H - 1, full(st.stair))
        ph = r.f()
        helix(v, 0, 0, 1, WELL, a, b, STOREY, full(st.slab), st.slab, "round", ph, 4, 1)
        landing(v, 0, 0, 1, WELL + 1, a, b, STOREY, ph, st.floor)
    for s in q.storeys: gallery(v, 0, 0, s["y"], WELL, st.wall)
    for y in crypt: gallery(v, 0, 0, y, WELL, st.wall)
    v.box(-1, F, 5, 1, F + 3, 8, AIR); v.box(-1, F - 1, 5, 1, F - 1, 8, st.floor)
    for y in range(y0 + 16, H - 3, 6):
        a = r.f(0, 6.283)
        x, z = round(math.cos(a) * (WELL + 1)), round(math.sin(a) * (WELL + 1))
        if not v.air(x, y, z): v.set(x, y, z, "shroomlight" if r.ch(.7) else "ochre_froglight")
    ctx.secret = "oubliette"
    if getattr(site, "lost", False):                                        # the mountain has begun to take it back
        out = [(x, s["y"], z, dx, dz) for s in q.storeys if s["theme"] != "prison" for x, z, _, _, _, ways in q.spaces(s) for dx, dz in ways]
        seen["breaches"] = breach(v, ctx, v.g, out, r.i(6, 10))
    seen.update(hollow(v, ctx, v.g))
    seen.update(weather(v, ctx, v.g, np.ones_like(v.g, bool)))
    x, z = v.world(0, G + 6)
    site.entrance = (x, F, z)
    x, z = v.world(5, sum(q.hall) // 2)
    site.home = (x, F, z)
    return v.finish(), dict(storeys=top, rooms=rooms, stair=H - y0, altitude=H, peak=[site.x, site.z], **seen)
