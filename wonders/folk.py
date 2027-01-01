"""Brings some of the ruins back to life: villagers who moved in, and illagers who took what they liked.

Runs once everything is built. It finds the heart of a place, walks it the way a villager would, and only then adds beds, work,
light and people, so nobody is ever put inside a wall or blocks the only way through.
"""
import re
from collections import deque
import numpy as np
from . import lore, nbt
from .loot import TABLES, beast
from .blocks import AIR, STATES, Table, is_air, is_fluid, is_full, is_leaf, is_plant
from .voxel import Rng
from .world import NSEC, YMIN, Canvas, WorldError

# kind: (chance of villagers, chance of illagers, how many, how far from the heart they live).
# Raiders hold all of a great place, not just its heart: (how far out they stand guard, how far below the heart, how far above).
HELD = {"city": (95, 24, 40), "carved": (62, 24, 44), "sky": (64, 24, 40), "castle": (54, 20, 40), "fortress": (48, 28, 40), "strip": (150, 80, 30), "nether": (76, 24, 40)}
# Kinds not listed are ruins and always empty: dwarf-holds, pits, pyramids, fallen cities, bones and small ruins. So is anywhere a star fell.
# What is left of a great civilization: most of it lies in ruins (planner.py), raiders squat in the better part of the rest, and here and there people keep a place up.
WHO = {"city": (.3, .65, (13, 20), 60), "carved": (.3, .65, (12, 18), 40), "sky": (0, 1, (12, 16), 56), "castle": (.25, .7, (7, 11), 32),
       "tree": (.92, 0, (3, 5), 22), "fortress": (.1, .85, (8, 12), 36), "strip": (.2, .5, (6, 10), 32), "eyrie": (.25, .65, (2, 4), 20),
       "lighthouse": (.92, 0, (1, 2), 12), "hut": (.86, .08, (1, 1), 9), "cave": (.88, .85, (2, 5), 26)}
WEAR = {"villagers": .1, "illagers": .62, None: 1.0}                          # how the place looks for it: tidy, shabby but standing, a ruin
GREAT = ("city", "carved", "sky", "castle", "tree", "fortress", "strip")
CAUSES = ("monsters", "unknown", "raiders", "wells")                             # annals.py tells these
RUINED = 1.3                                                                   # a city or castle that was struck, or simply lost
LASTING = ("carved", "sky", "tree", "lighthouse", "hut", "cave")                         # these never look ruined, so one that is empty needs a reason
WORK = {"farmer": "composter", "librarian": "lectern[facing=@]", "cleric": "brewing_stand", "armorer": "blast_furnace[facing=@]", "butcher": "smoker[facing=@]",
        "cartographer": "cartography_table", "fletcher": "fletching_table", "leatherworker": "cauldron", "mason": "stonecutter[facing=@]",
        "shepherd": "loom[facing=@]", "toolsmith": "smithing_table", "weaponsmith": "grindstone[face=floor,facing=@]"}
TITLE = {"farmer": ["the Gardener", "Mudboots", "of the Beans"], "librarian": ["the Archivist", "Inkthumb", "Who Reads Aloud"], "cleric": ["the Bell-Ringer", "the Hopeful", "Candlewright"],
         "armorer": ["Ironback", "the Dented"], "butcher": ["the Cheerful", "Two-Knives"], "cartographer": ["the Often Lost", "Mapmaker"], "fletcher": ["Goosequill", "the Steady"],
         "leatherworker": ["Oldboots", "the Tanner"], "mason": ["Who Mends Walls", "Chalkhand"], "shepherd": ["the Woolly", "of the Loom"], "toolsmith": ["Hammerhand", "the Handy"],
         "weaponsmith": ["the Sharp", "Sparks"], "nitwit": ["the Elder", "Who Stayed", "First Through the Gate", "the Storyteller"], "none": ["the Small", "Underfoot", "the Loud", "Scrapeknee"]}
FIRST = lore.FIRST_M + ("Ansel Brida Cuthbert Dorrit Emrys Fenna Godwin Hesper Ivo Junia Kester Lettice Merrick Nesta Odo Petra Quill Rosalind Silas Thea Ulric Verity "
                        "Wystan Yarrow Zelda Barnaby Clover Dunstan Etta Figg Greta Hob Ines Jory Kit Lark Mungo Nettle Oswin Pim Rafe Sorrel Tilda Wilf "
                        "Abel Agatha Alban Amity Aubrey Basil Beatrix Benedict Bertram Blythe Bram Briony Cador Cecily Cedric Conrad Cora Crispin Cyril Dahlia Delphine Digby Drusilla "
                        "Edith Eldred Elowen Enid Ephraim Esme Eustace Felix Flora Florian Frances Gideon Gilda Gwen Harriet Hawise Hector Hilda Horace Hugo Ida Imogen Ingram Isaac Jasper "
                        "Jemima Joan Jonas Judith Kendra Lambert Lavender Leander Linus Lucan Mabel Magnus Marigold Martha Matilda Maud Miles Millicent Mirabel Morwen Nell Nicolas Norbert "
                        "Olive Orson Oswald Otto Pansy Percival Perpetua Philippa Piers Poppy Prudence Quentin Ralph Reynard Roderick Roland Rosamund Rufus Sabina Saskia Sebald Sibyl Simeon "
                        "Stellan Swithin Tabitha Theobald Thomasin Timothy Tristan Ursula Valentine Violet Walter Warin Wendel Winifred Wynn Yvaine Zachary").split()
