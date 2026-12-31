"""Caves cut by hand into mountainsides: one snug room for a hermit, or a whole warren on several levels."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_ground
from ..voxel import Mix, noise
from .hermit import FLOWERS, wood_for
from .local import Local

SIZE = {"small": (24, (1, 2)), "medium": (34, (3, 6)), "large": (46, (8, 14))}      # half width of the window, rooms
ROLES = {                                        # who lived there: the first room, then what the others were for
    "hermit": ("home", ["store", "garden", "pool", "study", "work"]),
    "monks": ("chapel", ["cells", "cells", "study", "ossuary", "pool", "table", "store"]),
    "smugglers": ("camp", ["stash", "stash", "cells", "store", "table", "work"]),
    "miners": ("camp", ["dig", "dig", "store", "work", "cells"]),
    "clan": ("hearth", ["cells", "cells", "store", "garden", "work", "pool", "table", "painted"]),
    "lost": ("camp", ["den", "ossuary", "store", "cells", "dig"]),
}
DRY = Mix("cobblestone*4 stone*2 andesite mossy_cobblestone")
FLOOR = Mix("stone*4 andesite*2 cobblestone gravel*.5 coarse_dirt")


class Room:
    def __init__(self, x, y, z, rx, rz, h, role):
        self.x, self.y, self.z, self.rx, self.rz, self.h, self.role = x, y, z, rx, rz, h, role


def line_columns(a, b, w):
    """Columns within *w* of the line a-b, with how far along it each one lies (0..1)."""
    dx, dz = b[0] - a[0], b[2] - a[2]
    L2 = dx * dx + dz * dz
    k = int(w) + 2
    for x in range(min(a[0], b[0]) - k, max(a[0], b[0]) + k + 1):
        for z in range(min(a[2], b[2]) - k, max(a[2], b[2]) + k + 1):
            t = min(1, max(0, ((x - a[0]) * dx + (z - a[2]) * dz) / L2))
            if math.hypot(x - a[0] - t * dx, z - a[2] - t * dz) <= w: yield x, z, t


class Cave:
    def __init__(self, v, ctx, site):
        self.v, self.ctx, self.r, self.site = v, ctx, ctx.rng, site
        self.rooms, self.ways, self.trail, self.edge = [], [], [], v.M - 5

    # -- laying it out ----------------------------------------------------
    def mouth(self):
        """Where along the centre line the ground rises fastest behind a spot one can stand on."""
        v = self.v
        def score(z):
            y = v.ground_at(0, z)
            return min(14, int(v.heights(-3, z - 10, 3, z - 5).min()) - y) - .7 * abs(v.ground_at(0, z + 4) - y) - 6 * (v.get(0, y + 1, z) == B("water"))
        z = max(range(-11, 12), key=score)
        return z, v.ground_at(0, z) + 1

    def covered(self, q):
        if max(abs(q.x) + q.rx, abs(q.z) + q.rz) > self.edge or q.y < -48: return False
        return self.v.heights(q.x - q.rx - 1, q.z - q.rz - 1, q.x + q.rx + 1, q.z + q.rz + 1).min() >= q.y + q.h + 2

    def slope(self, a, b):
        """Feet height along a passage: level inside the rooms, climbing evenly between them."""
        L = math.hypot(b.x - a.x, b.z - a.z)
        lo, hi = (min(a.rx, a.rz) + 1) / L, 1 - (min(b.rx, b.rz) + 1) / L
        return lambda t: round((a.y + (b.y - a.y) * min(1, max(0, (t - lo) / max(.01, hi - lo)))) * 2) / 2

    def clear(self, q, parent):
        for o in self.rooms:
            flat = math.hypot((q.x - o.x) / (q.rx + o.rx + 3), (q.z - o.z) / (q.rz + o.rz + 3)) < 1
            if flat and q.y - 2 <= o.y + o.h + 1 and o.y - 2 <= q.y + q.h + 1: return None
        h, n = self.slope(parent, q), int(math.hypot(q.x - parent.x, q.z - parent.z))
        way = []
        for k in range(n + 1):
            t = k / n
            x, z, y = parent.x + (q.x - parent.x) * t, parent.z + (q.z - parent.z) * t, h(t)
            if self.v.ground_at(round(x), round(z)) < y + 5: return None
            for o in self.rooms:
                if o is not parent and math.hypot((x - o.x) / (o.rx + 3), (z - o.z) / (o.rz + 3)) < 1 and o.y - 5 < y < o.y + o.h + 3: return None
            if math.hypot(x - parent.x, z - parent.z) > max(parent.rx, parent.rz) + 1:
                if any(math.hypot(x - p[0], z - p[2]) < 4 and abs(y - p[1]) < 6 for p in self.trail): return None
                way.append((x, y, z))
        for x, y, z in self.trail:                            # nor may the room itself break into another passage
            if math.hypot((x - q.x) / (q.rx + 3), (z - q.z) / (q.rz + 3)) < 1 and q.y - 5 < y < q.y + q.h + 3: return None
        return way

    def grow(self, n, roles, drop):
        r = self.r
        for _ in range(n * 90):
            if len(self.rooms) >= n: break
            p = r.pick(self.rooms[-3:]) if r.ch(.6) else r.pick(self.rooms)
            rx, rz, h = r.i(3, 6), r.i(3, 6), r.i(4, 6)
            dy = r.pick([-1, 1]) * r.i(7, 9) if r.ch(drop) else 0
            a = r.f(0, 6.283) if r.ch(.5) else r.pick([0, math.pi]) + r.f(-.5, .5)          # often along the face, for the light
            gap = max(r.i(4, 7), 2 * abs(dy) + 2)
            q = p.rx + rx + gap
            x, z = p.x + round(math.cos(a) * q), p.z + round(math.sin(a) * q)
            t = Room(x, p.y + dy, z, rx, rz, h, r.pick(roles))
            if not self.covered(t): continue
            way = self.clear(t, p)
            if way is None: continue
            self.rooms.append(t); self.ways.append((p, t)); self.trail += way

    # -- cutting it out ---------------------------------------------------
    def carve(self):
        v, r = self.v, self.r
        shape = {}
        for q in self.rooms:
            n = noise(r, (2 * q.rx + 3, 2 * q.rz + 3), 4)
            X, Z = np.ogrid[-q.rx - 1:q.rx + 2, -q.rz - 1:q.rz + 2]
            rho = (abs(X) / (q.rx + .4)) ** 2.4 + (abs(Z) / (q.rz + .4)) ** 2.4 + n * .22
            shape[q] = rho
            v.line_with(q.x - q.rx - 1, q.y - 2, q.z - q.rz - 1, q.x + q.rx + 1, q.y + q.h + 1, q.z + q.rz + 1, DRY)
        for a, b in self.ways:
            h = self.slope(a, b)
            for x, z, t in line_columns((a.x, 0, a.z), (b.x, 0, b.z), 2.4):
                y = math.floor(h(t)); v.line_with(x, y - 2, z, x, y + 5, z, DRY)
        for q in self.rooms:
            rho = shape[q]
            for i, k in np.argwhere(rho <= 1):
                x, z = q.x - q.rx - 1 + int(i), q.z - q.rz - 1 + int(k)
                top = 2 + round((q.h - 3) * math.sqrt(max(0, 1 - float(rho[i, k])))) if q.h > 3 else 2
                v.box(x, q.y, z, x, q.y + top, z, AIR); v.set(x, q.y - 1, z, FLOOR)
        slab = B("cobblestone_slab[type=bottom]")
        for a, b in self.ways:
            h, w = self.slope(a, b), self.r.pick([.8, 1.3, 1.3])
            for x, z, t in line_columns((a.x, 0, a.z), (b.x, 0, b.z), w):
                s = h(t); y = math.floor(s)
                if s == a.y and self.within(a, x, z) or s == b.y and self.within(b, x, z): continue
                v.box(x, y, z, x, y + 2 + (s != y or self.r.ch(.3)), z, AIR); v.set(x, y - 1, z, FLOOR)
                if s != y: v.set(x, y, z, slab)

    def within(self, q, x, z):
        return self.v.air(x, q.y, z) and abs(x - q.x) <= q.rx - 1 and abs(z - q.z) <= q.rz - 1

    def spots(self, q):
        """Free floor cells along the walls, each with the direction it faces, clear of the passages."""
        v, out = self.v, []
        lanes = [(a, b) for a, b in self.ways + [(self.rooms[0], self.door)] if q in (a, b)]
        for x in range(q.x - q.rx - 1, q.x + q.rx + 2):
            for z in range(q.z - q.rz - 1, q.z + q.rz + 2):
                if not (v.air(x, q.y, z) and v.air(x, q.y + 1, z)) or v.air(x, q.y - 1, z): continue
                if any(self.off(a, b, x, z) < 2.1 for a, b in lanes): continue
                dx, dz = x - q.x, z - q.z
                for f, a, b in ((("west", 1, 0) if dx > 0 else ("east", -1, 0)), (("north", 0, 1) if dz > 0 else ("south", 0, -1))):
                    if not v.air(x + a, q.y, z + b): out.append((x, z, f)); break
        return self.r.shuffled(out)

    @staticmethod
    def off(a, b, x, z):
        dx, dz = b.x - a.x, b.z - a.z
        t = min(1, max(0, ((x - a.x) * dx + (z - a.z) * dz) / (dx * dx + dz * dz)))
        return math.hypot(x - a.x - t * dx, z - a.z - t * dz)

    def windows(self):
        """Peepholes and embrasures wherever a room lies close behind the face of the mountain."""
        v, r, n = self.v, self.r, 0
        for q in self.rooms:
            for dx, dz, e in ((1, 0, q.rx), (-1, 0, q.rx), (0, 1, q.rz), (0, -1, q.rz)):
                if q is self.rooms[0] and dz == 1: continue
                x, z = q.x + dx * (e - 1), q.z + dz * (e - 1)
                cut = []
                for _ in range(12):
                    if v.outdoors(x, q.y + 1, z) and v.outdoors(x, q.y + 2, z): break
                    cut.append((x, z)); x += dx; z += dz
                else: continue
                wide = r.pick([0, 1, 1])
                for k, (x, z) in enumerate(cut):
                    for w in range(-wide, wide + 1):
                        if k > 1: v.line_with(x + dz * w, q.y, z + dx * w, x + dz * w, q.y, z + dx * w, DRY)
                        v.box(x + dz * w, q.y + 1, z + dx * w, x + dz * w, q.y + 2, z + dx * w, AIR)
                n += 1
        return n

    # -- living in it -----------------------------------------------------
    def furnish(self, q, wood):
        v, r, ctx, y = self.v, self.r, self.ctx, q.y
        S = self.spots(q)
        col = r.pick(["red", "brown", "green", "blue", "gray", "yellow"])
        turn = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
        def put(b, n=1, p=1.0):
            for _ in range(n):
                if S and r.ch(p): x, z, f = S.pop(); v.set(x, y, z, b.replace("@", f))
        def bed():
            for k, (x, z, f) in enumerate(S):
                dx, dz = turn[f]
                if (x + dx, z + dz) != (q.x, q.z) and v.air(x + dx, y, z + dz) and not v.air(x + dx, y - 1, z + dz) and all(self.off(a, b, x + dx, z + dz) > 1.4 for a, b in self.ways + [(self.rooms[0], self.door)] if q in (a, b)):
                    back = {"north": "south", "south": "north", "east": "west", "west": "east"}[f]
                    v.set(x, y, z, f"{col}_bed[facing={back},part=head]"); v.set(x + dx, y, z + dz, f"{col}_bed[facing={back},part=foot]")
                    del S[k]; S[:] = [s for s in S if s[:2] != (x + dx, z + dz)]
                    return
        def chest(theme, p=1.0):
            if S and r.ch(p): x, z, f = S.pop(); ctx.chest(v, x, y, z, f, theme)
        def light(p=.8, kind="lantern"):
            if not r.ch(p): return
            top = next((k for k in range(y + 2, y + q.h + 3) if not v.air(q.x, k, q.z)), None)
            if top: v.set(q.x, top - 1, q.z, f"{kind}[hanging=true]")
        def pile(b, n):
            for _ in range(n):
                if S: x, z, _f = S.pop(); v.box(x, y, z, x, y + r.i(0, 1), z, b)
        k = q.role
        if k in ("home", "hearth", "camp"):
            v.set(q.x, y, q.z, "campfire[lit=%s]" % ("false" if self.who == "lost" else "true"))
            for a, b in ((2, 0), (0, 2), (-2, 0)):
                if v.air(q.x + a, y, q.z + b) and r.ch(.7) and all(self.off(m, n, q.x + a, q.z + b) > 1 for m, n in self.ways + [(self.rooms[0], self.door)] if q in (m, n)):
                    v.set(q.x + a, y, q.z + b, f"{wood}_log[axis={'z' if a else 'x'}]")
            for _ in range({"home": 1, "hearth": 2, "camp": 1}[k]): bed()
            if S and k != "camp" or S and r.ch(.5): x, z, f = S.pop(); ctx.larder(v, x, y, z, f)
            put("furnace[facing=@]"); put("crafting_table"); put("barrel[facing=up]", 2, .6)
            if k == "home" and S: x, z, f = S.pop(); ctx.lectern(v, x, y, z, f)
        elif k == "cells":
            light(.6)
            for _ in range(r.i(2, 3)): bed()
            put("barrel[facing=up]", 1, .5); chest("home", .22); put(f"potted_{r.pick(['fern', 'dandelion', 'red_mushroom'])}", 1, .5)
        elif k == "store":
            light(.5); put("barrel[facing=up]", r.i(2, 4)); put("hay_block", 2, .5); put(f"{wood}_planks", 1, .5); chest("home", .3)
        elif k == "garden":
            v.where((q.x - q.rx, y - 1, q.z - q.rz, q.x + q.rx, y - 1, q.z + q.rz), lambda X, Y, Z: ((X - q.x) / q.rx) ** 2 + ((Z - q.z) / q.rz) ** 2 < .8, Mix("moss_block*3 mycelium*2 rooted_dirt"), only=lambda a: is_ground[a])
            for _ in range(q.rx * q.rz):
                x, z = q.x + r.i(-q.rx, q.rx), q.z + r.i(-q.rz, q.rz)
                if v.air(x, y, z) and v.get(x, y - 1, z) in (B("moss_block"), B("mycelium")): v.set(x, y, z, r.pick(["red_mushroom", "brown_mushroom", "brown_mushroom", "fern", "moss_carpet"]))
            light(1, "soul_lantern")
        elif k == "pool":
            a, b = max(1, q.rx - 2), max(1, q.rz - 2)
            v.line_with(q.x - a - 1, y - 3, q.z - b - 1, q.x + a + 1, y - 2, q.z + b + 1, DRY)
            for x in range(q.x - a, q.x + a + 1):
                for z in range(q.z - b, q.z + b + 1):
                    if ((x - q.x) / (a + .4)) ** 2 + ((z - q.z) / (b + .4)) ** 2 <= 1: v.set(x, y - 1, z, "water")
            v.set(q.x, y - 2, q.z, "sea_lantern")
            put("candle[candles=2,lit=true]", 2, .7)
        elif k == "study":
            light(1)
            for _ in range(r.i(2, 4)):
                if S: x, z, f = S.pop(); v.box(x, y, z, x, y + 1, z, "bookshelf")
            if S: x, z, f = S.pop(); ctx.lectern(v, x, y, z, f)
            chest("library", .3); put("candle[candles=3,lit=true]", 2)
        elif k == "work":
            light(.7); put(r.pick(["smithing_table", "fletching_table", "loom[facing=@]", "stonecutter[facing=@]"])); put("crafting_table"); put("blast_furnace[facing=@]", 1, .4)
            put("grindstone[face=floor,facing=@]", 1, .5); put("barrel[facing=up]", 1, .6); chest("smith", .25)
        elif k == "table":
            light(1)
            for a in range(-1, 2):
                if v.air(q.x + a, y, q.z): v.set(q.x + a, y, q.z, f"{wood}_slab[type=top]")
            v.set(q.x, y + 1, q.z, "candle[candles=3,lit=true]"); put("barrel[facing=@]", 2); put(f"{wood}_stairs[facing=@]", 2)
        elif k == "chapel":
            x, z = q.x, q.z - q.rz + 1
            if self.v.air(x, y, z) and all(self.off(a, b, x, z) > 2 for a, b in self.ways if q in (a, b)):
                v.box(x - 1, y, z, x + 1, y, z, "chiseled_stone_bricks", only=lambda a: is_air[a])
                for s in (-1, 1): v.set(x + s, y + 1, z, "candle[candles=4,lit=true]") if v.get(x + s, y, z) == B("chiseled_stone_bricks") else None
                S[:] = [s for s in S if abs(s[0] - x) > 1 or s[1] != z]
            if S: x, z, f = S.pop(); ctx.lectern(v, x, y, z, f)
            light(1); put("candle[candles=2,lit=true]", 4); put("decorated_pot[facing=@]", 2)
        elif k == "ossuary":
            pile("bone_block", 4); put("skeleton_skull[rotation=%d]" % r.i(0, 15), 3); put("candle[candles=1,lit=true]", 2); chest("crypt", .35)
        elif k == "stash":
            put("barrel[facing=up]", r.i(2, 4)); chest("common", .7); put("cobweb", 1, .4); light(.4)
        elif k == "dig":
            face = [(x, z, f) for x, z, f in S]
            for x, z, f in face[:9]:
                dx, dz = turn[f]
                v.set(x - dx, y + r.i(0, 2), z - dz, r.wpick({"coal_ore": 4, "copper_ore": 4, "iron_ore": 4, "gold_ore": 1.5, "lapis_ore": 1, "emerald_ore": .5, "diamond_ore": .25}))
            put("gravel", 3, .6); put("cobblestone", 3, .6); chest("mine", .4); light(.4)
        elif k == "painted":
            for x, z, f in S[: len(S) * 2 // 3]:
                dx, dz = turn[f]
                for h in (1, 2):
                    if r.ch(.6) and is_ground[v.get(x - dx, y + h, z - dz)]: v.set(x - dx, y + h, z - dz, r.pick(["red_terracotta", "orange_terracotta", "white_terracotta", "brown_terracotta"]))
            v.set(q.x, y, q.z, "campfire[lit=true]"); put("decorated_pot[facing=@]", 3)
        elif k == "den":
            ctx.spawner(v, q.x, y, q.z, "mine"); put("cobweb", 5); chest("common", .9); put("bone_block", 2)
        if self.who == "lost": put("cobweb", 3, .7)

    def front(self, z, F, wood):
        """A doorway fit for whoever lived behind it, and a ledge to stand on."""
        v, r, who = self.v, self.r, self.who
        for x in range(-2, 3):
            for k in range(1, 4):
                g = v.ground_at(x, z + k)
                if g < F - 1 - 6 // k: continue
                if g < F - 1: v.box(x, g, z + k, x, F - 1, z + k, DRY)
                v.box(x, F, z + k, x, F + 3, z + k, AIR)
                if g >= F - 1: v.set(x, F - 1, z + k, Mix("coarse_dirt*2 gravel cobblestone"))
        # Where the ledge ends in a drop, a ladder goes down its face.
        k = next((k for k in range(1, 4) if v.air(0, F - 1, z + k)), 4)
        g = v.ground_at(0, z + k)
        if 2 < F - 1 - g < 30:
            v.line_with(0, g, z + k - 1, 0, F - 1, z + k - 1, DRY)
            for y in range(g + 1, F): v.set(0, y, z + k, "ladder[facing=south]")
            v.box(0, F, z + k, 0, F + 2, z + k, AIR)
        v.box(-2, F - 1, z - 1, 2, F + 4, z, DRY)
        v.box(-1, F, z - 1, 1, F + 2, z, AIR); v.box(-1, F - 1, z - 1, 1, F - 1, z, FLOOR)
        if who in ("hermit", "clan", "miners", "smugglers"):
            for s in (-2, 2): v.box(s, F, z, s, F + 2, z, f"{wood}_log")
            v.box(-2, F + 3, z, 2, F + 3, z, f"{wood}_log[axis=x]")
        else:
            for s in (-2, 2): v.box(s, F, z, s, F + 2, z, "stone_bricks")
            v.box(-2, F + 3, z, 2, F + 3, z, "chiseled_stone_bricks" if who == "monks" else "cracked_stone_bricks")
        if who == "hermit":
            v.box(-1, F, z - 1, 1, F + 2, z - 1, f"{wood}_planks")
            v.set(0, F, z - 1, f"{wood}_door[facing=north,half=lower]"); v.set(0, F + 1, z - 1, f"{wood}_door[facing=north,half=upper]")
        elif who == "smugglers":                               # hung with greenery, to be walked past
            for x in (-1, 0, 1):
                for k in range(r.i(0, 2)): v.set(x, F + 2 - k, z + 1, "vine[north=true]") if k == 0 and not v.air(x, F + 3, z) else None
        if who != "smugglers" and who != "lost": v.set(-2 if r.ch(.5) else 2, F, z + 1, "lantern")
        if who in ("hermit", "clan"):
            for _ in range(8):
                x, k = r.i(-7, 7), r.i(3, 9)
                g = v.ground_at(x, z + k)
                if v.get(x, g, z + k) == B("grass_block") and v.air(x, g + 1, z + k): v.set(x, g + 1, z + k, r.pick(FLOWERS))


def build(world, ctx, site):
    r = ctx.rng
    v = Local(world, r, site, SIZE[site.size][0])
    q = Cave(v, ctx, site)
    q.who = "hermit" if "'s " in site.name else r.pick(["monks", "smugglers", "miners", "clan", "lost"] if site.size != "large" else ["monks", "smugglers", "miners", "clan", "clan"])
    first, roles = ROLES[q.who]
    wood = wood_for(r, site.biome)
    z, F = q.mouth()
    rx, rz = (r.i(4, 5), r.i(4, 5)) if site.size == "small" else (r.i(5, 6), r.i(5, 6))
    home = Room(0, F, z - rz - 4, rx, rz, r.i(4, 5) + (site.size == "large"), first)
    q.rooms.append(home)
    q.door = Room(0, F, z + 1, 1, 1, 3, "")
    q.trail += [(0, F, k) for k in range(z - 3, z + 3)]
    n = r.i(*SIZE[site.size][1])
    q.grow(n, roles, {"small": 0, "medium": .25, "large": .5}[site.size])
    q.carve()
    for x, k, _ in line_columns((0, 0, z), (0, 0, home.z), 1.3):
        if not q.within(home, x, k):
            v.line_with(x - 1, F - 1, k, x + 1, F + 3, k, DRY)
    for x, k, _ in line_columns((0, 0, z), (0, 0, home.z), 1.3):
        if not q.within(home, x, k): v.box(x, F, k, x, F + 2, k, AIR); v.set(x, F - 1, k, FLOOR)
    q.front(z, F, wood)
    holes = q.windows()
    # The room farthest in keeps the best of what they had.
    far = max(q.rooms, key=lambda o: math.dist((o.x, o.y * 2, o.z), (home.x, home.y * 2, home.z)))
    if len(q.rooms) > 3:
        S = q.spots(far)
        if S: x, k, f = S[0]; ctx.chest(v, x, far.y, k, f, "rich" if site.size == "large" else "common")
    for o in q.rooms: q.furnish(o, wood)
    x, k = v.world(0, z + 2)
    site.entrance, site.who = (x, F, k), q.who
    x, k = v.world(home.x, home.z)
    site.home = (x, F, k)
    levels = len({o.y for o in q.rooms})
    return v.finish(), dict(who=q.who, size=site.size, rooms=len(q.rooms), levels=levels, windows=holes)
