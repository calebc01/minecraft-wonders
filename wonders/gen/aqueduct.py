"""Aqueducts: spring on a mountaintop, tiers of arches across the valley, water delivered to the city."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..styles import surface_style
from ..voxel import Mix, noise, rubble
from ..world import Canvas
from .parts import column, full


def path(aq):
    """Axis-aligned legs as lists of (x, z) from the spring to the city."""
    (x0, z0), (x1, z1), first = aq["src"], aq["dst"], aq["first"]
    sgn = lambda a, b: 1 if b >= a else -1
    if first == "x":
        p = [(x, z0) for x in range(x0, x1, sgn(x0, x1))] + [(x1, z) for z in range(z0, z1, sgn(z0, z1))]
    else:
        p = [(x0, z) for z in range(z0, z1, sgn(z0, z1))] + [(x, z1) for x in range(x0, x1, sgn(x0, x1))]
    return p


def build(world, ctx, site, st=None):
    """Drawn in short windows so that memory stays flat however long it runs."""
    r = ctx.rng
    aq = site.aqueduct
    st = st or surface_style(r, site.biome)
    P = path(aq)
    span = 11
    stop = len(P) - 6                              # the cistern owns the last few blocks
    top, end = aq["top"], aq["end"]
    bays = max(1, stop // span)
    # One level per bay so that each arcade reads as a straight course of masonry.
    lev = [round(top + (end - top) * min(1, (k + .5) / max(1, bays - 1))) for k in range(bays + 2)]
    corner = next((i for i in range(1, len(P) - 1) if (P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]) != (P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1])), None)
    breaks = set()
    for _ in range(r.i(1, 2)):
        if bays > 8 and r.wear > .7: breaks.add(r.i(4, bays - 4))
    changed, step, tallest = 0, 66, 0
    for s0 in range(0, len(P), step):
        seg = range(s0, min(len(P), s0 + step))
        xs, zs = [P[i][0] for i in seg], [P[i][1] for i in seg]
        pad = 22 if s0 == 0 else 7
        c = Canvas(world, r, min(xs) - pad, min(zs) - pad, max(xs) + pad, max(zs) + pad)
        g = c.ground()
        m = np.zeros(g.shape, bool)
        for x, z in zip(xs, zs): m[x - 4 - c.o[0]:x + 5 - c.o[0], z - 4 - c.o[2]:z + 5 - c.o[2]] = True
        if s0 == 0: spring(c, ctx, st, P[0], top, g, m)
        c.clear_plants(m & (np.hypot(*np.ogrid[c.o[0] - site.x:c.hi[0] - site.x + 1, c.o[2] - site.z:c.hi[2] - site.z + 1]) > site.R + 6), g)
        for i in seg:
            x, z = P[i]
            nx, nz = P[min(i + 1, len(P) - 1)]
            along = "x" if nz == z else "z"
            if i == len(P) - 1: along = "x" if P[i - 1][1] == z else "z"
            k = min(i // span, bays)
            D, u = lev[k], abs(i % span - span // 2)
            bend = corner is not None and abs(i - corner) <= 3
            gy = [int(g[x + (0 if along == "x" else o) - c.o[0], z + (o if along == "x" else 0) - c.o[2]]) for o in range(-2, 3)]
            low = min(gy)
            tallest = max(tallest, D - low)
            pier = u >= 4 or bend
            # A pier has one footing: the arch of a city gate under part of it is not the ground.
            foot = min(low, int(g[x - 2 - c.o[0]:x + 3 - c.o[0], z - 2 - c.o[2]:z + 3 - c.o[2]].min())) if pier else low
            broken = k in breaks and u <= 3 and not bend
            for o in range(-2, 3):
                qx, qz = (x, z + o) if along == "x" else (x + o, z)
                if i >= stop and math.hypot(qx - site.x, qz - site.z) < 4.6: continue
                put = lambda y0, y1, b: c.box(qx, y0, qz, qx, y1, qz, b)
                natural = lambda a: is_air[a]
                # Headroom where the channel cuts through a hill.
                if gy[o + 2] >= D: put(D + 1, D + 3, AIR) if abs(o) < 2 else put(D + 2, D + 2, st.wall) if gy[o + 2] > D + 2 else None
                if D + 3 < gy[o + 2] <= D + 8: put(D + 4 if abs(o) < 2 else D + 3, gy[o + 2], AIR)      # an open cutting, rather than a strip of turf left in the air
                elif gy[o + 2] > D + 8 and abs(o) < 2: put(D + 4, D + 4, st.wall)
                rr = 3.5
                rise = int(math.sqrt(max(0, rr * rr - u * u)))
                for tier in range(max(0, D - 2 - foot) // 15 + 1):      # stacked arcades, as many as it takes to reach the ground
                    ty = D - 2 - tier * 15
                    if ty < foot: break
                    if abs(o) == 2 and tier == 0: continue
                    if pier:
                        put(max(foot - 3, ty - 15), ty, st.wall if (u + abs(o)) % 3 else st.pillar) if abs(o) < 2 or tier else None
                    else:
                        deck = ty - (3 - rise) - 0
                        put(max(deck, low - 2), ty, st.wall)
                        if tier: put(ty, ty, st.trim)
                if broken:
                    put(D - 1, D + 1, AIR)
                    if o == 0:
                        c.box(qx, D - 1 - 4, qz, qx, D - 1, qz, AIR, only=lambda a: a != 0) if low < D - 6 else None
                    continue
                put(D - 1, D - 1, st.wall if abs(o) < 2 else full(st.stair))
                if abs(o) == 2: put(D, D, st.wall); put(D + 1, D + 1, st.slab + "_slab[type=bottom]") if i % 3 else put(D + 1, D + 1, st.trim)
                else:
                    put(D, D, "water")
                    if (i // span) and lev[k - 1] > D and i % span == 0 and abs(o) < 2:
                        pass
            if pier and i < stop and D - 32 > low:  # the tallest piers are buttressed at the foot
                for o in (-3, 3):
                    qx, qz = (x, z + o) if along == "x" else (x + o, z)
                    f = int(g[qx - c.o[0], qz - c.o[2]])
                    if f < D - 32: c.box(qx, f - 2, qz, qx, D - 33, qz, st.wall); c.set(qx, D - 32, qz, full(st.stair))
            if broken and u == 3:                   # water pours out of the break
                for o in (-1, 0, 1):
                    q = P[i - 1] if i % span < span // 2 else P[i + 1]
                    w = (q[0], D, q[1] + o) if along == "x" else (q[0] + o, D, q[1])
                    c.tick(*w, "water")
                if low < D - 8: rubble(c, x, low + 1, z, 4, st.rubble)
        if s0 == 0: spring_pool(c, ctx, st, P[0], top)
        changed += c.commit()
    return changed, dict(length=len(P), drop=top - end, spring=(P[0][0], top, P[0][1]), city=aq["dst"], first=aq["first"], tallest=tallest)


def spring(c, ctx, st, p, y, g, m):
    x, z = p
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    m |= np.hypot(X - x, Z - z) < 13


def spring_pool(c, ctx, st, p, y):
    """A colonnaded basin around the source."""
    x, z = p
    g = c.ground()
    mouth = [(a, b) for a in range(x - 9, x + 10) for b in range(z - 9, z + 10) if c.get(a, y, b) == B("water")]
    for a in range(x - 9, x + 10):                  # its drum goes down to the slope on every side, however steep
        for b in range(z - 9, z + 10):
            if (a - x) ** 2 + (b - z) ** 2 <= 90: c.box(a, min(int(g[a - c.o[0], b - c.o[2]]) - 2, y - 1), b, a, y - 1, b, st.wall)
    c.where((x - 9, y, z - 9, x + 9, y + 12, z + 9), lambda X, Y, Z: (X - x) ** 2 + (Z - z) ** 2 <= 90, AIR)
    c.cyl(x, z, 9, y, y, st.floor, 6); c.cyl(x, z, 6, y, y, "water"); c.cyl(x, z, 6, y - 1, y - 1, "prismarine_bricks")
    c.set(x, y - 1, z, "sea_lantern")
    for a, b in mouth: c.set(a, y, b, "water")
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        h = 8 if ctx.rng.ch(.65) else ctx.rng.i(2, 6)
        px, pz = x + round(math.cos(a) * 8), z + round(math.sin(a) * 8)
        c.box(px, y, pz, px, y + h, pz, st.pillar); c.set(px, y, pz, st.trim)
        if h == 8:
            c.box(px - 1, y + 9, pz - 1, px + 1, y + 9, pz + 1, st.trim)
    d = ctx.rng.pick([(7, 0, "west"), (-7, 0, "east"), (0, 7, "north"), (0, -7, "south")])
    ctx.chest(c, x + d[0], y + 1, z + d[1], d[2], "rich", 1)
    ctx.lectern(c, x + d[0] - d[1] // 7 * 2, y + 1, z + d[1] - d[0] // 7 * 2, d[2])