BOSS = ["Grask", "Vorrin", "Mother Sallow", "Captain Rusk", "Old Hollowcheek", "Skarn", "Lady Grey", "The Tallyman", "Bleak Tam", "Marrow", "Sergeant Nail", "The Widower", "Ulgar Half-Ear", "Pale Agnes"]
STORM = ["Queen of the Gale", "The Ninth Wind", "Stormcaller Ysh", "The Hollow Sky", "Mother Thunder", "Vael, Who Never Landed", "The Drowning Air", "Cirrus the Unkind"]
# What people with nothing much will swap: (cost, how many, goods, how many)
BARTER = [("rotten_flesh", 12, "bread", 3), ("bone", 8, "torch", 12), ("string", 8, "emerald", 1), ("emerald", 1, "pumpkin_pie", 4), ("coal", 6, "cooked_cod", 5), ("emerald", 2, "lantern", 3),
          ("emerald", 5, "saddle", 1), ("emerald", 3, "compass", 1), ("iron_ingot", 3, "emerald", 1), ("emerald", 1, "honey_bottle", 2), ("gunpowder", 5, "emerald", 1), ("emerald", 4, "spyglass", 1),
          ("spider_eye", 4, "emerald", 1), ("emerald", 1, "arrow", 12), ("emerald", 6, "name_tag", 1), ("clay_ball", 10, "emerald", 1), ("emerald", 2, "cooked_mutton", 6), ("emerald", 3, "ladder", 16)]

GLOW = {"torch": 14, "wall_torch": 14, "lantern": 15, "soul_lantern": 10, "soul_torch": 10, "soul_wall_torch": 10, "shroomlight": 15, "glowstone": 15, "sea_lantern": 15, "jack_o_lantern": 15,
        "lava": 15, "end_rod": 14, "fire": 15, "glow_lichen": 7, "magma_block": 3, "crying_obsidian": 10, "ochre_froglight": 15, "verdant_froglight": 15, "pearlescent_froglight": 15, "beacon": 15}


def _glow(i):
    n, p = STATES[i]
    p = dict(p)
    if n.endswith("campfire"): return (10 if n.startswith("soul") else 15) if p.get("lit") == "true" else 0
    if n.endswith("candle"): return 3 * int(p.get("candles", 1)) if p.get("lit") == "true" else 0
    return GLOW.get(n, 0)


_open = re.compile(r".*_(carpet|torch|button|pressure_plate|banner)|torch|rail|cobweb|(?!iron).*_door")
_solid_plant = re.compile(r"pumpkin|melon|cocoa|.*azalea|.*dripleaf.*|pointed_dripstone|cactus_flower")
glow = Table(_glow, np.int8)
free = Table(lambda i: bool(is_air.fn(i)) or bool(_open.fullmatch(STATES[i][0])) or (bool(is_plant.fn(i)) and not _solid_plant.fullmatch(STATES[i][0])))
opaque = Table(lambda i: bool(is_full.fn(i)) and not is_leaf.fn(i) and "glass" not in STATES[i][0] and not STATES[i][0].endswith("ice"))
floor = Table(lambda i: not free.fn(i) and not is_fluid.fn(i) and not is_leaf.fn(i)
              and not re.fullmatch(r".*_(wall|fence|fence_gate|pane|bars|door|head|skull)|.*campfire|cactus|magma_block|.*chest|lectern|bell|cauldron|hopper|composter|.*candle|.*lantern|flower_pot|potted_.*|.*chain|iron_bars|end_rod|lightning_rod|spawner|powder_snow", STATES[i][0]))
wild = Table(lambda i: bool(re.fullmatch(r"grass_block|dirt|coarse_dirt|rooted_dirt|podzol|mycelium|stone|andesite|diorite|granite|deepslate|tuff|calcite|(red_)?sand|gravel|clay|mud|moss_block|snow_block|snow|.*ice|.*terracotta|(red_)?sandstone", STATES[i][0])))
DIRS = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
BACK = {"north": "south", "south": "north", "west": "east", "east": "west"}


def spread(L, dark):
    """Block light, the way the game lets it fall off."""
    for _ in range(14):
        M = L.copy()
        M[1:] = np.maximum(M[1:], L[:-1] - 1); M[:-1] = np.maximum(M[:-1], L[1:] - 1)
        M[:, 1:] = np.maximum(M[:, 1:], L[:, :-1] - 1); M[:, :-1] = np.maximum(M[:, :-1], L[:, 1:] - 1)
        M[:, :, 1:] = np.maximum(M[:, :, 1:], L[:, :, :-1] - 1); M[:, :, :-1] = np.maximum(M[:, :, :-1], L[:, :, 1:] - 1)
        M[dark] = L[dark]
        if (M == L).all(): break
        L = M
    return L


