"""Abandoned cities: walls, streets, towers, sky-bridges, a cathedral and catacombs beneath."""
import math
import numpy as np
from scipy import ndimage as ndi
from ..blocks import AIR, B, STATES, is_air, is_full
from ..styles import surface_style, STONE, WHITE, TUFF, BRICK, DEEP, BLACK
from ..voxel import Mix, Vox, arch, helix, noise, overgrow, rubble, ruin
from ..world import Canvas
from . import pieces
from .decay import hollow, unhang, weather
from .scars import crater
from .parts import (gallery, building, candles, cathedral, column, full, ladder_shaft, lantern, maze, round_tower, stairwell,
                    statue, tree)

DIRT = Mix("dirt*4 coarse_dirt")


def bsp(rng, x0, z0, x1, z1, lo, hi, gap=3):
    """Split a block of land into building lots separated by alleys."""
    w, d = x1 - x0 + 1, z1 - z0 + 1
    if (w <= hi and d <= hi and (max(w, d) < 2 * lo + gap or rng.ch(.6))) or max(w, d) < 2 * lo + gap:
        return [(x0, z0, x1, z1)] if min(w, d) >= lo - 1 else []
    if w >= d:
        c = x0 + rng.i(lo, w - lo - gap)
        return bsp(rng, x0, z0, c - 1, z1, lo, hi, gap) + bsp(rng, c + gap, z0, x1, z1, lo, hi, gap)
    c = z0 + rng.i(lo, d - lo - gap)
    return bsp(rng, x0, z0, x1, c - 1, lo, hi, gap) + bsp(rng, x0, c + gap, x1, z1, lo, hi, gap)


def trim_lot(q, cx, cz, R, inner, least=9):
    """Cut a lot back until it lies between the plaza and the wall, or None if too little of it is left to build on."""
    x0, z0, x1, z1 = q
    while x1 - x0 + 1 >= least and z1 - z0 + 1 >= least:
        ax, az = max(abs(x0 - cx), abs(x1 - cx)), max(abs(z0 - cz), abs(z1 - cz))
        if math.hypot(ax, az) >= R:                                    # over the wall: give up a strip from the longer side
            if x1 - x0 >= z1 - z0:
                if x1 > cx: x1 -= 1
                else: x0 += 1
            elif z1 > cz: z1 -= 1
            else: z0 += 1
        elif math.hypot(min(max(cx, x0), x1) - cx, min(max(cz, z0), z1) - cz) <= inner:
            if x1 - x0 >= z1 - z0:
                if x1 > cx: x0 += 1
                else: x1 -= 1
            elif z1 > cz: z0 += 1
            else: z1 -= 1
        else: return x0, z0, x1, z1
    return None


