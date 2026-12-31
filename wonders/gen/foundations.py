"""Cities worn down to their foundations: open cellars, some choked with earth that hides what was left in them."""
import math
import numpy as np
from ..blocks import AIR, B, STATES, is_air
from ..styles import surface_style, STONE
from ..voxel import Mix, noise, rubble
from ..world import Canvas
from .city import bsp, level_ground, regrow
from .parts import candles, column, full, gallery, maze, sarcophagus, skull, stairwell, tree

FILL = Mix("dirt*5 coarse_dirt*2 rooted_dirt gravel*.6")
DRY = Mix("sandstone*2 packed_mud*2 coarse_dirt")


def build(world, ctx, site):
    r = ctx.rng
    R, x, z = site.R, site.x, site.z
    m = R + 16
    c = Canvas(world, r, x - m, z - m, x + m, z + m)
    st = surface_style(r, site.biome) if r.ch(.6) else STONE()
    g, T, top = level_ground(c, x, z, R, 13, .65)
    ox, oz = c.o[0], c.o[2]
    green = STATES[top][0] == "grass_block"
    X, Z = np.ogrid[ox:ox + T.shape[0], oz:oz + T.shape[1]]
    D = np.hypot(X - x, Z - z)
    G = int(T[x - ox, z - oz]) + 1
    av, plaza = 3, 13
    lots = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            x0, x1 = sorted((x + sx * (av + 2), x + sx * R)); z0, z1 = sorted((z + sz * (av + 2), z + sz * R))
            lots += bsp(r, x0, z0, x1, z1, 10, 15, 2)
    keep = []
    for q in lots:
        far = max(math.hypot(a - x, b - z) for a in (q[0], q[2]) for b in (q[1], q[3]))
        near = math.hypot(min(max(x, q[0]), q[2]) - x, min(max(z, q[1]), q[3]) - z)
        if far < R + 2 and near > plaza - 1: keep.append(q)
    n = noise(r, T.shape, 7, 2)
    road = (D < R) & ((np.abs(X - x) <= av) | (np.abs(Z - z) <= av) | (D < plaza)) & (n < .12)
    I, J = np.nonzero(road)
    c.arr[I, T[I, J] - c.o[1], J] = st.road.sample(r, len(I))
    info = dict(foundations=0, cellars=0, filled=0)
    trees = []
    for q in keep:
        lot(c, ctx, st, q, T, info, green, trees)
    forum(c, ctx, st, x, z, G, R, info)
    # Stumps of the old city wall.
    ang = np.arctan2(np.broadcast_to(Z - z, D.shape), np.broadcast_to(X - x, D.shape))
    wn = noise(r, D.shape, 10, 2)
    gate = (np.abs(X - x) <= av + 1) | (np.abs(Z - z) <= av + 1)
    for i, j in np.argwhere((np.abs(D - R - 3) < 1.6) & ~gate & (wn > -.25)).tolist():
        c.box(i + ox, int(T[i, j]) - 1, j + oz, i + ox, int(T[i, j]) + int(max(1, wn[i, j] * 7)), j + oz, st.wall)
    regrow(c, ctx, site, T, top, R, .007)
    for a, y, b in trees:
        if c.air(a, y, b) and c.air(a, y + 6, b): tree(c, a, y, b, r.pick(["oak", "birch", "dark_oak"]))
    site.entrance, site.ground = (x, G, z), G
    return c.commit(), info