class Quarter:
    """The lived-in part of a site. Coordinates are x, y, z indices into a box around its heart."""

    def __init__(self, world, ctx, site, home, R, least, down=9, up=26):
        self.w, self.ctx, self.site, self.r, self.R = world, ctx, site, ctx.rng, R
        hx, hy, hz = map(int, home)
        self.c = c = Canvas(world, ctx.rng, hx - R - 3, hz - R - 3, hx + R + 3, hz + R + 3)
        self.y0 = max(YMIN + 2, hy - down)
        self.A = c.arr[:, self.y0 - YMIN:min(hy + up, 318) - YMIN]             # a view: changes land in the canvas
        self.o = (c.o[0], self.y0, c.o[2])
        self.h = (hx - c.o[0], hy - self.y0, hz - c.o[2])
        X, Z = np.ogrid[:self.A.shape[0], :self.A.shape[2]]
        self.near = (np.hypot(X - self.h[0], Z - self.h[2]) <= R)[:, None, :]
        w = world
        p = w.prot[c.cr[0] - w.c0[0]:c.cr[2] - w.c0[0] + 1, c.cr[1] - w.c0[1]:c.cr[3] - w.c0[1] + 1]
        ks = np.clip((np.arange(self.A.shape[1]) + self.y0 - YMIN) // 16, 0, NSEC - 1)
        self.barred = p[:, :, ks].repeat(16, 0).repeat(16, 1).transpose(0, 2, 1)
        self.taken = set()
        self.stand()
        self.reach = {}
        start = sorted(np.argwhere(self.S & self.near).tolist(), key=lambda q: abs(q[0] - self.h[0]) + 2 * abs(q[1] - self.h[1]) + abs(q[2] - self.h[2]))
        for q in start[:400]:
            if tuple(q) in self.reach: continue
            got = self.walk(tuple(q))
            if len(got) > len(self.reach): self.reach = got
            if len(self.reach) >= least: break
        for x0, z0, x1, z1 in getattr(site, "quiet", ()):                       # nobody lives in a temple or a tomb
            self.taken |= {q for q in self.reach if x0 <= q[0] + self.o[0] <= x1 and z0 <= q[2] + self.o[2] <= z1}
        self.ok = len(self.reach) >= least

    def stand(self):
        A = self.A
        f, g = free[A], floor[A]
        S = np.zeros(A.shape, bool)
        S[:, 1:-1] = f[:, 1:-1] & f[:, 2:] & g[:, :-2]
        self.S = S & ~self.barred
        hard = ~f & ~is_leaf[A]
        self.roof = np.maximum.accumulate(hard[:, ::-1], axis=1)[:, ::-1]

    def walk(self, a):
        """Everywhere a villager can stroll to from here and back again, with the distance."""
        S, near, top = self.S, self.near[:, 0], self.A.shape[1] - 2
        seen, q = {a: 0}, deque([a])
        while q:
            x, y, z = p = q.popleft()
            for dx, dz in DIRS.values():
                i, k = x + dx, z + dz
                if not (0 < i < S.shape[0] - 1 and 0 < k < S.shape[2] - 1) or not near[i, k]: continue
                for j in (y, y + 1, y - 1):
                    if 0 < j < top and S[i, j, k] and (i, j, k) not in seen:
                        if j > y and not free[self.A[x, y + 2, z]] or j < y and not free[self.A[i, y + 1, k]]: continue
                        seen[(i, j, k)] = seen[p] + 1; q.append((i, j, k))
        return seen

    def name(self, x, y, z): return STATES[int(self.A[x, y, z])][0]
    def at(self, q): return tuple(int(a + b) for a, b in zip(q, self.o))
    def put(self, q, block, be=None): self.c.set(*self.at(q), block, be)

    def spare(self, Q):
        """Can these cells be filled without cutting anyone off? The open cells around them must still join up."""
        Q = set(Q)
        if any(q in self.taken or q not in self.reach for q in Q): return False
        y = next(iter(Q))[1]
        flat = {(q[0], q[2]) for q in Q}
        ring = set()
        for x, z in flat:
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    p = (x + a, z + b)
                    if p in flat: continue
                    for j in (y, y + 1):
                        if self.name(p[0], j, p[1]).endswith(("_door", "ladder")): return False
                    if any((p[0], j, p[1]) in self.reach and (p[0], j, p[1]) not in self.taken for j in (y, y - 1, y + 1)): ring.add(p)
        if not ring: return False
        seen, st = set(), [next(iter(ring))]
        while st:
            p = st.pop()
            if p in seen: continue
            seen.add(p); st += [n for n in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)) if n in ring]
        return seen == ring

    def fill(self, Q):
        for q in Q:
            self.taken.add(q); self.reach.pop(q, None)

    def wall(self, q, d):
        return bool(is_full[self.A[q[0] + d[0], q[1], q[2] + d[1]]])

    def cells(self, indoors=None, most=1e9, jitter=8):
        """Open cells, nearest the heart first with some disorder."""
        L = [(d + self.r.f(0, jitter), q) for q, d in sorted(self.reach.items()) if d < most and (indoors is None or bool(self.roof[q[0], q[1] + 2, q[2]]) == indoors)]
        return [q for _, q in sorted(L)]

    def beds(self, n):
        """Beds in sheltered corners; returns how many people can sleep here, counting beds that were left behind."""
        have = sum(1 for x, y, z in np.argwhere(Table(lambda i: STATES[i][0].endswith("_bed") and ("part", "head") in STATES[i][1])[self.A] & self.near).tolist()
                   if any((x + a, y + e, z + b) in self.reach for a in range(-2, 3) for b in range(-2, 3) for e in (0, 1)))
        col = self.r.shuffled(["red", "brown", "green", "blue", "yellow", "orange", "cyan"])
        for q in self.cells(True):
            if have >= n: break
            for f, d in self.r.shuffled(DIRS.items()):
                foot = (q[0] - d[0], q[1], q[2] - d[1])
                if not self.wall(q, d) or not self.spare((q, foot)) or not self.roof[foot[0], foot[1] + 2, foot[2]]: continue
                k = col[have % 3]
                self.put(q, f"{k}_bed[facing={f},part=head]"); self.put(foot, f"{k}_bed[facing={f},part=foot]")
                self.fill((q, foot)); have += 1
                break
        return have

    def against_wall(self, block, indoors=None, most=1e9, be=None):
        """Set a block against a wall, or call it with the place and the way it should face."""
        for q in self.cells(indoors, most, 14):
            for f, d in self.r.shuffled(DIRS.items()):
                front = (q[0] - d[0], q[1], q[2] - d[1])
                if self.wall(q, d) and front in self.reach and self.spare((q,)):
                    if callable(block): block(*self.at(q), BACK[f])
                    else: self.put(q, block.replace("@", BACK[f]), be)
                    self.fill((q,))
                    return q
        return None

    def room(self, w, indoors=None, most=1e9, high=3):
        """A level open square, w cells across, all of it walkable."""
        k = w // 2
        for q in self.cells(indoors, most, 10):
            Q = [(q[0] + a, q[1], q[2] + b) for a in range(-k, k + 1) for b in range(-k, k + 1)]
            if all(p in self.reach and p not in self.taken for p in Q) and all(free[self.A[p[0], p[1]:p[1] + high, p[2]]].all() for p in Q): yield q, Q

    def garden(self):
        crop = self.r.pick(["wheat", "carrots", "potatoes", "beetroots"])
        for q, Q in self.room(5, False):
            if not all(is_full[self.A[p[0], p[1] - 2:p[1], p[2]]].all() for p in Q) or not self.spare(Q): continue
            for p in Q:
                b = (p[0], p[1] - 1, p[2])
                if p == q: self.put(b, "water"); self.put(p, AIR); continue
                self.put(b, "farmland[moisture=7]"); self.put(p, f"{crop}[age={self.r.i(1, 3) if crop == 'beetroots' else self.r.i(2, 7)}]" if self.r.ch(.9) else AIR)
            self.fill(Q)
            return True
        return False

    def tidy(self):
        """Folk who live here have swept out the cobwebs, and what bred in the dark."""
        near = np.broadcast_to(self.near, self.A.shape)
        m = near & Table(lambda i: STATES[i][0] == "spawner")[self.A] & ~self.barred
        self.ctx.stats["spawners"] -= int(m.sum())
        for q in np.argwhere(m | (near & Table(lambda i: STATES[i][0] == "cobweb")[self.A] & ~self.barred)).tolist(): self.put(q, AIR)
        self.stand()

    def light(self):
        """Torches until no floor in the quarter is dark enough for monsters to appear."""
        A = self.A
        dark = opaque[A]
        L = spread(glow[A].astype(np.int8), dark)
        self.stand()
        todo = np.argwhere(self.S & self.near & (L < 1))
        todo = todo[np.lexsort((self.r.g.random(len(todo)), ))].tolist() if len(todo) else []
        n = 0
        for x, y, z in todo:
            if L[x, y, z] > 0: continue
            best = None
            for a in range(-2, 3):
                for b in range(-2, 3):
                    i, k = x + a, z + b
                    if not (1 < i < A.shape[0] - 2 and 1 < k < A.shape[2] - 2) or not self.S[i, y, k] or not is_air[A[i, y + 1, k]] or L[i, y, k] > 3: continue
                    for f, (dx, dz) in DIRS.items():
                        if is_full[A[i + dx, y + 1, k + dz]]: best = (i, y + 1, k), f"wall_torch[facing={BACK[f]}]"
            if best is None and is_air[A[x, y, z]] and is_full[A[x, y - 1, z]]: best = (x, y, z), "torch"
            if best is None: continue
            (i, j, k), block = best
            self.put((i, j, k), block); n += 1
            sl = np.s_[max(0, i - 14):i + 15, max(0, j - 14):j + 15, max(0, k - 14):k + 15]
            one = np.zeros(L[sl].shape, np.int8); one[min(i, 14), min(j, 14), min(k, 14)] = 14
            L[sl] = np.maximum(L[sl], spread(one, dark[sl]))
        return n