def lay_city(c, ctx, cx, cz, R, T, st, walls=True, deep=False, ceiling=None, plaza_kind="cathedral", lot=(11, 21), slack=-6):
    """Build streets and buildings over the target height map T (y of the street surface block)."""
    r = ctx.rng
    ox, oz = c.o[0], c.o[2]
    nx, nz = T.shape
    X, Z = np.ogrid[ox:ox + nx, oz:oz + nz]
    D = np.hypot(X - cx, Z - cz)
    lv = lambda x, z: int(T[min(max(x - ox, 0), nx - 1), min(max(z - oz, 0), nz - 1)])
    stock = pieces.Stock(r, ctx.site.biome, deep)
    ctx.site.quiet = quiet = []                                    # nobody moves into these
    hell = ctx.site.kind == "nether"
    if hell: from . import nether
    second = r.pick(nether.LOOKS[ctx.site.power] if hell else [STONE, TUFF, WHITE, BRICK] if not deep else [BLACK, DEEP])()
    if deep:
        st.light = "lantern"; second.light = "lantern"
    av, plaza = 4, (17 if R > 70 else 14)
    road = (D < R) & ((np.abs(X - cx) <= av) | (np.abs(Z - cz) <= av) | (D < plaza + 3) | (np.abs(D - R * .62) < 2.2) | (D > R - 9))
    lots = []
    a, b = av + 2, R - 8
    for sx in (-1, 1):
        for sz in (-1, 1):
            x0, x1 = sorted((cx + sx * a, cx + sx * b)); z0, z1 = sorted((cz + sz * a, cz + sz * b))
            lots += bsp(r, x0, z0, x1, z1, *lot)
    keep = []
    for q in lots:
        q = trim_lot(q, cx, cz, R + slack, plaza + 2)
        if q: keep.append(q)
    lots = keep
    # Alleys: everything inside the city that is not a lot gets partly paved.
    lotm = np.zeros(T.shape, bool)
    for x0, z0, x1, z1 in lots:
        lotm[x0 - ox:x1 - ox + 1, z0 - oz:z1 - oz + 1] = True
    n = noise(r, T.shape, 8, 2)
    pave = (road & (n < .7)) | ((D < R - 2) & ~lotm & (n < .25))
    I, J = np.nonzero(pave)
    c.arr[I, T[I, J] - c.o[1], J] = st.road.sample(r, len(I))
    # The centrepiece.
    info = dict(buildings=0, towers=0, traditions=stock.likes)
    tower_tops = []
    crypt = None
    # The cathedral or ziggurat takes over the northern avenue; keep lots clear of it.
    if plaza_kind == "cathedral":
        nave, aisle, bl = (r.pick([11, 13]), r.pick([6, 7]), 8) if R >= 62 else (9, 5, 6)
        room = R - plaza - nave // 2 - 15                 # it must stand inside the walls
        bays = max(3, min(r.i(4, 5), room // bl))
        great = nether.gate if hell else pieces.centre(r, stock)
        if great:
            p, hw, L, rn, _ = great(ctx, st, int(math.sqrt((R - 4) ** 2 - 17 ** 2)) - plaza - 13)
            info["great"] = great.__name__
        else: p, hw, L, rn = cathedral(ctx, st, nave, aisle, bays, bl, r.i(12, 16), r.f(.18, .38))
        rot = 0
        gz = cz - plaza - 4 - L                         # south front faces the plaza
        G = lv(cx, gz + L) + 1
        box = (cx - hw - 7, gz - rn - 5, cx + hw + 7, gz + L + 5)
        lots = [q for q in lots if q[0] > box[2] or q[2] < box[0] or q[1] > box[3] or q[3] < box[1]]
        c.box(box[0], G, box[1], box[2], G + 12, box[3], AIR)
        c.stamp(p, cx + p.o[0], G, gz + p.o[2])
        crypt = (cx, gz - 2, G)
        info["cathedral"] = f"{2 * hw + 1}x{L}"
        quiet.append((cx - hw - 6, gz - rn - 4, cx + hw + 6, gz + L + 4))
    elif plaza_kind == "ziggurat":
        gz = cz - plaza - 14
        G = lv(cx, gz) + 1
        s = min(19, R // 3)
        box = (cx - s - 1, gz - s - 1, cx + s + 1, gz + s + 1)
        lots = [q for q in lots if q[0] > box[2] or q[2] < box[0] or q[1] > box[3] or q[3] < box[1]]
        k = 0
        while s - k * 4 > 5:
            e = s - k * 4
            c.box(cx - e, G + k * 5, gz - e, cx + e, G + k * 5 + 4, gz + e, st.wall)
            c.shell(cx - e, G + k * 5 + 4, gz - e, cx + e, G + k * 5 + 4, gz + e, st.trim)
            for q in (-e, 0, e): c.box(cx + q, G + k * 5, gz + e, cx + q, G + k * 5 + 5, gz + e, st.pillar)
            k += 1
        H = k * 5
        for j in range(H):
            zz = max(gz + 3, gz + s + 1 - round(j * (s - 4) / H)) if H > s else gz + s - j
            c.box(cx - 2, G + j, zz, cx + 2, G + H + 6, zz, AIR); c.box(cx - 2, G, zz, cx + 2, G + j - 1, zz, st.wall)
            c.box(cx - 2, G + j, zz, cx + 2, G + j, zz, f"{st.stair}_stairs[facing=north]")
        for qx in (-3, 3):
            for qz in (-3, 3): column(c, cx + qx, gz + qz, G + H, G + H + 7, st.pillar, st.trim, 0)
        c.box(cx - 4, G + H + 8, gz - 4, cx + 4, G + H + 8, gz + 4, full(st.roof)); c.box(cx - 3, G + H + 9, gz - 3, cx + 3, G + H + 9, gz + 3, st.trim)
        c.set(cx, G + H + 7, gz, "sea_lantern")
        ctx.hoard(c, cx, G + H, gz, "south"); ctx.spawner(c, cx, G + H, gz - 2, "hall", 1)
        c.box(cx - 5, G, gz - 5, cx + 5, G + 3, gz + 5, AIR); ctx.hoard(c, cx, G, gz - 4, "south")     # sealed burial chamber
        ctx.chest(c, cx - 4, G, gz, "east", "rich", 1); ctx.chest(c, cx + 4, G, gz, "west", "rich", 1); ctx.spawner(c, cx, G, gz, "crypt", 1)
        ctx.secret = "ziggurat"
        info["ziggurat"] = 2 * s + 1
    # Fountain at the crossing.
    G = lv(cx, cz) + 1
    if ctx.site.kind != "city" or not getattr(ctx.site, "aqueduct", None):
        c.cyl(cx, cz, 6, G - 2, G - 1, st.wall); c.cyl(cx, cz, 6, G, G, full(st.slab), 5); c.cyl(cx, cz, 5, G - 1, G - 1, "water" if not (deep or hell) else "lava")
        k = r.pick(["robed", "dwarf"] if deep else ["robed", "sentinel", "winged", "seated", "rider", "column", "obelisk", "head"])
        if k in ("robed", "dwarf"): s = pieces.centred(statue(r, k, st.pillar, st.trim, "polished_andesite" if not deep else "polished_tuff"))
        elif k == "column": s = pieces.victory_column(ctx, st, 9, 9)
        elif k == "obelisk": s = pieces.obelisk(ctx, st, 9, 9)
        else: s = pieces.FIGURES[k](ctx, st, st.pillar, r.pick(["polished_andesite", "smooth_stone", "calcite"]))
        c.box(cx - 4, G - 1, cz - 4, cx + 4, G - 1, cz + 4, st.wall)
        c.stamp(s, cx + s.o[0], G, cz + s.o[2])
        info["plaza"] = k
    # Buildings.
    order, taken = r.shuffled(lots), []
    most = max(3, int(len(lots) * .34))
    great = 99 if deep else r.i(7, 10) if r.ch(.14) else r.wpick({1: 3, 2: 4, 3: 2})       # towers that stand out from afar: few, so that they mean something
    aged, saplings = getattr(ctx.site, "aged", False), []
    if aged:                                                               # nobody has lived here for an age: most of it is down to the footings
        from . import foundations
        info.update(aged=True, foundations=0, cellars=0, filled=0); great = r.i(0, 1)
        green = STATES[c.get(cx, lv(cx, cz + R + 6), cz + R + 6)][0] == "grass_block"
    for x0, z0, x1, z1 in order:
        w, d = x1 - x0 + 1, z1 - z0 + 1
        if aged and r.ch(.62):
            foundations.lot(c, ctx, second if r.ch(.22) else st, (x0, z0, x1, z1), T, info, green, saplings)
            taken.append((x0, z0, x1, z1)); most += 1
            continue
        mx, mz = (x0 + x1) // 2, (z0 + z1) // 2
        dist = math.hypot(mx - cx, mz - cz) / R
        s = second if r.ch(.22) else st
        area = T[x0 - ox:x1 - ox + 1, z0 - oz:z1 - oz + 1]
        G = int(np.median(area)) + 1
        c.box(x0, G, z0, x1, max(G, int(area.max()) + 1), z1, AIR)
        # Face the nearest avenue.
        if abs(mx - cx) < abs(mz - cz): rot = 1 if mx > cx else 3
        else: rot = 2 if mz > cz else 0
        u = r.f()
        decay = r.f(.1, .5) + .25 * dist
        if r.wear < .5: u = max(u, .2) if u >= .10 else u              # no heaps of rubble where people live
        if ceiling is not None: room = ceiling - G - 4 - int(18 * dist ** 2)
        else: room = 90
        W, L = (w - 2, d - 2) if rot % 2 == 0 else (d - 2, w - 2)
        if len(taken) < most and r.ch(.42):                                # something grander than a house
            name = stock.draw(min(W, 21), min(L, 21))
            p = pieces.make(name, ctx, s if r.ch(.8) else second, min(W, 21), min(L, 21)) if name else None
            if p is not None and pieces.height(p) < room:
                q = p.rotated(rot)
                c.stamp(p, mx - q.arr.shape[0] // 2, G, mz - q.arr.shape[2] // 2, rot)
                taken.append((x0, z0, x1, z1)); info.setdefault("pieces", []).append(name)
                if pieces.CATALOGUE[name][3] != "civic": quiet.append((x0, z0, x1, z1))
                continue
        if u < .10 and not deep:                                           # garden gone wild
            for _ in range(r.i(2, 4)):
                at = r.i(x0 + 2, x1 - 2), G, r.i(z0 + 2, z1 - 2)
                nether.fungus(c, *at, ctx.site.power == "wither") if hell else tree(c, *at, r.pick(["oak", "oak", "dark_oak"]))
            c.shell(x0, G, z0, x1, G, z1, s.fence)
            if r.ch(.5): ctx.suspicious(c, mx, G - 1, mz)
            ctx.chest(c, mx + 1, G, mz + 1, "south", "common", .4)
            continue
        if u < .17:                                                        # nothing but rubble
            for _ in range(3): rubble(c, r.i(x0 + 2, x1 - 2), G, r.i(z0 + 2, z1 - 2), r.i(2, 5), s.rubble)
            c.box(x0 + 1, G, z0 + 1, x0 + 1, G + r.i(1, 5), z1 - 2, s.wall)
            ctx.chest(c, mx, G, mz, "south", "common", .6)
            continue
        tall = min(W, L) >= 9 and (u < .30 + .45 * (1 - dist)) and room > 26
        if tall:
            e = min(W, L, 13); e -= (e + 1) % 2
            fl = min(r.i(5, 8) + int(5 * (1 - dist)), (room - e) // 5)
            if fl < 4: tall = False
            elif great > 0 and r.ch(1 if deep else .5): great -= 1
            elif r.ch(.4): fl, e = 4, min(e, 9)                                          # a stub of a tower, just above the rooftops
            else: tall = False
        if tall:
            p = building(ctx, s, e, e, fl, 5, r.wpick({"spire": 4, "flat": 3, "dome": 2} if fl > 4 or deep else {"flat": 4, "dome": 1}), r.pick(["home", "library", "barracks"]), decay * .75, 4, 6, r.ch(.6), .85 if deep else .4, .45)
            tower_tops.append((mx, mz, G, fl, e))
            info["towers"] += 1
        else:
            W2, L2 = min(W, 19), min(L, 19)
            fl = max(1, min(r.wpick({2: 4, 3: 4, 4: 2}), room // 7))
            kind = r.wpick({"home": 6, "smith": 1.5, "library": 1.2, "barracks": 1, "hall": 1})
            roof = r.wpick({"gable": 6, "flat": 3, "dome": 1 if abs(W2 - L2) < 4 else 0.01})
            p = building(ctx, s, W2, L2, fl, 5, roof, kind, decay, r.pick([4, 4, 5]), 6, min(W2, L2) > 13 and r.ch(.6), .8 if deep else .35, .5)
        q = p.rotated(rot)
        c.stamp(p, mx - q.arr.shape[0] // 2, G, mz - q.arr.shape[2] // 2, rot)
        info["buildings"] += 1
    # Street lamps: a few still burn.
    for k in range(plaza + 2, R - 8, 9):
        for ex, ez in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for s in (-1, 1):
                x, z = cx + ex * k + ez * s * av, cz + ez * k + ex * s * av
                g = lv(x, z) + 1
                if c.air(x, g, z) and c.air(x, g + 4, z) and r.ch(.8):
                    c.set(x, g, z, st.trim); c.box(x, g + 1, z, x, g + 3, z, st.fence)
                    if r.ch(.85 if deep else 0 if aged else .45): c.set(x, g + 4, z, "lantern")
    for x, y, z in saplings:
        if c.air(x, y, z) and c.air(x, y + 6, z): tree(c, x, y, z, r.pick(["oak", "birch", "dark_oak"]))
    # Sky-bridges between neighbouring towers.
    nb = 0
    for i, (x0, z0, g0, f0, e0) in enumerate(tower_tops):
        for x1, z1, g1, f1, e1 in tower_tops[i + 1:]:
            if nb >= 6: break
            for ax in "xz":
                p0, p1, q0, q1 = (x0, x1, z0, z1) if ax == "x" else (z0, z1, x0, x1)
                if abs(q0 - q1) <= 3 and 14 < abs(p0 - p1) < 48 and r.ch(.8):
                    y = min(g0 + (f0 - 2) * 5, g1 + (f1 - 2) * 5)
                    y = g0 + ((y - g0) // 5) * 5
                    lo, hi = min(p0, p1) + e0 // 2 - 1, max(p0, p1) - e1 // 2 + 1
                    m, q = (lo + hi) / 2, (q0 + q1) // 2
                    for t in range(lo, hi + 1):
                        dep = 1 + int(5 * abs((t - m) / ((hi - lo) / 2)) ** 3)
                        for o in (-1, 0, 1):
                            if o and r.ch(.08): continue
                            f = (lambda yy, b_: c.set(t, yy, q + o, b_)) if ax == "x" else (lambda yy, b_: c.set(q + o, yy, t, b_))
                            for k in range(dep): f(y - 1 - k, st.wall)
                            for k in range(3): f(y + k, AIR)
                            if o and abs(t - m) < (hi - lo) / 2 - 2 and r.ch(.7): f(y, st.fence)
                    nb += 1
    info["bridges"] = nb
    # Arches spanning the avenues.
    for s in (-1, 1):
        for k in (.42, .72):
            if r.ch(.8):
                z = cz + int(s * R * k)
                if s < 0 and plaza_kind != "none": continue
                g = lv(cx, z) + 1
                street_arch(c, ctx, st, "x", cx, z, av, g)
            if r.ch(.8):
                x = cx + int(s * R * k)
                street_arch(c, ctx, st, "z", cz, x, av, lv(x, cz) + 1)
    if walls:
        city_wall(c, ctx, st, cx, cz, R, T, D, X, Z, av, lv)
    lots = [q for q in lots if q not in taken]                         # no secret hatch in the middle of a tomb
    return dict(info=info, lots=lots, crypt=crypt, plaza=plaza, style=st, towers=tower_tops)


def street_arch(c, ctx, st, axis, mid, at, av, g):
    r, h = av, 6
    put = (lambda a, y, b, m: c.set(mid + a, y, at + b, m)) if axis == "x" else (lambda a, y, b, m: c.set(at + b, y, mid + a, m))
    broken = ctx.rng.ch(.3 * ctx.rng.wear)
    look = ctx.rng.pick(["round", "round", "pointed", "gate", "double"])
    if look != "round": return other_arch(put, ctx.rng, st, look, r, h, g, broken)
    for a in range(-r - 2, r + 3):
        for y in range(-1, h + r + 4):
            hole = abs(a) <= r and y >= 0 and y < h + math.sqrt(max(0, (r + .5) ** 2 - a * a))
            if hole: continue
            if broken and abs(a) < 3 and y > h: continue
            for b in (-1, 0, 1):
                edge = abs(a) <= r + 1 and y < h + math.sqrt(max(0, (r + 1.9) ** 2 - a * a)) and y >= 0
                put(a, g + y, b, st.trim if edge and b == 0 else st.wall)
    if not broken:
        for a in range(-r - 2, r + 3, 2): put(a, g + h + r + 4, 0, st.fence)


def other_arch(put, rng, st, look, r, h, g, broken):
    """More ways of getting over a street."""
    if look == "gate":                                                  # posts and two beams, the upper one roofed
        for s in (-1, 1):
            for y in range(-1, h + 5): put(s * (r + 1), g + y, 0, st.pillar if y else st.trim)
        if broken: return
        for a in range(-r - 3, r + 4):
            put(a, g + h + 4, 0, st.trim)
            for b in (-1, 0, 1): put(a, g + h + 5, b, full(st.roof) if b == 0 else st.roof + "_slab")
            if abs(a) <= r + 1: put(a, g + h + 2, 0, full(st.stair))
        for a in (-2, 2): put(a, g + h + 3, 0, st.fence)
        return
    top = h + r + (3 if look == "pointed" else 8)
    for a in range(-r - 2, r + 3):
        for y in range(-1, top + 1):
            rise = h - 1 + (r + 1 - abs(a)) * 1.25 if look == "pointed" else h + math.sqrt(max(0, (r + .5) ** 2 - a * a))
            if abs(a) <= r and 0 <= y < rise: continue
            if look == "pointed" and y > h + 1 + (r + 2 - abs(a)) * 1.25 + 1: continue
            if look == "double" and h + r + 2 <= y < top - 1 and abs(a) % 3 != 1 and abs(a) < r + 2: continue      # a gallery of little openings above
            if broken and abs(a) < 3 and y > h: continue
            for b in (-1, 0, 1): put(a, g + y, b, st.trim if b == 0 and (y == top or abs(a) <= r and y < rise + 1.3) else st.wall)
    if not broken: put(0, g + top + 1, 0, "lantern" if rng.ch(.5) else st.fence)


def city_wall(c, ctx, st, cx, cz, R, T, D, X, Z, av, lv):
    r = ctx.rng
    ox, oz = c.o[0], c.o[2]
    ang = np.arctan2(np.broadcast_to(Z - cz, D.shape), np.broadcast_to(X - cx, D.shape))
    # Wall-walk height: smooth, stepped version of the terrain along the circle.
    N = 360
    prof = np.array([lv(cx + round(math.cos(a) * R), cz + round(math.sin(a) * R)) for a in np.linspace(-math.pi, math.pi, N, endpoint=False)], float)
    prof = np.round(ndi.gaussian_filter1d(prof, 9, mode="wrap") / 2) * 2
    H = prof[np.clip(((ang + math.pi) / (2 * math.pi) * N).astype(int), 0, N - 1)].astype(int) + r.i(10, 13)
    bite = noise(r, D.shape, 16, 2)
    ruinh = np.where(bite > .42, ((bite - .42) * 26 * (r.wear if r.wear > .5 else 0)).astype(int), 0)
    top = H - ruinh
    Y = np.arange(c.arr.shape[1])[None, :, None] + c.o[1]
    body = (np.abs(D - R) <= 2.3)[:, None, :] & (Y <= top[:, None, :]) & (Y > T[:, None, :] - 7)
    c.arr[body] = st.wall.sample(r, int(body.sum()))
    para = ((D > R + 1.3) & (D <= R + 2.3) & (ruinh == 0))[:, None, :] & (Y == H[:, None, :] + 1)
    mer = ((D > R + 1.3) & (D <= R + 2.3) & (ruinh == 0) & (np.floor(ang * R / 2) % 2 == 0))[:, None, :] & (Y == H[:, None, :] + 2)
    c.arr[para | mer] = B(full(st.stair))
    band = (np.abs(D - R) > 1.7) & (np.abs(D - R) <= 2.6)
    c.arr[band[:, None, :] & (Y == H[:, None, :] - 1) & (Y <= top[:, None, :])] = B(st.trim)
    n = max(8, int(2 * math.pi * R / 34) // 4 * 4)
    for k in range(n):
        if k % (n // 4) == 0: continue
        a = 2 * math.pi * k / n
        x, z = cx + round(math.cos(a) * R), cz + round(math.sin(a) * R)
        g = lv(x, z) + 1
        inward = ("west" if math.cos(a) > 0 else "east") if abs(math.cos(a)) > abs(math.sin(a)) else ("north" if math.sin(a) > 0 else "south")
        p = round_tower(ctx, st, 5, r.i(3, 4), 5, r.pick(["cone", "flat", "flat"]), r.f(.15, .5), 10, (inward,), .5)
        c.stamp(p, x + p.o[0], g, z + p.o[2])
    for ex, ez in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        x, z = cx + ex * R, cz + ez * R
        g = lv(x, z) + 1
        for s in (-1, 1):
            p = building(ctx, st, 9, 9, r.i(3, 4), 5, r.pick(["flat", "spire"]), "barracks", r.f(.1, .4), 4, 8, True, .4, .5)
            rot = {(1, 0): 1, (-1, 0): 3, (0, 1): 2, (0, -1): 0}[(ex, ez)]
            q = p.rotated(rot)
            tx, tz = x + (s * 9 if ez else 0), z + (s * 9 if ex else 0)
            c.stamp(p, tx - q.arr.shape[0] // 2, g, tz - q.arr.shape[2] // 2, rot)
        for k in range(-4, 5):                      # the gate passage itself
            px, pz = x + ex * k, z + ez * k
            c.box(px - 4 * abs(ez), g + 9, pz - 4 * abs(ex), px + 4 * abs(ez), g + 15, pz + 4 * abs(ex), st.wall)
            c.box(px - 4 * abs(ez), g - 6, pz - 4 * abs(ex), px + 4 * abs(ez), g - 1, pz + 4 * abs(ex), st.road)
            for w in range(-4, 5):
                h = 5 + int(math.sqrt(max(0, 17 - w * w)))
                c.box(px + w * abs(ez), g, pz + w * abs(ex), px + w * abs(ez), g + h, pz + w * abs(ex), AIR)
        for w in range(-4, 5):                      # portcullis, half raised
            c.box(x + w * abs(ez), g + 5, z + w * abs(ex), x + w * abs(ez), g + 9, z + w * abs(ex), "iron_bars", only=lambda a: a == AIR)


def level_ground(c, cx, cz, R, blend, keep=.45, sigma=9):
    """Smooth the terrain into gentle city ground. Returns the new surface height map."""
    g = c.ground()
    ox, oz = c.o[0], c.o[2]
    X, Z = np.ogrid[ox:ox + g.shape[0], oz:oz + g.shape[1]]
    D = np.hypot(X - cx, Z - cz)
    med = float(np.median(g[D < R]))
    s = ndi.gaussian_filter(g.astype(float), sigma)
    t = med + (s - med) * keep
    w = np.clip((R + blend - D) / blend, 0, 1)
    w = w * w * (3 - 2 * w)
    T = np.round(g * (1 - w) + t * w).astype(np.int32)
    m = w > 0
    c.clear_plants(m, g)
    surf_ids = c.orig[np.arange(g.shape[0])[:, None], g - c.o[1], np.arange(g.shape[1])[None, :]]
    vals, cnt = np.unique(surf_ids[D < R], return_counts=True)
    cand = [(k, int(i)) for i, k in zip(vals, cnt) if STATES[int(i)][0] in
            ("grass_block", "sand", "red_sand", "podzol", "snow_block", "coarse_dirt", "terracotta", "mycelium", "moss_block", "stone", "gravel")]
    top = max(cand)[1] if cand else B("grass_block")
    if STATES[top][0] in ("grass_block", "podzol"): top = B("grass_block")
    sub = {"sand": "sandstone", "red_sand": "red_sandstone", "terracotta": "terracotta", "stone": "stone"}.get(STATES[top][0], "dirt")
    Y = np.arange(c.arr.shape[1])[None, :, None] + c.o[1]
    M, G3, T3 = m[:, None, :], g[:, None, :], T[:, None, :]
    hi = int(max(g[m].max(), T[m].max())) + 2
    lo = int(min(g[m].min(), T[m].min())) - 4
    sl = np.s_[:, lo - c.o[1]:hi - c.o[1] + 1, :]
    a, Ys = c.arr[sl], Y[:, lo - c.o[1]:hi - c.o[1] + 1, :]
    a[M & (Ys > T3) & (Ys <= np.maximum(G3, T3) + 1)] = AIR
    from ..blocks import is_fluid
    a[M & (Ys > T3) & is_fluid[a] & (D[:, None, :] < R + 4)] = AIR
    a[M & (Ys <= T3 - 1) & (Ys > G3 - 1)] = B(sub)
    wet = M & (Ys <= T3 - 1) & is_fluid[a] & (D[:, None, :] < R + 4)
    a[wet] = B(sub)
    changed = m & ((T != g) | (D < R))
    ii, jj = np.nonzero(changed)
    c.arr[ii, T[ii, jj] - c.o[1], jj] = top
    return g, T, top


def catacombs(c, ctx, st, cx, cz, R, G, crypt, lots):
    """Two-level labyrinth below the streets with one honest entrance and several secret ones."""
    r = ctx.rng
    cell = 11
    n = min(11, (2 * R - 14) // cell)
    y = G - 17
    gx, gz = cx - (n // 2) * cell, cz - (n // 2) * cell
    if crypt:
        ex, ez, eg = crypt
        gx = ex - round((ex - gx) / cell) * cell
        gz = ez - round((ez - gz) / cell) * cell
        start = ((ex - gx) // cell, (ez - gz) // cell)
    else:
        start = (n // 2, n // 2)
    inside = lambda x, z: math.hypot(x - cx, z - cz) < R - 4
    low = DEEP() if r.ch(.5) else st
    P, ends = maze(c, ctx, st, gx, gz, n, n, cell, y, "crypt", r.i(2, 3), inside, start)
    # A deeper, smaller level reached from a far node.
    far = max(P, key=lambda k: abs(k[0] - start[0]) + abs(k[1] - start[1]))
    y2 = y - 14
    if y2 > -52:
        fx, fz = P[far]
        m = max(3, n // 2)
        i0 = min(max(far[0] - m // 2, 0), n - m); j0 = min(max(far[1] - m // 2, 0), n - m)
        P2, _ = maze(c, ctx, low, gx + i0 * cell, gz + j0 * cell, m, m, cell, y2, "crypt", 1, inside, (far[0] - i0, far[1] - j0), 5)
        stairwell(c, fx, fz, y2, y, 3, low.wall, low.slab, 6)
        gallery(c, fx, fz, y2, 3, low.wall); gallery(c, fx, fz, y, 3, st.wall)
    if crypt:                                   # stair behind the altar
        stairwell(c, ex, ez, y, eg, 3, st.wall, st.slab, 6)
        gallery(c, ex, ez, y, 3, st.wall)
    hatches = 0
    nodes = r.shuffled([p for k, p in P.items() if k != start])
    for x, z in nodes:                          # hidden ladders inside houses
        if hatches >= 4: break
        for x0, z0, x1, z1 in lots:
            if x0 + 3 < x < x1 - 3 and z0 + 3 < z < z1 - 3:
                f = next((yy for yy in range(G + 2, G - 8, -1) if c.air(x, yy + 1, z) and not c.air(x, yy, z)
                          and is_full[c.get(x, yy, z)]), None)
                if f is None or f > G + 2: continue
                ladder_shaft(c, x, z, y, f, st.wall)
                c.set(x, f + 1, z, AIR)
                hatches += 1
                break
    return dict(crypt=[int(v) for v in crypt] if crypt else None, level=y, nodes=len(P), hatches=hatches, depth=17 + (14 if y2 > -52 else 0))


def build(world, ctx, site):
    r = ctx.rng
    R = site.R
    m = R + 16
    c = Canvas(world, r, site.x - m, site.z - m, site.x + m, site.z + m)
    st = surface_style(r, site.biome)
    g, T, top = level_ground(c, site.x, site.z, R, 13)
    G = int(T[site.x - c.o[0], site.z - c.o[2]]) + 1
    ctx.secret = r.pick(["altar",
                         "hatch"])
    out = lay_city(c, ctx, site.x, site.z, R, T, st)
    if out["info"].get("great") and ctx.secret == "altar": ctx.secret = "screen"
    cat = catacombs(c, ctx, st, site.x, site.z, R, G, out["crypt"], out["lots"])
    if getattr(site, "aqueduct", None):
        cistern_tower(c, ctx, st, site, T)
    D = np.hypot(*np.ogrid[c.o[0] - site.x:c.hi[0] - site.x + 1, c.o[2] - site.z:c.hi[2] - site.z + 1])
    out["info"].update(hollow(c, ctx, np.where(D < R + 3, T, g)))
    out["info"].update(weather(c, ctx, np.where(D < R + 3, T, g), D < R + 8))
    if getattr(site, "crater", False):
        rad, q, cr = min(R * .36, r.i(22, 28)), R * r.f(.42, .55), out["crypt"]
        for a in r.shuffled([1, 3, 5, 7]):                             # not so near the cathedral that it buries the way down
            a = a * math.pi / 4 + r.f(-.2, .2)
            x, z = site.x + int(math.cos(a) * q), site.z + int(math.sin(a) * q)
            if not cr or math.hypot(x - cr[0], z - cr[1]) > rad + 14: break
        out["info"]["crater"] = crater(c, ctx, x, z, G, rad, g)
    unhang(c, ctx, G)
    regrow(c, ctx, site, T, top, R)
    site.entrance = (site.x, G, site.z)
    site.ground, site.style = G, st
    return c.commit(), {**out["info"], "catacombs": cat}


def regrow(c, ctx, site, T, top, R, trees=.008):
    """Nature moves back in."""
    r = ctx.rng
    if STATES[top][0] == "grass_block":
        D = np.hypot(*np.ogrid[c.o[0] - site.x:c.hi[0] - site.x + 1, c.o[2] - site.z:c.hi[2] - site.z + 1])
        up = c.arr[np.arange(T.shape[0])[:, None], T - c.o[1] + 1, np.arange(T.shape[1])[None, :]]
        at = c.arr[np.arange(T.shape[0])[:, None], T - c.o[1], np.arange(T.shape[1])[None, :]]
        ok = (D < R + 13) & (up == AIR) & (at == top)
        u = r.g.random(T.shape)
        if r.wear < .5: ok &= r.g.random(T.shape) < .45; trees *= .5              # somebody keeps it down
        for lo, hi, b in ((0, .28, "short_grass"), (.28, .33, "fern"), (.33, .345, "poppy"), (.345, .36, "azure_bluet"), (.36, .37, "dead_bush")):
            i, j = np.nonzero(ok & (u >= lo) & (u < hi))
            c.arr[i, T[i, j] - c.o[1] + 1, j] = B(b)
        for i, j in np.argwhere(ok & (u > 1 - trees)).tolist():
            tree(c, i + c.o[0], int(T[i, j]) + 1, j + c.o[2], r.pick(["oak", "oak", "birch", "spruce"]))


def cistern_tower(c, ctx, st, site, T):
    """Where the aqueduct ends: a tall arched water castle spilling into the plaza pool."""
    x, z = site.x, site.z
    G = int(T[x - c.o[0], z - c.o[2]]) + 1
    y = site.aqueduct["end"]                    # water level
    c.cyl(x, z, 8, G - 3, G - 1, st.wall); c.cyl(x, z, 8, G, G, full(st.slab), 7); c.cyl(x, z, 7, G - 1, G - 1, "water")
    c.cyl(x, z, 5, y - 2, y - 1, st.wall); c.cyl(x, z, 5, y, y + 1, st.wall, 4); c.cyl(x, z, 4, y, y, "water")
    c.cyl(x, z, 5, y - 3, y - 3, st.trim, 3)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        px, pz = x + round(math.cos(a) * 4), z + round(math.sin(a) * 4)
        c.box(px, G - 2, pz, px, y - 2, pz, st.pillar); c.set(px, G, pz, st.trim); c.set(px, y - 4, pz, st.trim)
        c.box(px, y + 2, pz, px, y + 5, pz, st.pillar)
    c.dome(x, y + 6, z, 5, 4, full(st.roof), 1.3, None)
    c.box(x, y - 3, z, x, y - 1, z, AIR); c.set(x, y - 1, z, "water")
    c.tick(x, y - 1, z, "water")
