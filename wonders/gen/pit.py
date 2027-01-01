"""The great pits: two buried levels joined by three different stairs, and under them a cavern of fire or a sunken city."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..styles import BLACK, BRICK, DEEP, STONE, TUFF, WHITE, surface_style
from ..voxel import Mix, Vox, noise, rubble
from ..world import Canvas
from . import stairs
from .parts import candles, column, full, furnish, lantern, sarcophagus, skull, statue

ROCK = Mix("deepslate*4 blackstone*2 basalt tuff")


def carve_cavern(c, cx, cz, rx, rz, ylo, yhi, wall=ROCK, lava=None, flat=None):
    """Hollow a noisy ellipsoid; optional lava sea up to y=lava, or a flat floor at y=flat."""
    r = c.rng
    cy, ry = (ylo + yhi) / 2, (yhi - ylo) / 2
    bx = (cx - rx - 8, ylo - 2, cz - rz - 8, cx + rx + 8, yhi + 5, cz + rz + 8)
    a, X, Y, Z = c.view(*bx)
    n = noise(r, a.shape, 17, 2)
    d = np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2 + np.where(Y < cy, (np.abs((Y - cy) / ry) ** 8) * .5, np.abs((Y - cy) / ry) ** 2.4)) + n * .2
    ins = (d < 1) & (Y > ylo)
    a[(d < 1.13) & ~ins & (is_air[a] | (d < 1.06))] = B("deepslate")      # seal the rind
    a[ins] = AIR
    if lava is not None:
        a[ins & (Y <= lava)] = B("lava")
        a[(d < 1.13) & (Y == ylo)] = B("deepslate")
        shore = (d > .9) & ins & (Y <= lava + n * 5)
        a[shore] = ROCK.sample(r, int(shore.sum()))
    if flat is not None:
        m = (d < 1.1) & (Y <= flat)
        a[m] = wall.sample(r, int(m.sum()))
    # Hanging and standing stone.
    A2 = 3.14 * rx * rz
    for _ in range(int(A2 / 230)):
        t, q = r.f(0, 6.28), math.sqrt(r.f(0, .9))
        x, z = int(cx + math.cos(t) * q * rx), int(cz + math.sin(t) * q * rz)
        col = [y for y in range(int(cy), yhi + 4) if not c.air(x, y, z)]
        if not col: continue
        top, L, w = col[0], r.i(4, max(5, int(ry * .8))), r.f(1, 3)
        for k in range(L):
            c.cyl(x, z, max(0, w * (1 - k / L) - .3), top - k, top - k, ROCK)
        if flat is not None and r.ch(.45): c.set(x, top - L, z, "shroomlight")      # stars for the city below
        elif r.ch(.25): c.set(x, top - L, z, "pointed_dripstone[vertical_direction=down,thickness=tip]")
    return cy


def lava_deep(c, ctx, st, cx, cz, rad, px, pz, F, lava):
    """Island temple in a lava sea, joined to the pit floor by a causeway."""
    r = ctx.rng
    c.cyl(cx, cz, 17, lava - 5, F - 1, ROCK)
    n = noise(r, (45, 45), 7)
    c.where((cx - 22, lava - 5, cz - 22, cx + 22, F - 1, cz + 22),
            lambda X, Y, Z: np.hypot(X - cx, Z - cz) < 18 + n[X - cx + 22, Z - cz + 22] * 5 - (Y - lava) * .3, ROCK)
    # Ruined round temple.
    c.cyl(cx, cz, 14, F - 1, F - 1, st.floor); c.cyl(cx, cz, 14, F - 1, F - 1, st.trim, 13)
    for k in range(3): c.cyl(cx, cz, 9 - k * 2, F + k, F + k, full(st.stair) if k % 2 == 0 else st.trim)
    for k in range(12):
        a = k * math.pi / 6
        x, z = cx + round(math.cos(a) * 12), cz + round(math.sin(a) * 12)
        h = 14 if r.ch(.7) else r.i(3, 9)
        column(c, x, z, F, F + h - 1, st.pillar, st.trim, 1, "ochre_froglight[axis=y]" if h == 14 else None)
        if h == 14:
            a2 = a + math.pi / 6
            c.line((x, F + 14, z), (cx + round(math.cos(a2) * 12), F + 14, cz + round(math.sin(a2) * 12)), st.wall, 1)
    ctx.hoard(c, cx, F + 3, cz, "south")
    for dx, dz, f in ((3, 0, "east"), (-3, 0, "west"), (0, -3, "north")):
        ctx.chest(c, cx + dx, F + 2, cz + dz, f, "deep", .8)
    ctx.lectern(c, cx, F + 2, cz + 3, "south")
    ctx.spawner(c, cx + 8, F, cz, "deep", 1); ctx.spawner(c, cx - 8, F, cz, "deep", .6)
    # Causeway with arches standing in the lava.
    L = math.hypot(px - cx, pz - cz)
    ux, uz = (px - cx) / L, (pz - cz) / L
    nn = noise(r, (int(L) + 4, 7), 5)

    def cw(X, Y, Z):
        s, t = (X - cx) * ux + (Z - cz) * uz, (X - cx) * -uz + (Z - cz) * ux
        u = (s % 14) - 7
        solid = (np.abs(t) <= 2.4) & (s > 12) & (s < L + 2)
        gone = nn[np.clip(s, 0, L).astype(int), np.clip(np.round(t) + 3, 0, 6).astype(int)] > .75
        under = (Y > F - 3) | (np.abs(u) > np.sqrt(np.maximum(0, 36 - np.maximum(0, Y - (F - 9)) ** 2)))
        return solid & under & ~(gone & (np.abs(t) > 1))
    q = (min(px, cx) - 4, lava - 5, min(pz, cz) - 4, max(px, cx) + 4, F - 1, max(pz, cz) + 4)
    c.where(q, cw, st.wall)
    c.where((*q[:1], F, *q[2:4], F, q[5]),
            lambda X, Y, Z: (np.abs(np.abs((X - cx) * -uz + (Z - cz) * ux) - 2) < .6) & ((X - cx) * ux + (Z - cz) * uz > 15)
            & ((X - cx) * ux + (Z - cz) * uz < L - 2) & (((X - cx) * ux + (Z - cz) * uz).astype(int) % 5 == 0), st.fence)
    for _ in range(r.i(5, 9)):                # lava falls and basalt stacks
        a = r.f(0, 6.28); q2 = r.f(.45, .8)
        x, z = int(cx + math.cos(a) * rad * q2), int(cz + math.sin(a) * rad * q2)
        s, t = (x - cx) * ux + (z - cz) * uz, abs((x - cx) * -uz + (z - cz) * ux)
        if t < 7 and s > 0: continue
        if r.ch(.45):
            y = next((y for y in range(F + 6, 40) if not c.air(x, y, z)), None)
            if y: c.set(x, y, z, "lava"); c.tick(x, y, z, "lava"); c.box(x, y + 1, z, x, y + 1, z, "deepslate")
        else:
            h = r.i(4, 22)
            c.cone(x, z, r.i(3, 5), lava - 6, h + 6, "basalt")
            if r.ch(.35):
                c.cyl(x, z, 2, lava + 4, lava + 4, "blackstone"); c.cyl(x, z, 2, lava + 5, lava + 5 + h, AIR)
                ctx.chest(c, x, lava + 5, z, "south", "deep", 1)


CEIL, HIGH = 8, 4                          # headroom in the stair halls, and in passages
CAVERN = {"lava": (14, 24), "city": (9, 34)}    # how far the cavern reaches below and above the lowest floor
HALF = 25                                  # the levels reach this far to each side of the line of stairs
# What a level was for: its rooms, and what haunts it.
THEMES = {"the tombs": ({"crypt": 5, "shrine": 2, "library": 1}, "crypt"), "the warrens": ({"home": 5, "store": 2, "smith": 1, "cistern": 1}, "hall"),
          "the barracks": ({"barracks": 4, "cells": 3, "smith": 2, "store": 1}, "hall"), "the archive": ({"library": 5, "shrine": 1, "lab": 2}, "hall"),
          "the sunken gardens": ({"garden": 5, "cistern": 3, "mushroom": 2}, "mine"), "the diggings": ({"mine": 5, "store": 2, "smith": 1, "mushroom": 1}, "mine"),
          "the cloister": ({"shrine": 4, "library": 2, "home": 2, "garden": 1}, "crypt"), "the laboratories": ({"lab": 5, "library": 2, "cells": 2}, "hall")}


def turn(p, rot):
    """A point of the plan, where the cavern lies to the south, turned to where it lies in the world."""
    x, z = p
    for _ in range(rot % 4): x, z = -z, x
    return x, z


def hall(kind): return stairs.REACH[kind][0] + 3


def layout(r):
    """Choose three different stairs, and where each stands. The last is at (0, 0), beside the cavern."""
    first = r.wpick({k: v[2] for k, v in stairs.REACH.items()})
    kinds = [first]
    while len(kinds) < 3: kinds.append(r.wpick({k: v[2] for k, v in stairs.REACH.items() if v[1] and k not in kinds}))
    h = [hall(k) for k in kinds]
    zb = -(max(h[0], h[2]) + h[1] + 4 + r.pick([0, 8, 10]))
    at = [(r.i(-8, 8), 0), (r.i(-8, 8), zb), (0, 0)]
    return dict(kinds=kinds, at=at, z=(zb - h[1] - 3, max(h[0], h[2]) + 3))


def room(v, ctx, st, x0, y, z0, x1, z1, kind, haunt):
    """Fill one room. The walls stand; x0..x1 and z0..z1 are the space inside."""
    r, h = ctx.rng, 5
    cx, cz, w, d = (x0 + x1) // 2, (z0 + z1) // 2, x1 - x0 + 1, z1 - z0 + 1
    inner = [(x, z) for x in range(x0 + 1, x1) for z in range(z0 + 1, z1)]
    if kind == "crypt":
        for x in range(x0 + 1, x1, 4):
            if r.ch(.8): sarcophagus(v, ctx, x, y, cz, "z", st.pillar, st.slab + "_slab", .3)
        furnish(v, ctx, st, x0, z0, x1, z1, y, h, "crypt", .3)
    elif kind == "store":
        for x, z in r.shuffled((x, z) for x, z in inner if (x - x0) % 3 == 1 and (z - z0) % 3 == 1)[:5]:
            v.box(x, y, z, x, y + r.i(0, 1), z, r.pick(["barrel[facing=up]", "hay_block", f"stripped_{st.wood}_log[axis=x]", "decorated_pot[facing=south]"]))
        furnish(v, ctx, st, x0, z0, x1, z1, y, h, "home", .45)
    elif kind == "cells":
        for x in range(x0 + 2, x1 - 1, 3):
            v.box(x + 1, y, z0, x + 1, y + 2, z0 + 2, st.wall); v.box(x - 1, y, z0 + 3, x + 1, y + 2, z0 + 3, "iron_bars")
            v.box(x, y, z0 + 3, x, y + 1, z0 + 3, AIR if r.ch(.7) else "iron_bars")
            if r.ch(.5): skull(v, x, y, z0)
        furnish(v, ctx, st, x0, z0 + 4, x1, z1, y, h, "barracks", .35)
    elif kind == "garden":
        v.box(x0, y - 1, z0, x1, y - 1, z1, Mix("moss_block*5 rooted_dirt grass_block*2"))
        for x, z in r.shuffled(inner)[:len(inner) // 3]:
            v.set(x, y, z, r.pick(["fern", "moss_carpet", "moss_carpet", "azalea", "flowering_azalea", "short_grass", "blue_orchid"]))
        for x, z in r.shuffled(inner)[:len(inner) // 7]:                 # vines with glowing fruit
            n = r.i(1, 2)
            for k in range(n): v.set(x, y + h - 1 - k, z, "cave_vines_plant[berries=true]" if k < n - 1 else "cave_vines[berries=true]")
        ctx.chest(v, x0, y, z0, "south", "common", .25)
    elif kind == "cistern":
        v.box(x0 + 1, y - 3, z0 + 1, x1 - 1, y - 1, z1 - 1, st.wall); v.box(x0 + 2, y - 2, z0 + 2, x1 - 2, y - 1, z1 - 2, "water")
        for x, z in ((x0 + 2, z0 + 2), (x1 - 2, z0 + 2), (x0 + 2, z1 - 2), (x1 - 2, z1 - 2)): v.box(x, y - 2, z, x, y + h - 1, z, st.pillar)
        if r.ch(.5): v.set(cx, y - 2, cz, "sea_lantern")
        furnish(v, ctx, st, x0, z0, x1, z1, y, h, "hall", .25, fill=.15)
    elif kind == "mushroom":
        v.box(x0, y - 1, z0, x1, y - 1, z1, Mix("mycelium*3 podzol"))
        for x, z in r.shuffled(inner)[:len(inner) // 4]: v.set(x, y, z, r.pick(["brown_mushroom", "red_mushroom"]))
        for x, z in r.shuffled(inner)[:2]:
            v.box(x, y, z, x, y + 2, z, "mushroom_stem"); v.box(x - 1, y + 3, z - 1, x + 1, y + 3, z + 1, r.pick(["red_mushroom_block", "brown_mushroom_block"]), only=lambda a: a == AIR)
        v.set(cx, y + h, cz, "shroomlight")
        ctx.chest(v, x1, y, z1, "north", "common", .25)
    elif kind == "shrine":
        v.box(cx - 1, y, z0, cx + 1, y, z0 + 1, st.trim); v.box(cx, y + 1, z0, cx, y + 2, z0, st.pillar); v.set(cx, y + 3, z0, "carved_pumpkin[facing=south]" if r.ch(.2) else st.trim)
        for x in (cx - 1, cx + 1): candles(v, x, y + 1, z0)
        for z in range(z0 + 3, z1 - 1, 2):
            for s in (-1, 1): v.box(cx + s * 2, y, z, cx + s * max(2, w // 2 - 1), y, z, f"{st.wood}_stairs[facing=south]", only=lambda a: a == AIR)
        ctx.chest(v, cx - 2, y, z0, "south", "crypt", .35)
    elif kind == "lab":
        for x in range(x0 + 1, x1, 2):
            v.set(x, y, z0, st.trim); k = r.i(0, 4)
            v.set(x, y + 1, z0, ["brewing_stand", "amethyst_cluster[facing=up]", "flower_pot", "candle[candles=3,lit=true]", "dragon_egg" if r.ch(.002) else "decorated_pot[facing=south]"][k])
        v.set(x1, y, cz, "cauldron"); v.set(x0, y, cz, "water_cauldron[level=2]")
        furnish(v, ctx, st, x0, z0 + 2, x1, z1, y, h, "library", .4)
    elif kind == "mine":
        v.shell(x0 - 1, y, z0 - 1, x1 + 1, y + h - 1, z1 + 1, Mix("deepslate*8 tuff*3 deepslate_iron_ore deepslate_copper_ore deepslate_coal_ore*1.5 deepslate_redstone_ore*.5 deepslate_gold_ore*.3 deepslate_lapis_ore*.3"))
        for x in range(x0 + 1, x1, 4):
            for z in (z0, z1): v.box(x, y, z, x, y + h - 2, z, f"{st.wood}_fence")
            v.box(x, y + h - 1, z0, x, y + h - 1, z1, f"{st.wood}_planks")
        v.box(x0, y, cz, x1, y, cz, "rail[shape=east_west]", only=lambda a: a == AIR)
        v.box(x1 - 1, y, z1 - 1, x1, y + r.i(0, 1), z1, "raw_iron_block" if r.ch(.3) else "cobbled_deepslate")
        furnish(v, ctx, st, x0, z0, x1, z1, y, h, "smith", .4, fill=.2)
    else: furnish(v, ctx, st, x0, z0, x1, z1, y, h, kind, .45)
    if w > 6 and d > 6 and r.ch(.65): lantern(v, cx, y + h, cz, 1 if kind == "garden" else 2, st.light)
    ctx.spawner(v, x0 + 1, y, z1 - 1, haunt, .13)


def level(v, ctx, st, y, halls, z0, z1, theme, box):
    """One storey: its stair halls, passages between them, and a room in every space left over."""
    r = ctx.rng
    rooms, haunt = THEMES[theme]
    rock = Mix("deepslate*4 tuff*2 cobbled_deepslate") if st.dark else Mix("stone*4 andesite cobblestone tuff")
    v.box(-HALF - 2, y - 2, z0 - 2, HALF + 2, y + CEIL + 1, z1 + 2, rock)
    from .city import bsp
    n = z1 - z0 + 1
    way = np.ones((2 * HALF + 1, n), bool)
    lots, rows = [], sorted(halls, key=lambda q: q[1])
    def block(xa, za, xb, zb):
        if xb - xa >= 6 and zb - za >= 6: lots.extend(bsp(r, xa, za, xb, zb, 8, r.i(12, 15), 3))
    for x, z, h in rows:
        block(-HALF, max(z0, z - h), x - h - 5, min(z1, z + h)); block(x + h + 5, max(z0, z - h), HALF, min(z1, z + h))
    za, zb = rows[0][1] + rows[0][2] + 5, rows[1][1] - rows[1][2] - 5
    if zb - za >= 6: block(-HALF, za, HALF, zb)
    for a, b, c, d in lots: way[a + HALF:c + HALF + 1, b - z0:d - z0 + 1] = False
    for x, z, h in rows: way[max(0, x - h - 1 + HALF):x + h + 2 + HALF, max(0, z - h - 1 - z0):z + h + 2 - z0] = False
    # Passages.
    grown = np.pad(way, 1); grown = grown | np.roll(grown, 1, 0) | np.roll(grown, -1, 0); grown = grown | np.roll(grown, 1, 1) | np.roll(grown, -1, 1)
    for i, j in np.argwhere(grown): v.box(i - 1 - HALF, y - 1, j - 1 + z0, i - 1 - HALF, y + HIGH, j - 1 + z0, st.wall)
    for i, j in np.argwhere(way):
        x, z = i - HALF, j + z0
        v.set(x, y - 1, z, st.floor); v.box(x, y, z, x, y + HIGH - 1, z, AIR)
        if x % 6 == 0 and z % 6 == 0 and r.ch(.55): v.set(x, y + HIGH - 1, z, f"{st.light}[hanging=true]")
        wide = 2 <= i < way.shape[0] - 2 and 2 <= j < n - 2 and way[i - 2:i + 3, j - 2:j + 3].all()
        if wide and x % 5 == 0 and z % 5 == 0: v.box(x, y, z, x, y + HIGH - 1, z, st.pillar)
        elif r.ch(.012): v.set(x, y + HIGH - 1, z, "cobweb")
        elif r.ch(.012) and not v.air(x - 1, y, z): v.set(x, y, z, r.pick(["cobblestone_slab", "bone_block[axis=x]", "candle[candles=2,lit=true]"]) if way[max(0, i - 1):i + 2, max(0, j - 1):j + 2].sum() > 5 else "cobweb")
    # Halls, open to every passage that touches them.
    for x, z, h in rows:
        v.box(x - h - 1, y - 1, z - h - 1, x + h + 1, y + CEIL, z + h + 1, st.wall); v.box(x - h, y, z - h, x + h, y + CEIL - 1, z + h, AIR)
        v.box(x - h, y - 1, z - h, x + h, y - 1, z + h, st.floor)
        for i in (-h, h):
            for j in (-h, h): v.box(x + i, y, z + j, x + i, y + CEIL - 1, z + j, st.pillar)
        v.shell(x - h, y + CEIL - 1, z - h, x + h, y + CEIL - 1, z + h, st.trim)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for t in (0, -h // 2 - 1, h // 2 + 1):
                i, j = x + dx * (h + 2) + dz * t, z + dz * (h + 2) + dx * t
                if not (abs(i) <= HALF and z0 <= j <= z1 and way[i + HALF, j - z0]) or t and r.ch(.5): continue
                for o in (-1, 0, 1): v.box(x + dx * (h + 1) + dz * (t + o), y, z + dz * (h + 1) + dx * (t + o), x + dx * (h + 1) + dz * (t + o), y + (3 if o == 0 else 2), z + dz * (h + 1) + dx * (t + o), AIR)
    # Rooms.
    for a, b, c, d in lots:
        v.box(a, y - 1, b, c, y + 5, d, st.wall); v.box(a + 1, y, b + 1, c - 1, y + 4, d - 1, AIR); v.box(a + 1, y - 1, b + 1, c - 1, y - 1, d - 1, st.floor)
        room(v, ctx, st, a + 1, y, b + 1, c - 1, d - 1, r.wpick(rooms), haunt)
        doors = []
        for i, j, dx, dz in [(i, j, 0, s) for i in range(a + 2, c - 1) for j, s in ((b, -1), (d, 1))] + [(i, j, s, 0) for j in range(b + 2, d - 1) for i, s in ((a, -1), (c, 1))]:
            p, q = i + dx, j + dz
            if abs(p) <= HALF and z0 <= q <= z1 and way[p + HALF, q - z0]: doors.append((i, j, dx, dz))
        for i, j, dx, dz in r.shuffled(doors)[:r.pick([1, 1, 2])]:
            v.box(i, y, j, i, y + 2, j, AIR)
            for k in (1, 2): v.box(i - dx * k, y, j - dz * k, i - dx * k, y + 1, j - dz * k, AIR, only=lambda q_: q_ != B("water")); v.set(i - dx * k, y - 1, j - dz * k, st.floor)
            v.box(i + dx, y, j + dz, i + dx, y + 1, j + dz, AIR)
    return len(lots)


def mouth(v, ctx, st, kind, x, z, y):
    """What stands round the stair on the surface."""
    r, q = ctx.rng, stairs.REACH[kind][0]
    if kind == "stepwell":
        for i in range(-q - 2, q + 3):                                       # a parapet with a gap in every side, and a kiosk at each corner
            for j in (-q - 2, q + 2):
                if abs(i) > 2 and r.ch(.85): v.set(x + i, y, z + j, st.wall); v.set(x + j, y, z + i, st.wall)
        for i in (-q - 1, q + 1):
            for j in (-q - 1, q + 1):
                for a in (-1, 1):
                    for b in (-1, 1): v.box(x + i + a, y, z + j + b, x + i + a, y + 3, z + j + b, st.pillar)
                v.box(x + i - 1, y + 4, z + j - 1, x + i + 1, y + 4, z + j + 1, st.trim)
                if r.ch(.7): v.dome(x + i, y + 5, z + j, 1.6, 2, full(st.roof)); v.set(x + i, y + 7, z + j, st.fence)
        return "kiosks"
    if q < 7:
        if r.ch(.5):                                                         # the stump of a tower
            top = r.i(5, 9); n = noise(r, (2 * q + 9, 2 * q + 9), 4)
            v.where((x - q - 4, y, z - q - 4, x + q + 4, y + top + 4, z + q + 4), lambda X, Y, Z: (abs(np.hypot(X - x, Z - z) - q - 3) < .8) & (Y - y < top + 5 * n[X - x + q + 4, Z - z + q + 4]), st.wall)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for o in (-1, 0, 1): v.box(x + dx * (q + 2) + dz * o, y, z + dz * (q + 2) + dx * o, x + dx * (q + 4) + dz * o, y + (3 if not o else 2), z + dz * (q + 4) + dx * o, AIR)
            return "tower stump"
        for k in range(8):                                                   # a domed canopy
            a = k * math.pi / 4 + .39
            v.box(x + round(math.cos(a) * (q + 2)), y, z + round(math.sin(a) * (q + 2)), x + round(math.cos(a) * (q + 2)), y + 5, z + round(math.sin(a) * (q + 2)), st.pillar)
        v.cyl(x, z, q + 3, y + 6, y + 6, st.trim, q); v.dome(x, y + 7, z, q + 2, q + 1, full(st.roof), 1.3)
        if r.ch(.6): v.where((x - q - 4, y + 7, z - q - 4, x + q + 4, y + 2 * q + 9, z + q + 4), lambda X, Y, Z: (X - x - q) ** 2 + (Y - y - 9) ** 2 + (Z - z) ** 2 < (q + 1) ** 2, AIR)
        return "canopy"
    look = r.pick(["pylons", "colonnade", "arches"])
    for k in range({"pylons": 8, "colonnade": 16, "arches": 4}[look]):
        a = k * 2 * math.pi / {"pylons": 8, "colonnade": 16, "arches": 4}[look] + (.39 if look == "pylons" else .2 if look == "colonnade" else 0)
        i, j = x + round(math.cos(a) * (q * (1.3 if kind in ("square", "grand") else 1) + 4)), z + round(math.sin(a) * (q * (1.3 if kind in ("square", "grand") else 1) + 4))
        if look == "pylons":
            h = r.i(4, 18)
            v.box(i - 1, y, j - 1, i + 1, y + h, j + 1, st.wall); v.box(i - 1, y + 1, j - 1, i + 1, y + 1, j + 1, st.trim)
            if h > 13: v.box(i - 2, y + h, j - 2, i + 2, y + h, j + 2, st.trim)
        elif look == "colonnade":
            h = 8 if r.ch(.7) else r.i(2, 6)
            v.box(i, y, j, i, y + h - 1, j, st.pillar); v.set(i, y, j, st.trim)
            if h == 8:
                b = a + math.pi / 8; R = math.hypot(i - x, j - z)
                v.line((i, y + 8, j), (x + round(math.cos(b) * R), y + 8, z + round(math.sin(b) * R)), st.trim)
        else:
            ex, ez = abs(round(math.sin(a))), abs(round(math.cos(a)))
            for s in (-3, 3): v.box(i + ex * s - 1, y, j + ez * s - 1, i + ex * s + 1, y + 7, j + ez * s + 1, st.wall)
            for s in range(-4, 5): v.box(i + ex * s - ez, y + 6 + int(2.5 - abs(s) / 2), j + ez * s - ex, i + ex * s + ez, y + 10, j + ez * s + ex, st.wall)
            v.box(i - 4 * ex - ez, y + 11, j - 4 * ez - ex, i + 4 * ex + ez, y + 11, j + 4 * ez + ex, st.trim)
    return look


def fence_off(v, st, kind, x, z, y):
    """A broken balustrade wherever the floor ends in a drop rather than a step."""
    q = stairs.REACH[kind][0]
    flat = kind in ("square", "grand", "timber", "stepwell")
    for i in range(x - q - 2, x + q + 3):
        for j in range(z - q - 2, z + q + 3):
            d = max(abs(i - x), abs(j - z)) if flat else math.hypot(i - x, j - z)
            if d <= q + .36 or v.get(i, y, j) != AIR or v.air(i, y - 1, j): continue
            if any(v.air(i + a, y - 1, j + b) and v.air(i + a, y - 2, j + b) and v.get(i + a, y - 1, j + b) != B("water") for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) and v.rng.ch(.8):
                v.set(i, y, j, st.fence)


def apron(v, st, kind, x, z, G):
    """The paved ground round the stair on the surface."""
    q = stairs.REACH[kind][0] + 6
    if kind in ("stepwell", "square", "grand"): v.box(x - q, G - 5, z - q, x + q, G - 1, z + q, st.wall); v.box(x - q, G - 1, z - q, x + q, G - 1, z + q, st.floor); v.box(x - q, G, z - q, x + q, G + 26, z + q, AIR)
    else: v.cyl(x, z, q, G - 5, G - 1, st.wall); v.cyl(x, z, q, G - 1, G - 1, st.floor); v.cyl(x, z, q, G, G + 26, AIR)


def shaft(ctx, plan, leg, top):
    """All of it from the lowest floor (y = 0) to the surface, with the cavern to the south."""
    r = ctx.rng
    (za, zb), G = plan["z"], 3 * leg
    e = hall(plan["kinds"][0]) + 6
    v = Vox(r, -HALF - 3, -9, za - 3, HALF + 3, G + 27, max(zb, e) + 3)
    looks = r.shuffled([STONE, TUFF, BRICK, DEEP, BLACK, WHITE])
    st = [top, looks[0](), looks[1](), r.pick([DEEP, BLACK])()]              # surface, first level, second level, bottom
    names = r.shuffled(THEMES)[:2]
    rooms = 0
    for k in (0, 1):                                                         # the level a stair arrives at is the one the next leaves
        halls = [(*plan["at"][n], hall(plan["kinds"][n])) for n in (k, k + 1)]
        rooms += level(v, ctx, st[k + 1], G - leg * (k + 1), halls, za + 1, zb - 1, names[k], None)
    h = hall(plan["kinds"][2])                                               # the last hall, at the cavern's edge
    v.box(-h - 2, -2, -h - 2, h + 2, CEIL + 1, h + 2, st[3].wall); v.box(-h, 0, -h, h, CEIL - 1, h, AIR); v.box(-h, -1, -h, h, -1, h, st[3].floor)
    for i in (-h, h):
        for j in (-h, h): v.box(i, 0, j, i, CEIL - 1, j, st[3].pillar)
    apron(v, top, plan["kinds"][0], *plan["at"][0], G)
    for k in (0, 1, 2):
        kind, (x, z), y1 = plan["kinds"][k], plan["at"][k], G - leg * k
        stairs.descend(v, ctx, st[k + 1], kind, x, z, y1 - leg, y1, CEIL, st[k])
        fence_off(v, st[k], kind, x, z, y1)
        q = hall(kind)
        for i, j in ((-q + 1, -q + 1), (q - 1, q - 1)):                       # a light at the foot of every stair
            if v.get(x + i, y1 - leg, z + j) == AIR and not v.air(x + i, y1 - leg - 1, z + j): v.set(x + i, y1 - leg, z + j, st[k + 1].light)
    x, z = plan["at"][0]
    look = mouth(v, ctx, top, plan["kinds"][0], x, z, G)
    q = stairs.REACH[plan["kinds"][0]][0] + 5
    ctx.lectern(v, x + 3, G, z + q, "south")
    return v, dict(stairs=[stairs.NAMES[k] for k in plan["kinds"]], levels=names, rooms=rooms, mouth=look), st[3]


def build(world, ctx, site):
    r = ctx.rng
    kind, rad, rot, plan, leg = site.variant, site.rad, site.rot, site.plan, site.leg      # "lava" or "city"
    dx, dz = turn((0, 1), rot)                                                 # toward the cavern
    px, pz = site.x - dx * int(rad * .95), site.z - dz * int(rad * .95)        # the last stair
    c = Canvas(world, r, *site.box)
    top = surface_style(r, site.biome)
    g = c.ground()
    ex, ez = turn(plan["at"][0], rot)
    ex, ez = px + ex, pz + ez
    q = stairs.REACH[plan["kinds"][0]][0] + 6
    G = int(np.median(g[ex - c.o[0] - q:ex - c.o[0] + q + 1, ez - c.o[2] - q:ez - c.o[2] + q + 1])) + 1
    F = G - 3 * leg
    lo, hi = CAVERN[kind]
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    if kind == "lava":
        carve_cavern(c, site.x, site.z, rad, rad, F - lo, F + hi, lava=F - 9)
    else:
        carve_cavern(c, site.x, site.z, rad, rad, F - lo, F + hi, wall=Mix("deepslate*3 cobbled_deepslate tuff"), flat=F - 1)
        from .city import lay_city
        ctx.theme = "deep"
        lay_city(c, ctx, site.x, site.z, int(rad * .86), np.full(g.shape, F - 1, np.int32), DEEP(), walls=False, deep=True, ceiling=F + hi - 3, plaza_kind="ziggurat")
    c.clear_plants(np.maximum(abs(X - ex), abs(Z - ez)) <= q + 1, g)
    v, info, st = shaft(ctx, plan, leg, top)
    if kind == "lava": lava_deep(c, ctx, st, site.x, site.z, rad, px, pz, F, F - 9)
    ends = [turn((x, z), rot) for x in (v.o[0], v.hi[0]) for z in (v.o[2], v.hi[2])]
    c.stamp(v, px + min(p[0] for p in ends), F, pz + min(p[1] for p in ends), rot)
    h = hall(plan["kinds"][2])
    # The way out at the bottom, toward the cavern.
    ax, az = abs(dx), abs(dz)
    for k in range(h + 1, h + 18):
        x, z = px + dx * k, pz + dz * k
        if k > h + 3 and c.air(x, F + 1, z) and c.air(x + dx * 2, F + 1, z + dz * 2): break
        c.box(x - 5 * az, F - 2, z - 5 * ax, x + 5 * az, F + CEIL, z + 5 * ax, st.wall, only=lambda a: ~is_air[a])
        for w in range(-3, 4):
            c.box(x + w * az, F, z + w * ax, x + w * az, F + 3 + int(math.sqrt(max(0, 12 - w * w))), z + w * ax, AIR)
        c.box(x - 3 * az, F - 1, z - 3 * ax, x + 3 * az, F - 1, z + 3 * ax, st.floor)
    # From the level above, a balcony looks out over all of it.
    y, view = F + leg, False
    for k in range(h + 1, h + 24):
        x, z = px + dx * k, pz + dz * k
        if k > h + 2 and all(c.air(x + dx * j, y + 1, z + dz * j) for j in (0, 1, 2)): view = True; break
    if view:
        for j in range(h + 1, k + 3):
            x, z = px + dx * j, pz + dz * j
            c.box(x - 2 * az, y - 1, z - 2 * ax, x + 2 * az, y - 1, z + 2 * ax, st.floor)
            if j < k: c.box(x - 2 * az, y, z - 2 * ax, x + 2 * az, y + 3, z + 2 * ax, st.wall, only=lambda a: ~is_air[a])
            c.box(x - az, y, z - ax, x + az, y + 2, z + ax, AIR)
            if j >= k:
                for s in (-2, 2): c.set(x + s * az, y, z + s * ax, st.fence)
        c.box(x - 2 * az, y, z - 2 * ax, x + 2 * az, y, z + 2 * ax, st.fence)
    site.entrance = (ex, G, ez)
    return c.commit(), dict(kind=kind, depth=3 * leg, cavern=2 * rad, balcony=view, **info)