# -- entities ----------------------------------------------------------------------------

def _mob(q, at, kind, name=None, **more):
    r = q.r
    x, y, z = q.at(at)
    e = {"id": nbt.s("minecraft:" + kind), "Pos": nbt.lst(nbt.DOUBLE, [x + .5, float(y), z + .5]), "Rotation": nbt.lst(nbt.FLOAT, [r.f(0, 360), 0.0]), "Motion": nbt.lst(nbt.DOUBLE, [0.0, 0.0, 0.0]),
         "UUID": (nbt.INTS, np.array([r.i(-2 ** 31, 2 ** 31 - 1) for _ in range(4)], ">i4")), "PersistenceRequired": nbt.b(1), "OnGround": nbt.b(1)}
    if name: e["CustomName"] = q.ctx.text(name)
    e.update(more)
    q.w.mobs.setdefault((x >> 4, z >> 4), []).append(e)


def _offer(cost, n, goods, m, uses=12, comps=None):
    sell = nbt.c(id=nbt.s("minecraft:" + goods), count=nbt.i(m))
    if comps: sell[1]["components"] = comps
    return dict(buy=nbt.c(id=nbt.s("minecraft:" + cost), count=nbt.i(n)), sell=sell, maxUses=nbt.i(uses), uses=nbt.i(0), xp=nbt.i(1), priceMultiplier=nbt.f(.05), demand=nbt.i(0), specialPrice=nbt.i(0), rewardExp=nbt.b(1))


def _relic(ctx, price):
    t = ctx.relic(0)
    return _offer("emerald", price, t["id"][1].split(":")[1], 1, 1, t["components"])


def _look(biome, sky=False):
    for k, v in (("desert", "desert"), ("badlands", "desert"), ("jungle", "jungle"), ("savanna", "savanna"), ("snow", "snow"), ("frozen", "snow"), ("ice", "snow"), ("swamp", "swamp"), ("taiga", "taiga"), ("grove", "taiga")):
        if k in biome: return v
    return "snow" if sky else "plains"


def _villager(q, at, job, name, offers=None, baby=False):
    more = {"VillagerData": nbt.c(profession=nbt.s("minecraft:" + job), level=nbt.i(1), type=nbt.s("minecraft:" + _look(q.site.biome, q.site.kind == "sky"))), "VillagerDataFinalized": nbt.b(1),
            "Xp": nbt.i(0 if job in ("none", "nitwit") else 1), "Age": nbt.i(-24000 if baby else 0)}
    if offers: more["Offers"] = nbt.c(Recipes=nbt.lst(nbt.COMPOUND, offers))
    _mob(q, at, "villager", name, **more)


def _barter(r, n):
    return [_offer(*t) for t in r.shuffled(BARTER)[:n]]


