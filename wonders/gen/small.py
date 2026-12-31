"""Small discoveries scattered between the great ones."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..styles import surface_style, DEEP
from ..voxel import Mix, noise, rubble
from ..world import Canvas
from .parts import building, candles, column, full, furnish, ladder_shaft, round_tower, sarcophagus, skull, statue, tree


def build(world, ctx, site):
    r = ctx.rng
    c = Canvas(world, r, site.x - 14, site.z - 14, site.x + 14, site.z + 14)
    g = c.ground()
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    D = np.hypot(X - site.x, Z - site.z)
    G = int(np.median(g[D < 6])) + 1
    st = surface_style(r, site.biome)
    kind = site.variant
    c.clear_plants(D < {"tower": 9, "stones": 11, "temple": 11, "colossus": 9, "barrow": 10, "arch": 8}.get(kind, 8), g)
    KINDS[kind](c, ctx, st, site.x, site.z, G, g)
    site.entrance = (site.x, G, site.z)
    return c.commit(), dict(kind=kind)


def ground_at(c, g, x, z):
    return int(g[x - c.o[0], z - c.o[2]]) + 1


def tower(c, ctx, st, x, z, G, g):
    r = ctx.rng
    p = round_tower(ctx, st, r.i(4, 6), r.i(3, 6), 5, r.pick(["cone", "flat"]), r.f(.2, .7), 9, (r.pick(["south", "north", "east", "west"]),), .7, r.pick(["library", "barracks", "home"]))
    c.stamp(p, x + p.o[0], G, z + p.o[2])
    rubble(c, x + r.pick([-9, 9]), ground_at(c, g, x + 9, z), z + r.i(-4, 4), 3, st.rubble)


def vault(c, ctx, st, x, z, y, size=4):
    c.box(x - size - 1, y - 2, z - size - 1, x + size + 1, y + 5, z + size + 1, st.wall)
    c.box(x - size, y, z - size, x + size, y + 3, z + size, AIR); c.box(x - size, y - 1, z - size, x + size, y - 1, z + size, st.floor)
    furnish(c, ctx, st, x - size, z - size, x + size, z + size, y, 4, "crypt", .8)
    ctx.spawner(c, x + 2, y, z - 2, "crypt", .6)
    for s in (-1, 1): sarcophagus(c, ctx, x + s * 3, y, z + 1, "z", st.pillar, st.slab + "_slab", .6)


def stones(c, ctx, st, x, z, G, g):
    r = ctx.rng
    n = r.i(8, 12)
    for k in range(n):
        a = 2 * math.pi * k / n
        px, pz = x + round(math.cos(a) * 9), z + round(math.sin(a) * 9)
        y, h = ground_at(c, g, px, pz), r.i(4, 7)
        if r.ch(.2): h = 1
        c.box(px, y - 2, pz, px + 1, y + h, pz + (k % 2), Mix("stone*3 andesite*2 mossy_cobblestone cobblestone"))
        if h > 4 and r.ch(.4): c.box(px - 1, y + h + 1, pz, px + 2, y + h + 1, pz + 1, "stone")
    c.cyl(x, z, 2, G - 1, G - 1, st.trim); c.box(x - 1, G, z, x + 1, G, z, "polished_andesite"); candles(c, x, G + 1, z)
    y = G - 12
    vault(c, ctx, st, x, z + 5, y)
    ladder_shaft(c, x, z + 3, y, ground_at(c, g, x, z + 3) - 1, st.wall)      # hatch flush with the turf, even on a slope
    ctx.hoard(c, x, y, z + 9, "north")
    ctx.suspicious(c, x + 4, ground_at(c, g, x + 4, z) - 1, z)


def temple(c, ctx, st, x, z, G, g):
    r = ctx.rng
    for k in range(3): c.box(x - 8 + k, G - 5 if k == 0 else G + k - 1, z - 10 + k, x + 8 - k, G + k, z + 10 - k, st.wall if k < 2 else st.floor)
    y = G + 3
    c.box(x - 8, y, z - 10, x + 8, y + 12, z + 10, AIR)
    hts = {}
    for px in range(x - 6, x + 7, 4):
        for pz in range(z - 8, z + 9, 4):
            if abs(px - x) == 6 or abs(pz - z) == 8:
                h = 7 if r.ch(.65) else r.i(1, 5)
                hts[(px, pz)] = h
                c.box(px, y, pz, px, y + h - 1, pz, st.pillar); c.set(px, y, pz, st.trim)
                if h == 7: c.box(px - 1, y + 7, pz - 1, px + 1, y + 7, pz + 1, full(st.slab))
    c.box(x - 2, y, z - 5, x + 2, y, z - 3, st.trim)
    ctx.hoard(c, x, y + 1, z - 4, "south") if r.ch(.5) else ctx.chest(c, x, y + 1, z - 4, "south", "rich", 1)
    ctx.lectern(c, x + 2, y + 1, z - 4, "south"); candles(c, x - 2, y + 1, z - 4)
    for _ in range(3): rubble(c, x + r.i(-6, 6), y, z + r.i(-2, 8), 2, st.rubble)


def colossus(c, ctx, st, x, z, G, g):
    r = ctx.rng
    s = statue(r, r.pick(["dwarf", "robed"]), "stone_bricks" if r.ch(.5) else st.pillar, st.trim, "polished_andesite", "glowstone")
    from ..voxel import ruin
    ruin(s, r.f(.1, .45), 0, 6)
    c.box(x - 7, G - 5, z - 6, x + 7, G - 1, z + 7, st.wall)
    c.stamp(s, x - 6, G, z - 5, r.i(0, 1) * 2)
    y = G - 10
    vault(c, ctx, st, x, z + 6, y, 3)            # hatch hidden in the paving before its feet
    ladder_shaft(c, x, z + 7, y, G - 1, st.wall)
    c.box(x - 3, G, z + 6, x + 3, G + 8, z + 11, AIR)
    ctx.chest(c, x + 2, y, z + 9, "north", "rich", 1)


def barrow(c, ctx, st, x, z, G, g):
    r = ctx.rng
    c.where((x - 9, G - 1, z - 9, x + 9, G + 6, z + 9), lambda X, Y, Z: ((X - x) / 9) ** 2 + ((Z - z) / 9) ** 2 + ((Y - G + 1) / 6.5) ** 2 <= 1, "grass_block" if st.moss else "sandstone")
    c.where((x - 9, G - 1, z - 9, x + 9, G + 5, z + 9), lambda X, Y, Z: ((X - x) / 8.5) ** 2 + ((Z - z) / 8.5) ** 2 + ((Y - G + 1) / 5.4) ** 2 <= 1, "dirt" if st.moss else "sandstone")
    c.box(x - 3, G - 2, z - 3, x + 3, G + 3, z + 3, st.wall); c.box(x - 2, G - 1, z - 2, x + 2, G + 2, z + 2, AIR)
    c.box(x - 2, G - 1, z + 3, x + 2, G + 3, z + 10, st.wall, only=lambda a: ~is_air[a]); c.box(x, G, z + 3, x, G + 2, z + 11, AIR)
    c.box(x - 2, G - 1, z - 2, x + 2, G - 1, z + 2, st.floor)
    y = G                                        # follow the ground out of the mound
    for k in range(9, 14):
        gy = ground_at(c, g, x, z + k)
        y += (gy > y) - (gy < y)
        c.set(x, y - 1, z + k, st.road); c.box(x, y, z + k, x, max(y + 2, gy + 1), z + k, AIR)
    if gy > y + 1:                               # dug into a steep slope: climb out by ladder
        c.box(x, y, z + 14, x, gy - 1, z + 14, st.wall)
        for k in range(y, gy): c.set(x, k, z + 13, "ladder[facing=north]")
    sarcophagus(c, ctx, x, G, z - 1, "x", st.pillar, st.slab + "_slab", 1)
    ctx.chest(c, x + 2, G, z + 1, "west", "crypt", .8); skull(c, x - 2, G, z + 1); ctx.spawner(c, x - 2, G, z - 2, "crypt", .5)


def bridge(c, ctx, st, x, z, G, g):
    """A lone triumphal arch over a road that is no longer there."""
    r = ctx.rng
    for a in range(-7, 8):
        for y in range(-4, 14):
            hole = abs(a) <= 3 and 0 <= y < 6 + math.sqrt(max(0, 12.2 - a * a)) or (abs(abs(a) - 6) < 1 and 2 <= y < 5)
            if not hole and not (y > 10 and r.ch(.35)):
                for b in range(-2, 3): c.set(x + a, G + y, z + b, st.trim if y in (0, 9) else st.wall)
            elif y >= 0:
                for b in range(-2, 3): c.set(x + a, G + y, z + b, AIR)
    for b in range(-12, 13):
        for a in range(-2, 3):
            if r.ch(.55): c.set(x + a, ground_at(c, g, x + a, z + b) - 1, z + b, st.road)
    ctx.chest(c, x + 6, G + 2, z, "south", "common", 1); ctx.suspicious(c, x + 1, G - 1, z + 1)


KINDS = {"tower": tower, "stones": stones, "temple": temple, "colossus": colossus, "barrow": barrow, "arch": bridge}