def lot(c, ctx, st, q, T, info, green, trees):
    r = ctx.rng
    x0, z0, x1, z1 = q
    area = T[x0 - c.o[0]:x1 - c.o[0] + 1, z0 - c.o[2]:z1 - c.o[2] + 1]
    G = int(np.median(area)) + 1
    if r.ch(.12): return                                # the wind took this one entirely
    info["foundations"] += 1
    c.box(x0, G, z0, x1, max(G + 3, int(area.max()) + 1), z1, AIR)
    c.box(x0, min(G - 3, int(area.min()) - 1), z0, x1, G - 2, z1, FILL if green else DRY, only=lambda a: is_air[a])
    # Footings: mostly knee-high, a few corners still standing taller than a man.
    h = noise(r, (x1 - x0 + 1, z1 - z0 + 1), 5, 2)
    for i in range(x0, x1 + 1):
        for j in range(z0, z1 + 1):
            edge = i in (x0, x1) or j in (z0, z1)
            corner = i in (x0, x1) and j in (z0, z1)
            t = h[i - x0, j - z0]
            if edge:
                k = max(0, round(t * 2.4 + .8)) + (r.i(1, 4) if corner and r.ch(.5) else 0)
                c.box(i, G - 3, j, i, G - 1, j, st.wall)
                if k: c.box(i, G, j, i, G + k - 1, j, st.pillar if corner else st.wall)
            elif t < .25:
                c.set(i, G - 1, j, st.floor)
    for s in r.shuffled([(x0 + (x1 - x0) // 2, z1), (x0 + (x1 - x0) // 2, z0)])[:1]:
        c.box(s[0] - 1, G, s[1], s[0] + 1, G + 4, s[1], AIR)      # doorstep
        c.box(s[0] - 1, G - 1, s[1], s[0] + 1, G - 1, s[1], full(st.stair))
    if r.ch(.2):                                       # a lone chimney
        a, b = x1 - 1, r.i(z0 + 2, z1 - 3)
        c.box(a, G, b, a, G + r.i(4, 8), b + 1, "bricks"); c.set(a, G, b, "campfire[lit=false,facing=west]")
    if r.ch(.68):
        cellar(c, ctx, st, x0 + 2, z0 + 2, x1 - 2, z1 - 2, G, info, green, trees)
    else:
        for _ in range(r.i(1, 2)): rubble(c, r.i(x0 + 2, x1 - 2), G, r.i(z0 + 2, z1 - 2), 2, st.rubble)
        ctx.chest(c, x0 + 2, G, z0 + 2, "south", "common", .35)
        if r.ch(.4): ctx.suspicious(c, r.i(x0 + 2, x1 - 2), G - 1, r.i(z0 + 2, z1 - 2))


def cellar(c, ctx, st, x0, z0, x1, z1, G, info, green, trees):
    """An open basement six deep with its stair still in place. Four in ten are choked with earth."""
    r = ctx.rng
    F = G - 6
    c.box(x0 - 1, F - 1, z0 - 1, x1 + 1, G - 1, z1 + 1, st.wall)
    c.box(x0, F, z0, x1, G + 1, z1, AIR)
    c.box(x0, F - 1, z0, x1, F - 1, z1, st.floor)
    info["cellars"] += 1
    mx = (x0 + x1) // 2
    if x1 - x0 >= 9:                                    # a cross wall with a doorway
        c.box(mx, F, z0, mx, F + r.i(2, 4), z1, st.wall)
        d = r.i(z0 + 2, z1 - 2)
        c.box(mx, F, d - 1, mx, G + 1, d, AIR)
    # What is left of the ground floor above.
    n = noise(r, (x1 - x0 + 1, z1 - z0 + 1), 5, 2)
    for i in range(x0 + 2, x1 + 1):
        for j in range(z0, z1 + 1):
            if n[i - x0, j - z0] > .55: c.set(i, G - 1, j, f"{st.wood}_slab[type=top]" if r.ch(.7) else f"{st.wood}_planks")
    for i in range(x0 + 3, x1, 4):
        if r.ch(.5): c.box(i, G - 2, z0, i, G - 2, z1, f"{st.wood}_log[axis=z]")
    # Chests against the walls, then the stair, which must stay clear.
    spots = r.shuffled([(i, z1, "north") for i in range(x0 + 1, x1 + 1)] + [(x1, j, "west") for j in range(z0 + 2, z1)]
                       + [(i, z0, "south") for i in range(x0 + 3, x1)])
    spots = [s for s in spots if c.air(s[0], F, s[1]) and abs(s[0] - mx) > 1]
    chests = []
    for i, j, f in spots[:r.i(1, 3)]:
        if ctx.chest(c, i, F, j, f, r.wpick({"home": 3, "common": 4, "crypt": 1, "rich": 1.2}), 1): chests.append((i, j))
    for i, j, f in spots[3:3 + r.i(2, 5)]:
        k = r.pick(["pot", "barrel", "candle", "skull", "web"])
        if k == "pot": ctx.pot(c, i, F, j)
        elif k == "candle": candles(c, i, F, j)
        elif k == "skull": skull(c, i, F, j)
        else: c.set(i, F, j, "barrel[facing=up]" if k == "barrel" else "cobweb")
    for k in range(6):
        i, j = x0, z0 + k
        c.box(i, F, j, i, G - 2 - k, j, st.wall); c.box(i, G - 1 - k, j, i, G + 3, j, AIR)
        c.set(i, G - 1 - k, j, f"{st.stair}_stairs[facing=north]")
    c.box(x0, G, z0 - 2, x0, G + 3, z0 - 1, AIR)
    if r.ch(.42):                                       # half full of the soil of centuries
        info["filled"] += 1
        h = noise(r, n.shape, 6, 2) * 2.2 + r.f(1.8, 3.2)
        for i, j in chests: h[max(0, i - x0 - 1):i - x0 + 2, max(0, j - z0 - 1):j - z0 + 2] = np.maximum(2.6, h[max(0, i - x0 - 1):i - x0 + 2, max(0, j - z0 - 1):j - z0 + 2])
        for i in range(x0, x1 + 1):
            for j in range(z0, z1 + 1):
                t = int(np.clip(round(float(h[i - x0, j - z0])), 0, 4))
                for y in range(F, F + t):
                    if c.air(i, y, j): c.set(i, y, j, FILL if green else DRY)
                if t and green and c.air(i, F + t, j) and not c.air(i, F + t - 1, j) and STATES[c.get(i, F + t - 1, j)][0].endswith("dirt"):
                    if c.air(i, F + t + 1, j) and r.ch(.6):
                        c.set(i, F + t - 1, j, "grass_block")
                        if r.ch(.45): c.set(i, F + t, j, r.pick(["short_grass", "fern", "short_grass"]))
        if green and r.ch(.5): trees.append((mx + 2, F + int(np.clip(round(float(h[mx + 2 - x0, (z1 - z0) // 2])), 0, 4)), (z0 + z1) // 2))
    elif r.ch(.15): ctx.spawner(c, x1 - 1, F, z1 - 1, "crypt")


def forum(c, ctx, st, x, z, G, R, info):
    """The old market square: broken columns round a stair to the one vault nobody robbed."""
    r = ctx.rng
    for k in range(12):
        a = k * math.pi / 6 + .26
        px, pz = x + round(math.cos(a) * 11), z + round(math.sin(a) * 11)
        t = r.i(8, 9) if r.ch(.25) else r.i(1, 5)
        c.box(px, G - 2, pz, px, G + t, pz, st.pillar); c.set(px, G, pz, st.trim)
        if t < 4 and r.ch(.5):                          # the rest of it lies where it fell
            dx, dz = r.pick([(1, 0), (-1, 0), (0, 1), (0, -1)])
            for q in range(2, r.i(4, 6)):
                if c.air(px + dx * q, G, pz + dz * q) and not c.air(px + dx * q, G - 1, pz + dz * q): c.set(px + dx * q, G, pz + dz * q, st.wall)
    y = G - 15
    P, _ = maze(c, ctx, st, x - 22, z - 22, 5, 5, 11, y, "crypt", 1, lambda a, b: math.hypot(a - x, b - z) < min(R - 6, 34), (2, 2))
    stairwell(c, x, z, y, G, 3, st.wall, st.slab, 6)
    gallery(c, x, z, y, 3, st.wall)
    c.cyl(x, z, 5, G - 1, G - 1, st.floor, 3)
    ctx.lectern(c, x + 5, G, z, "west")
    info["vault"] = len(P)
    ctx.secret = "cellar"