def places(q, n, gap=3, indoors=None, most=1e9, jitter=20):
    """n spots to stand, not on top of each other."""
    out = []
    for g in (gap, 1):
        for p in q.cells(indoors, most, jitter):
            if len(out) >= n: return out
            if all(abs(p[0] - o[0]) + abs(p[1] - o[1]) + abs(p[2] - o[2]) >= g for o in out): out.append(p)
    return out


def posts(q, n, taken=(), indoors=None, party=(1, 1, 2, 2, 3)):
    """n spots for enemies, all over the place: small parties, each set down well away from the others."""
    r, out, held = q.r, [], list(taken)
    cells = [p for p in sorted(q.reach) if p not in q.taken and (indoors is None or bool(q.roof[p[0], p[1] + 2, p[2]]) == indoors)]
    if q.site.kind not in ("strip", "sky"):                                  # inside the place, rather than out on the hillside around it
        laid = [p for p in cells if not wild[q.A[p[0], p[1] - 1, p[2]]]]
        if len(laid) >= 30 * n: cells = laid
    R = getattr(q.site, "R", None)
    if q.site.kind in ("city", "castle", "nether", "sky") and R:
        inner = [p for p in cells if np.hypot(p[0] - q.h[0], p[2] - q.h[2]) <= R]
        if len(inner) >= 30 * n: cells = inner
    if not cells: return out
    C = np.array(cells)
    while len(out) < n:
        some = C[r.g.integers(0, len(C), 14)]                                # a handful at random, and the loneliest of those: even, but never regular
        k = int(np.argmax([min(_apart(p, o) for o in held) for p in some])) if held else 0
        post = some[k]
        near = C[(np.abs(C - post) <= (5, 1, 5)).all(1)]
        m, size = 0, min(r.pick(party), n - len(out))
        for p in map(tuple, near[r.g.permutation(len(near))].tolist()):
            if m >= size: break
            if all(_apart(p, o) >= 2 for o in held): out.append(p); held.append(p); m += 1
        if not m: held.append(tuple(post.tolist()))
        if len(held) > 6 * n + 60: break
    return out


def _apart(a, b):
    """Another floor is further away than it looks."""
    return float(np.sqrt((a[0] - b[0]) ** 2 + (2 * (a[1] - b[1])) ** 2 + (a[2] - b[2]) ** 2))


def _fresh(r, names):
    """A first name nobody has yet. Once they run out, two people may share one."""
    if len(names) >= len(set(FIRST)): names.clear()
    first = r.pick([f for f in sorted(set(FIRST)) if f not in names])
    names.add(first)
    return first


def settle(q, n, names):
    """Villagers: beds, work, light, a bell, and somebody to keep an eye on the gate."""
    r, kind, ctx = q.r, q.site.kind, q.ctx
    q.tidy()
    q.reach = q.walk(min(q.reach, key=q.reach.get))
    n = min(n, max(1, q.beds(n)))
    own = q.site.name.split("'")[0] if "'s " in q.site.name else None

    def named(job):
        first = own or _fresh(r, names)
        return f"{first} {r.pick(['the Hermit', 'of No Town', 'the Unbothered']) if own else r.pick(TITLE[job])}"
    if n == 1:
        at = places(q, 1, indoors=True, jitter=4) or places(q, 1)
        _villager(q, at[0], "nitwit", named("nitwit") if own else named("nitwit").split(" ")[0] + (" the Keeper" if kind == "lighthouse" else " the Lookout" if kind == "eyrie" else " of the Rocks"), _barter(r, 4))
        if r.ch(.45):
            p = places(q, 2)
            _mob(q, p[-1], "cat", None, variant=nbt.s("minecraft:" + r.pick(["tabby", "black", "red", "calico", "british_shorthair", "white", "jellie"])))
        q.light()
        return 1
    jobs = ["nitwit"]
    kids = n // 5
    for job in ["farmer"] + r.shuffled(k for k in WORK if k != "farmer"):
        if len(jobs) >= n - kids: break
        if q.against_wall(WORK[job], None if job == "farmer" else True) or q.against_wall(WORK[job]): jobs.append(job)
    jobs += ["none"] * (n - len(jobs) if len(jobs) >= n - kids else kids)
    if n >= 4:
        for p, Q in q.room(3, None, 30):
            if q.spare((p,)): q.put(p, f"bell[attachment=floor,facing={r.pick(list(DIRS))}]"); q.fill((p,)); break
    if kind != "tree":
        for _ in range(2): q.garden()
    q.light()
    at = places(q, len(jobs), 4)
    for job, p in zip(jobs, at):
        kid = job == "none"
        deal = _barter(r, 3) + [_relic(ctx, r.i(16, 28))] if job == "nitwit" and n >= 4 else _barter(r, 3) if job == "nitwit" else None
        _villager(q, p, job, named(job), deal, kid)
    if n >= 5:
        for p, Q in q.room(3, None, high=4):
            _mob(q, p, "iron_golem", None, PlayerCreated=nbt.b(0)); break
        for p in places(q, r.i(1, 2), indoors=None, most=25): _mob(q, p, "cat", None, variant=nbt.s("minecraft:" + r.pick(["tabby", "black", "red", "calico", "white"])))
    return len(jobs)


def _held(q, item, magic=None):
    dv = q.w.dv
    it = nbt.c(id=nbt.s("minecraft:" + item), count=nbt.i(1))
    if magic:
        en = nbt.d({"minecraft:" + k: nbt.i(v) for k, v in magic.items()})
        it[1]["components"] = nbt.d({"minecraft:enchantments": en if dv >= 4325 else nbt.c(levels=en)})
    return dict(equipment=nbt.c(mainhand=it)) if dv >= 4325 else dict(HandItems=nbt.lst(nbt.COMPOUND, [it[1], {}]))


