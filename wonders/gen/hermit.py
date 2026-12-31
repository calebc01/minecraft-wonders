"""Hermit huts: a warm light, a small garden, and somebody's supper."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_fluid
from ..voxel import Mix, Vox
from ..world import Canvas

FLOWERS = ["poppy", "dandelion", "azure_bluet", "cornflower", "oxeye_daisy", "allium"]
ROT = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}


def wood_for(r, biome):
    for keys, w in ((("taiga", "snowy", "grove", "windswept", "peaks", "slopes"), "spruce"), (("jungle",), "jungle"), (("savanna", "badlands"), "acacia"),
                    (("birch",), "birch"), (("dark_forest", "pale"), "dark_oak"), (("mangrove", "swamp"), "mangrove"), (("cherry",), "cherry"), (("desert", "beach"), "acacia")):
        if any(k in biome for k in keys): return w
    return r.pick(["oak", "spruce", "oak"])


def hut(ctx, wood, wall, turf):
    """One room, 7 x 8, door to the south, a little porch. y = 0 is the floor you walk on."""
    r = ctx.rng
    v = Vox(r, -1, -5, -1, 7, 11, 11)
    v.box(0, -5, 0, 6, -2, 10, Mix("cobblestone*4 mossy_cobblestone*2 stone"))
    v.box(0, -1, 0, 6, -1, 10, f"{wood}_planks")
    v.box(0, 0, 0, 6, 9, 10, AIR)
    v.shell(0, 0, 0, 6, 2, 7, wall)
    v.box(0, 3, 0, 6, 3, 7, f"{wood}_planks"); v.box(1, 3, 1, 5, 3, 6, AIR)
    for x in (0, 6):
        for z in (0, 7): v.box(x, 0, z, x, 3, z, f"{wood}_log")
        v.box(x, 0, 10, x, 2, 10, f"{wood}_fence")
    for k in range(4):                                 # roof, carried out over the porch
        for x, f in ((k - 1, "east"), (7 - k, "west")):
            v.box(x, 3 + k, -1, x, 3 + k, 11, turf or f"{wood}_stairs[facing={f}]")
        if k:
            for z in (0, 7): v.box(k, 3 + k, z, 6 - k, 3 + k, z, f"{wood}_planks")
    v.box(3, 7, -1, 3, 7, 11, turf or f"{wood}_slab"); v.box(3, 6, -1, 3, 6, 11, f"{wood}_planks")
    for k in range(4):
        for x, f in ((k - 1, "east"), (7 - k, "west")):
            if turf and k: v.box(x, 2 + k, 0, x, 2 + k, 10, f"{wood}_planks", only=lambda a: a <= AIR)
    v.set(3, 0, 7, f"{wood}_door[facing=north,half=lower]"); v.set(3, 1, 7, f"{wood}_door[facing=north,half=upper]")
    for x, z in ((1, 7), (5, 7), (0, 3), (6, 4)): v.set(x, 1, z, "glass_pane")
    # Inside: bed, stove, table and the larder.
    col = r.pick(["red", "brown", "green", "blue", "gray", "yellow"])
    v.set(5, 0, 1, f"{col}_bed[facing=north,part=head]"); v.set(5, 0, 2, f"{col}_bed[facing=north,part=foot]")
    ctx.larder(v, 1, 0, 1, "south")
    v.set(2, 0, 1, "barrel[facing=up]"); v.set(2, 1, 1, f"potted_{r.pick(['poppy', 'dandelion', 'fern', 'red_mushroom', 'cactus'])}")
    v.set(1, 0, 3, "furnace[facing=east]"); v.set(1, 0, 4, "crafting_table")
    v.set(5, 0, 5, f"{wood}_fence"); v.set(5, 1, 5, f"{col}_carpet"); v.set(5, 0, 6, f"{wood}_stairs[facing=south]")
    v.box(3, 0, 3, 3, 0, 5, f"{col}_carpet")
    if r.ch(.5): ctx.lectern(v, 1, 0, 6, "north")
    else: v.box(1, 0, 6, 1, 1, 6, "bookshelf")
    v.set(3, 5, 4, "lantern[hanging=true]"); v.set(1, 2, 9, AIR)
    v.set(0, 3, 9, f"{wood}_planks"); v.set(4, 0, 8, "barrel[facing=up]") if r.ch(.4) else None
    v.set(1, 0, 8, "campfire[lit=false]") if r.ch(.2) else v.set(1, 0, 8, "composter[level=%d]" % r.i(0, 6))
    return v


def build(world, ctx, site):
    r = ctx.rng
    x, z = site.x, site.z
    c = Canvas(world, r, x - 16, z - 16, x + 16, z + 16)
    g = c.ground()
    gx, gz = x - c.o[0], z - c.o[2]
    G = int(np.median(g[gx - 5:gx + 6, gz - 5:gz + 6])) + 1
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    c.clear_plants(np.maximum(abs(X - x), abs(Z - z)) <= 7, g)
    wood = wood_for(r, site.biome)
    dry = any(k in site.biome for k in ("desert", "badlands"))
    stone = Mix("sandstone*3 packed_mud*2 mud_bricks*2") if dry else Mix("cobblestone*4 mossy_cobblestone*2 stone andesite")
    kind = r.wpick({"cabin": 3, "cottage": 2, "stilts": 4 if any(k in site.biome for k in ("swamp", "jungle", "beach")) else .5})
    wall = {"cabin": f"{wood}_log[axis=x]" if r.ch(.4) else f"{wood}_planks", "cottage": stone, "stilts": f"{wood}_planks"}[kind]
    p = hut(ctx, wood, wall, ("moss_block" if not dry else "packed_mud") if kind == "cottage" else None)
    rot = r.i(0, 3)
    fx, fz = ROT[rot]
    q = p.rotated(rot)
    x0, z0 = x - q.arr.shape[0] // 2, z - q.arr.shape[2] // 2
    c.box(x0, G, z0, x0 + q.arr.shape[0] - 1, G + 13, z0 + q.arr.shape[2] - 1, AIR)
    lift = 4 if kind == "stilts" else 0
    if lift:                                           # keep only the floor and what stands on it
        p.box(-1, -5, -1, 7, -2, 11, 0)
    c.stamp(p, x0, G + lift, z0, rot)
    wx = lambda a, b: (x + fx * a - fz * b, z + fz * a + fx * b)      # a blocks out from the door, b to the side
    if lift:
        for a in (-5, 0, 5):
            for b in (-3, 3):
                i, j = wx(a, b); c.box(i, G - 4, j, i, G + lift - 2, j, f"{wood}_log")
        i, j = wx(6, 0)
        back = {(0, 1): "south", (-1, 0): "west", (0, -1): "north", (1, 0): "east"}[(fx, fz)]
        for y in range(G, G + lift): c.set(i, y, j, f"ladder[facing={back}]")
        i2, j2 = wx(5, 0); c.box(i2, G - 1, j2, i2, G + lift - 1, j2, f"{wood}_log"); c.box(i, G + lift, j, i, G + lift + 2, j, AIR)
    top = lambda i, j: next((y for y in range(G + 5, G - 7, -1) if not c.air(i, y, j)), G - 1)
    # A path to the door, a fire to sit by, a vegetable bed.
    for a in range(6, 14):
        for b in (0, r.pick([-1, 0, 1])):
            i, j = wx(a, b); y = top(i, j)
            if abs(y - G + 1) < 3 and not (lift and a == 6): c.set(i, y, j, "coarse_dirt" if r.ch(.4) else "gravel" if not c.air(i, y - 1, j) else "cobblestone")
    s = r.pick([-1, 1])
    i, j = wx(9, 4 * s); y = top(i, j) + 1
    c.set(i, y, j, "campfire")
    for da, db in ((2, 0), (0, 2)):
        a, b = wx(9 + da, (4 + db) * s); c.set(a, top(a, b) + 1, b, f"{wood}_log[axis={'x' if (fx != 0) == (da == 0) else 'z'}]")
    crop = r.pick(["wheat", "carrots", "potatoes", "beetroots"])
    for a in range(-3, 3):
        for b in range(6, 12):
            i, j = wx(a, -b * s)
            rim = a in (-3, 2) or b in (6, 11)
            c.box(i, G - 5, j, i, G - 2, j, "dirt", only=lambda q_: is_air[q_] | is_fluid[q_])
            c.box(i, G, j, i, G + 5, j, AIR)
            if rim:
                c.set(i, G - 1, j, f"{wood}_log[axis={'x' if (fx != 0) == (b not in (6, 11)) else 'z'}]" if (a in (-3, 2)) else f"{wood}_planks")
                if a in (-3, 2) and b in (6, 11): c.box(i, G, j, i, G + 1, j, f"{wood}_fence")
            elif a == 0 and b == 8: c.set(i, G - 1, j, "water")
            else:
                c.set(i, G - 1, j, "farmland[moisture=7]")
                if r.ch(.85): c.set(i, G, j, f"{crop}[age={r.i(0, 3) if crop == 'beetroots' else r.i(2, 7)}]")
    if r.ch(.35):
        i, j = wx(-1, 5 * s); c.set(i, top(i, j) + 1, j, f"beehive[facing=south,honey_level={r.i(0, 5)}]")
    elif r.ch(.5):
        for b in range(2):
            i, j = wx(-2 + b, 5 * s); y = top(i, j) + 1; c.box(i, y, j, i, y + 1 - b, j, f"{wood}_log[axis={'x' if fx else 'z'}]")
    i, j = wx(8, 0)
    site.entrance, site.home = (i, G, j), (x, G + lift, z)
    return c.commit(), dict(kind=kind, wood=wood)