def _raider(q, kind, level, name=None, health=0):
    """Extra tags for one raider. The harder the place, the better they are armed."""
    r, more = q.r, {}
    if kind == "pillager": more = _held(q, "crossbow", {"quick_charge": r.i(1, 2), **({"piercing": 1} if r.ch(.4) else {})} if level > 2 and r.ch(.6) else None)
    elif kind == "vindicator": more = _held(q, "diamond_axe" if level > 2 and r.ch(.3) else "iron_axe", {"sharpness": level} if level > 1 and r.ch(.5) else None)
    elif kind == "illusioner": more = _held(q, "bow", {"power": level - 1} if level > 1 else None)
    if health:
        more["attributes"] = nbt.lst(nbt.COMPOUND, [{"id": nbt.s("minecraft:max_health" if q.w.dv >= 4080 else "minecraft:generic.max_health"), "base": (nbt.DOUBLE, float(health))}])
        more["Health"] = nbt.f(health)
    return more


def captive(q, names):
    """A stone cell with an iron door, and someone inside with every reason to be grateful."""
    r, ctx = q.r, q.ctx
    for p, Q in q.room(3, None, high=4):
        if q.reach[p] < 6 or not q.spare(Q): continue
        for f, (dx, dz) in r.shuffled(DIRS.items()):
            door = (p[0] + dx, p[1], p[2] + dz)
            side = (door[0] + dz, p[1], door[2] + dx)
            step, knob = (door[0] + dx, p[1], door[2] + dz), (side[0] + dx, p[1] + 1, side[2] + dz)
            if step not in q.reach or not is_air[q.A[knob]]: continue
            for a in Q:
                for k in range(3): q.put((a[0], a[1] + k, a[2]), r.pick(["stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks"]))
            for k in range(2): q.put((p[0], p[1] + k, p[2]), AIR); q.put((door[0], p[1] + k, door[2]), f"iron_door[facing={BACK[f]},half={'upper' if k else 'lower'}]")
            q.put(knob, f"stone_button[face=wall,facing={f}]")
            q.fill(Q)
            first = _fresh(r, names)
            thanks = [_offer("emerald", 1, "golden_apple", 1, 1), _relic(ctx, 1), _offer("bread", 1, "emerald", 2, 1)]
            _villager(q, p, "nitwit", f"{first} the Captive", thanks)
            return 1
    return 0


def muster(r, level, n, kind):
    """Who serves here: a list of raiders, leader first, and how many beasts they keep."""
    if kind == "sky":                                                         # summoners and the wind itself: nobody up here fights fair
        return ["evoker", "evoker", "illusioner", "evoker", "witch", "evoker"] + ["breeze"] * r.i(9, 12) + [r.pick(["pillager", "vindicator"]) for _ in range(max(2, n - 11))], 0
    if kind not in GREAT:
        return ["vindicator"] + (["witch"] if level > 1 and n > 2 else []) + ["pillager" if r.ch(.7) else "vindicator" for _ in range(n - 1 - (level > 1 and n > 2))], 0
    lead = {1: ["vindicator"], 2: r.pick([["evoker"], ["illusioner"], ["vindicator", "illusioner"], ["vindicator", "evoker"]]), 3: ["evoker", "illusioner", "evoker", "witch"]}[level]
    lead = lead + ["witch"] * (level > 1)
    n = round(n * {1: .8, 2: 1, 3: 1.4}[level])
    return lead + ["pillager" if r.ch(.6) else "vindicator" for _ in range(max(2, n - len(lead)))], {1: 0, 2: int(r.ch(.6)), 3: r.i(1, 2)}[level]


def garrison(q, n, names, bosses):
    """Raiders, one of them in charge, and sometimes a prisoner. Returns (how many, prisoners)."""
    r, kind, ctx, level = q.r, q.site.kind, q.ctx, q.site.level
    if kind == "hut":
        _mob(q, places(q, 1, indoors=True, jitter=4)[0] if q.cells(True) else places(q, 1)[0], "witch")
        return 1, 0
    held = captive(q, names) if r.ch(.7) else 0
    for _ in range(r.i(2, 4) if kind in GREAT else 1):
        for p in q.cells(None, 1e9, 30):
            d = next((f for f, d in r.shuffled(DIRS.items()) if is_full[q.A[p[0] + d[0], p[1] + 2, p[2] + d[1]]]), None)
            if d and is_air[q.A[p[0], p[1] + 1:p[1] + 3, p[2]]].all(): q.put((p[0], p[1] + 2, p[2]), f"{r.pick(['gray', 'black'])}_wall_banner[facing={BACK[d]}]"); break
    # The spoils stand where the leader can see them.
    if level > 1:
        keep = {"LootTable": nbt.s("minecraft:chests/" + r.wpick(TABLES["war" if level > 2 else "spoils"])), "LootTableSeed": nbt.l(r.i(1, 2 ** 62))}
        if q.against_wall("chest[facing=@]", None, 1e9, keep): ctx.stats["chests"] += 1
    if level > 2 and kind in GREAT: q.against_wall(lambda x, y, z, f: ctx.hoard(q.c, x, y, z, f), True) or q.against_wall(lambda x, y, z, f: ctx.hoard(q.c, x, y, z, f))
    for p, Q in q.room(5, False):
        if q.spare((p,)): q.put(p, "campfire[lit=true]"); q.fill((p,)); break
    who, beasts = muster(r, level, n, kind)
    if kind in GREAT:                                                         # the leader keeps two close by; the rest hold the whole of the place
        at = places(q, 1, 4)
        if len(who) > 6: at = places(q, 3, 4); who[1:3], who[-2:] = who[-2:], who[1:3]
        at += posts(q, len(who) - len(at), at, party=(2, 2, 3, 3, 4) if level > 2 and kind != "sky" else (1, 1, 2, 2, 3))
    else: at = places(q, len(who), 4)
    for k, (p, w) in enumerate(zip(at, who)):
        boss = None
        if k == 0 and (kind in GREAT or level > 1):
            pool = STORM if kind == "sky" else BOSS
            boss = r.pick([b for b in pool if b not in bosses] or pool); bosses.add(boss)
        _mob(q, p, w, boss, **_raider(q, w, level, health={1: 0, 2: 40, 3: 60}[level] if boss else 0))
    got = min(len(at), len(who))
    for x, y, z in getattr(q.site, "guard", ()):                             # the isle with the wings has a watch of its own
        for k, w in enumerate(("breeze", "breeze", "evoker", "breeze")):
            dx, dz = ((3, 0), (-3, 0), (0, 3), (0, -3))[k]
            _mob(q, (x + dx - q.o[0], y - q.o[1], z + dz - q.o[2]), w, "Keeper of the Wings" if w == "evoker" else None, **(_raider(q, w, level, health=50) if w == "evoker" else {})); got += 1
    far = r.f(8, 40)
    for p, Q in q.room(3, False, high=4):
        if not beasts: break
        if q.reach[p] < far or any(abs(p[0] - o[0]) + abs(p[2] - o[2]) < 5 for o in at): continue
        rider = {}
        if level > 2:
            _mob(q, p, "pillager", None, **_raider(q, "pillager", level))
            x, _, z = q.at(p)
            rider = dict(Passengers=nbt.lst(nbt.COMPOUND, [q.w.mobs[x >> 4, z >> 4].pop()])); got += 1
        _mob(q, p, "ravager", None, **rider)
        got += 1; beasts -= 1; at.append(p); far += r.f(25, 45)                     # two beasts never share a street
    return got, held


TYRANT = {"piglin": ["Gorzahk the Gilded", "Mother Bristle", "Old Goldtooth", "Snarl-of-Embers"], "wither": ["The Charred King", "Ashen Regent", "He Who Smoulders", "The Black Marshal"]}
HORDE = {"piglin": (("piglin_brute", 3, None), ("piglin", 9, None), ("hoglin", 3, False), ("magma_cube", 3, False)),
         "wither": (("wither_skeleton", 9, None), ("blaze", 5, True), ("magma_cube", 4, False))}            # True: indoors only, since rain hurts a blaze


def horde(q):
    """The creatures of a city from the Nether. They are kept for good, and the spawners in its streets make up any losses."""
    r, power, n = q.r, q.site.power, 0
    lead = "piglin_brute" if power == "piglin" else "wither_skeleton"
    at = places(q, 1, 4)
    if at:
        _mob(q, at[0], lead, r.pick(TYRANT[power]), **beast(r, lead, q.w.dv), **_raider(q, "", 3, health=80)); n += 1
    for kind, m, inside in HORDE[power]:
        spots = posts(q, m, at, inside)
        if kind == "hoglin":                                                  # these need room to turn round
            wide = [p for p, Q in q.room(3, False, high=3)]
            spots = [wide[min(len(wide) - 1, int(len(wide) * (k + r.f()) / m))] for k in range(m)] if wide else []
        for p in spots[:m]: _mob(q, p, kind, None, **beast(r, kind, q.w.dv)); at.append(p); n += 1
    for x, y, z in getattr(q.site, "miners", ()):                            # still down there, looking for more
        _mob(q, (x - q.o[0], y - q.o[1], z - q.o[2]), "piglin", None, **{**beast(r, "piglin", q.w.dv), **_held(q, "golden_pickaxe")}); n += 1
    return n


def fates(seed, sites, much=1.0):
    """Decide who lives where before anything is built, so that walls and roads can show it. Sets .folk and .wear on every site."""
    r = Rng([seed, 79])
    for s in sites: s.folk, s.wear, s.level = None, WEAR[None], 0
    can = [s for s in sites if s.kind in WHO and not getattr(s, "crater", False) and not getattr(s, "aged", False) and not getattr(s, "lost", False)]
    for s in sites: s.mystery = False
    # Fates are dealt out evenly rather than rolled for each place, so a world never turns out all one way.
    for group in (("city", "carved"), ("castle", "fortress"), ("strip",), ("sky",), ("tree",), ("hut",), ("cave",), ("eyrie",), ("lighthouse",)):
        those = r.shuffled(s for s in can if s.kind in group)
        for k, s in enumerate(those):
            a, b = WHO[s.kind][0] * much, WHO[s.kind][1] * much
            if s.kind == "cave":                                         # who carved it decides who could be living in it
                a, b = (a, 0) if "'s " in s.name else (a * .45, b * .6)
            u = (k + r.f()) / len(those) * max(1, a + b)
            s.folk = "villagers" if u < a else "illagers" if u < a + b else None
    # Somewhere great always has people in it, and somewhere great has always been taken.
    for side, kinds in (("villagers", ("carved", "city", "castle", "fortress")), ("illagers", ("castle", "fortress", "city", "carved"))):
        those = [s for s in can if s.kind in kinds]
        if much > 0 and len(those) > 1 and not any(s.folk == side for s in those): r.pick(those).folk = side
    # Some of what the raiders hold is meant to be harder than the rest, and always the same sort of proportion of it.
    great = r.shuffled(s for s in can if s.folk == "illagers" and s.kind in GREAT and s.kind != "sky")
    for k, s in enumerate(great): s.level = 2 if len(great) == 1 else (3, 1, 2)[k % 3]
    # Nothing stands empty without a reason. It is either a ruin or, now and then, in perfect order, and that is a mystery (mysteries.py).
    odd = 0
    for s in r.shuffled(s for s in sites if s.kind in WHO and not s.folk):
        s.mystery = s in can and (s.kind in LASTING or much > 0 and (s.kind not in GREAT or odd < 2))
        odd += s.mystery and s.kind in GREAT
        s.wear = WEAR["villagers"] if s.mystery else RUINED
    for s in can:
        if s.folk: s.wear = WEAR[s.folk]
        if s.kind == "sky" and s.folk: s.level = 3                           # wings are worth a fight
        elif s.folk == "illagers" and s not in great: s.level = r.pick([1, 1, 2]) if s.kind != "hut" else 1
    empty = r.shuffled(s for s in sites if s.major and not s.folk and not s.mystery)       # why each of them was left: dealt evenly, like the rest
    for s in sites: s.cause = None
    for k, s in enumerate(empty): s.cause = "star" if getattr(s, "crater", False) else CAUSES[k % len(CAUSES)]
    for s in sites:
        if s.kind == "nether": s.wear, s.horde = WEAR["illagers"], much > 0
    for s in sites:                                                       # a monument is looked after by the people who can see it
        near = getattr(s, "near", None)
        if near and near.kind in WHO: s.wear = near.wear


def vanish(q):
    """Nobody at all: beds made, lamps lit, gardens weeded, and an account of it left lying about for whoever comes."""
    r, great = q.r, q.site.kind in GREAT
    q.tidy()
    q.reach = q.walk(min(q.reach, key=q.reach.get))
    if great:
        q.beds(8)
        for job in r.shuffled(k for k in WORK if k != "librarian")[:4]: q.against_wall(WORK[job], None if job == "farmer" else True)
        for p, Q in q.room(3, None, 30):
            if q.spare((p,)): q.put(p, f"bell[attachment=floor,facing={r.pick(list(DIRS))}]"); q.fill((p,)); break
        if q.site.kind != "tree":
            for _ in range(2): q.garden()
    lecterns = int((np.broadcast_to(q.near, q.A.shape) & Table(lambda i: STATES[i][0] == "lectern")[q.A]).sum())
    for k in range(3 if great else int(not lecterns)):
        be = lambda: {"Book": nbt.d(q.ctx.book_item()), "Page": nbt.i(0)}
        spec = "lectern[facing=@,has_book=true]"
        # The later ones are further off, so that each is a find.
        if q.against_wall(spec, True, 1e9, be()) if not k else _further(q, spec, be(), k): continue
        if q.against_wall(spec, None, 1e9, be()): continue
        for p in q.cells():
            if q.spare((p,)): q.put(p, spec.replace("@", r.pick(list(DIRS))), be()); q.fill((p,)); break
    q.light()
    if great:
        for p in places(q, 1): _mob(q, p, "cat", None, variant=nbt.s("minecraft:" + r.pick(["black", "white", "british_shorthair"])))


def _further(q, spec, be, k):
    """The k-th account, against a wall well away from the heart."""
    far = max(q.reach.values()) * k / 3
    all_, q.reach = q.reach, {p: d for p, d in q.reach.items() if d >= far}
    keep = set(q.reach)
    got = q.against_wall(spec, True, 1e9, be) or q.against_wall(spec, None, 1e9, be)
    gone = keep - set(q.reach)
    q.reach = {p: d for p, d in all_.items() if p not in gone}
    return got


def _ground(world, ctx, s, home):
    """All the ground that enemies hold here, or as much of it as there is before the land runs out."""
    R, down, up = HELD[s.kind]
    R = min(R, 2 * s.R + 24 if s.kind == "strip" else s.R + 3 if hasattr(s, "R") else R)
    while True:
        try: return Quarter(world, ctx, s, home, R, 150, down, up)
        except WorldError:
            if R <= 20: raise
            R -= 6


def populate(world, seed, entries):
    """Move everybody in, once all is built."""
    names, bosses, tally = set(), set(), dict(villagers=0, illagers=0, captives=0, mysteries=0)
    for n, (s, ctx) in enumerate(entries):
        if getattr(s, "horde", False):
            keep, ctx.rng = ctx.rng, Rng([seed, 80, n])
            q = _ground(world, ctx, s, s.entrance)
            if q.ok: s.people = {"creatures": horde(q)}; tally["creatures"] = tally.get("creatures", 0) + s.people["creatures"]
            ctx.rng = keep
            continue
        if not getattr(s, "folk", None) and not getattr(s, "mystery", False): continue
        lo, hi = WHO[s.kind][2]
        if s.kind == "cave":
            if s.who == "lost": s.folk, s.mystery = None, True             # nobody would
            lo, hi = {"small": (1, 1), "medium": (2, 3), "large": (4, 6)}[s.size] if "'s " not in s.name else (1, 1)
        reach = min(WHO[s.kind][3], getattr(s, "R", 99) + 3)
        keep, ctx.rng = ctx.rng, Rng([seed, 80, n])
        try:
            least = {"hut": 8, "cave": 12, "lighthouse": 12, "eyrie": 40, "tree": 40}.get(s.kind, 150)
            home = getattr(s, "home", s.entrance)
            q = _ground(world, ctx, s, home) if s.folk == "illagers" and s.kind in HELD else Quarter(world, ctx, s, home, reach, least)
            if q.ok:
                m = ctx.rng.i(lo, hi)
                if s.mystery:
                    vanish(q); q.c.commit()
                    s.people = {"mystery": True}; tally["mysteries"] += 1; ctx.rng = keep
                    continue
                if s.folk == "villagers": got, held = settle(q, m, names), 0
                else: got, held = garrison(q, m, names, bosses)
                s.people = {s.folk: got, **({"captives": held} if held else {}), **({"difficulty": s.level} if s.level else {})}
                tally[s.folk] += got; tally["captives"] += held
                q.c.commit()
            else: s.folk, s.mystery = None, True
        except WorldError: s.folk, s.mystery = None, True                                   # the edge of the generated land
        ctx.rng = keep
    return tally
