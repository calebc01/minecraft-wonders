"""Mountain fortresses: a gate cut into a mountainside, halls behind it, and a shaft down through the mines to the fire."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..styles import BLACK, DEEP, STONE, TUFF
from ..voxel import Mix, Vox, arch, helix, landing, noise, overgrow, rubble, ruin
from ..world import Canvas
from .decay import hollow, weather
from .hold import ROOMS
from .parts import battlement, candles, column, full, gallery, lantern, maze, round_tower, sarcophagus, statue, vaulted

ROCK = Mix("deepslate*5 cobbled_deepslate tuff blackstone")
OUT = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}
ORES = {"deepslate_iron_ore": 5, "deepslate_gold_ore": 4, "deepslate_redstone_ore": 3, "deepslate_lapis_ore": 2, "deepslate_diamond_ore": 1.6, "deepslate_emerald_ore": .6}


def loc(site, x, z):
    """World x, z of a point in the fortress's own frame, where +z points out of the mountain."""
    a, b = {0: (x, z), 1: (-z, x), 2: (-x, -z), 3: (z, -x)}[site.rot]
    return site.x + a, site.z + b


def rect(site, x0, z0, x1, z1):
    (a, b), (c, d) = loc(site, x0, z0), loc(site, x1, z1)
    return min(a, c), min(b, d), max(a, c), max(b, d)


def front(ctx, st):
    r = ctx.rng
    M = 46
    v = Vox(r, -M, -8, -M, M, 62, M)
    H = r.i(30, 36)
    # The face of the mountain, dressed in stone.
    v.box(-26, -8, -6, 26, H, 0, st.wall)
    v.box(-13, H, -6, 13, H + 9, 0, st.wall); v.box(-8, H + 9, -5, 8, H + 14, 0, st.wall)
    for x, h in ((8, H + 11), (14, H + 5), (20, H - 3), (26, H - 7)):
        for s in (-1, 1):
            v.box(s * x - 1, -8, 1, s * x + 1, h, 2, st.pillar); v.box(s * x - 1, -8, 3, s * x + 1, h // 2, 3, st.pillar)
            v.box(s * x - 1, h + 1, 1, s * x + 1, h + 1, 2, st.trim)
    for y, w in ((12, 25), (24, 25), (H, 26), (H + 9, 13)):
        v.box(-w, y - 2, 1, w, y - 2, 1, st.trim, only=lambda a: a == 0)
        v.box(-w, y - 1, 1, w, y - 1, 1, f"{st.stair}_stairs[facing=north,half=top]", only=lambda a: a == 0)
    for a, b, y in ((-26, -14, H + 1), (14, 26, H + 1), (-13, -9, H + 10), (9, 13, H + 10), (-8, 8, H + 15)):
        for x in range(a, b + 1):
            v.set(x, y, 0, full(st.stair))
            if x % 3: v.box(x, y + 1, 0, x, y + 2, 0, st.wall)
    # Two galleries run behind the windows from tower to tower.
    for y in (12, 24):
        v.box(-26, y, -4, 26, y + 3, -2, AIR); v.box(-26, y - 1, -4, 26, y - 1, -2, st.floor)
        for x in range(-23, 24):
            if x % 6 in (2, 3): v.box(x, y + 1, -1, x, y + 3, 0, AIR if r.ch(.75) else st.glass)
        for x in range(-18, 19, 12): lantern(v, x, y + 4, -3, 1, st.light) if r.ch(.6) else None
        for s in (-1, 1): ctx.chest(v, s * 13, y, -4, "south", "barracks", .6)
    for x in range(-6, 7, 4): v.box(x, H + 2, 0, x, H + 6, 0, "shroomlight"); v.box(x, H + 2, 1, x, H + 6, 1, "iron_bars")
    # The gate.
    arch(v, "x", -3, 3, -8, 1, 0, 8, st.wall, 13, st.trim)
    v.box(-3, -2, -8, 3, -1, 4, st.floor)
    for x in range(-3, 4): v.box(x, 8, -3, x, 11, -3, "iron_bars", only=lambda a: a == AIR)
    # Corner towers.
    for s in (-1, 1):
        p = round_tower(ctx, st, 6, r.i(7, 8), 6, "cone" if r.ch(.6) else "flat", r.f(.05, .2), 8, ("south",), .7)
        v.stamp(p, s * 30 + p.o[0], 0, -2 + p.o[2])
        for y in (12, 24): v.box(s * 23, y, -4, s * 27, y + 2, -2, AIR, only=lambda a: a != 0); v.box(s * 24, y - 1, -4, s * 26, y - 1, -2, st.floor)
    ruin(v, r.f(.05, .16), 6, 12, 9)
    overgrow(v, r, .015, .03)
    s_ = statue(r, "dwarf" if r.ch(.6) else "robed", "polished_deepslate" if st.dark else "stone_bricks", st.trim, "polished_tuff")
    for x in (-17, 5): v.stamp(s_, x, 0, 4)
    # The great hall behind it.
    ceil = vaulted(v, [-11, -4, 4, 11], [-10, -17, -24, -31], 0, 9, 5, st.wall, st.floor, full(st.stair), st.pillar, st.trim, 2, pr=1, glow=.6)
    arch(v, "x", -3, 3, -10, -6, 0, 6, st.wall, 10, st.trim); v.box(-3, -1, -10, 3, -1, -5, st.floor)
    for x in (-8, 0, 8):
        for z in (-14, -21, -28): lantern(v, x, int(ceil(x, z)) + 1, z, 4, st.light) if r.ch(.7) else None
    for s in (-1, 1):
        k = r.pick(["barracks", "treasury", "library", "forge"] if s > 0 else ["tomb", "barracks", "forge"])
        p = ROOMS[k](ctx, st)
        q = p.rotated(3 if s < 0 else 1)
        dx, dz = q.arr.shape[0], q.arr.shape[2]
        v.stamp(p, (-15 - dx) if s < 0 else 16, 0, -21 - dz // 2, 3 if s < 0 else 1)
        lo, hi = sorted((s * 10, s * 19))
        v.box(lo, -2, -25, hi, 8, -17, st.wall, only=lambda a: a == 0)
        arch(v, "z", -23, -19, lo, hi, 0, 4, st.wall, 7, st.trim); v.box(lo, -1, -23, hi, -1, -19, st.floor)
    for s in (-1, 1): ctx.chest(v, s * 10, 0, -30, "south", "common", .7)
    ctx.lectern(v, 3, 0, -29, "south")
    return v, H


def build(world, ctx, site):
    r = ctx.rng
    st = r.pick([DEEP, DEEP, BLACK, STONE, TUFF])()
    F = site.y
    v, H = front(ctx, st)
    c = Canvas(world, r, *rect(site, -47, -78, 47, 62))
    g = c.ground()
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    dx, dz = np.broadcast_to(X - site.x, g.shape), np.broadcast_to(Z - site.z, g.shape)
    lx, lz = {0: (dx, dz), 1: (dz, -dx), 2: (-dx, -dz), 3: (-dz, dx)}[site.rot]
    if True:                                            # a terrace before the gate, walled where the ground drops
        terr = (abs(lx) <= 30) & (lz >= 1) & (lz <= 29) & (abs(lx) + lz <= 50)
        wide = (abs(lx) <= 38) & (lz >= -8) & (lz <= 33)
        c.clear_plants(wide, g)
        Y = np.arange(c.arr.shape[1])[None, :, None] + c.o[1]
        a = c.arr
        a[terr[:, None, :] & (Y >= F) & (Y < F + 60)] = AIR
        fill = terr[:, None, :] & (Y < F) & (Y > np.minimum(g, F - 1)[:, None, :] - 4)
        a[fill] = st.wall.sample(r, int(fill.sum()))
        i, j = np.nonzero(terr); a[i, F - 1 - c.o[1], j] = st.road.sample(r, len(i))
        from scipy import ndimage as ndi
        edge = terr & ~ndi.binary_erosion(terr, np.ones((5, 5))) & (lz > 5) & (abs(lx) > 3)
        n = noise(r, g.shape, 9, 2)
        body = edge[:, None, :] & (Y >= F) & (Y < F + 4 - np.where(n > .4, (n - .3) * 9, 0)[:, None, :])
        a[body] = st.wall.sample(r, int(body.sum()))
        rim = edge & ndi.binary_dilation(~terr) & (n < .3) & ((lx + lz) % 3 != 0)
        a[rim[:, None, :] & (Y >= F + 4) & (Y < F + 6)] = B(full(st.stair))
    c.stamp(v, site.x + v.o[0], F, site.z + v.o[2], site.rot)
    # Causeway from the terrace to natural ground.
    fx, fz = OUT[site.rot]
    lvl = F - 1
    for k in range(28, 60):
        px, pz = site.x + fx * k, site.z + fz * k
        gr = int(g[px - c.o[0], pz - c.o[2]])
        if k > 32 and abs(gr - lvl) <= 1: break
        if k > 30: lvl += (gr > lvl) - (gr < lvl)
        e, f = 3 * abs(fz), 3 * abs(fx)
        c.box(px - e, min(gr, lvl) - 3, pz - f, px + e, lvl, pz + f, st.wall)
        c.box(px - e, lvl + 1, pz - f, px + e, max(lvl + 5, gr + 1), pz + f, AIR); c.box(px - e, lvl, pz - f, px + e, lvl, pz + f, st.road)
    site.entrance, site.ground = (*loc(site, 0, 24),), F
    site.entrance = (site.entrance[0], F, site.entrance[1])
    a, b = loc(site, 2, -20)
    site.home = (a, F, b)
    info = dict(face=2 * 26 + 1, height=H + 14, **depths(c, ctx, st, site, F))
    info.update(hollow(c, ctx, np.where(terr, F - 1, g)))
    info.update(weather(c, ctx, np.where(terr, F - 1, np.maximum(g, F - 1)), (abs(lx) <= 34) & (lz > -40) & (lz < 34)))
    return c.commit(), info


def depths(c, ctx, st, site, F):
    """The shaft behind the hall, mine levels off it, and the burning hollow at the bottom."""
    r = ctx.rng
    x, z = loc(site, 0, -43)
    R, base = 6, -50
    # Vestibule: a domed round room, open to the shaft in its floor.
    c.cyl(x, z, R + 5, F - 2, F + 8, st.wall); c.dome(x, F + 9, z, R + 5, 6, st.wall, 1.5, AIR); c.cyl(x, z, R + 3, F, F + 8, AIR)
    q = rect(site, -2, -36, 2, -29)
    c.box(q[0], F, q[1], q[2], F + 4, q[3], AIR); c.box(q[0], F - 1, q[1], q[2], F - 1, q[3], st.floor)
    # The hollow.
    c.cyl(x, z, 25, base - 3, base - 1, ROCK)
    c.where((x - 23, base, z - 23, x + 23, base + 17, z + 23), lambda X, Y, Z: ((X - x) / 23) ** 2 + ((Z - z) / 23) ** 2 + ((Y - base) / 16) ** 2 <= 1, AIR)
    c.cyl(x, z, 21, base - 1, base - 1, "lava", 10)
    for k in range(4):
        dx, dz = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]
        broken = r.ch(.4 * r.wear)
        for q_ in range(9, 23):
            for w in (-1, 0, 1):
                if broken and 13 < q_ < 16 and w: continue
                c.box(x + dx * q_ + dz * w, base - 2, z + dz * q_ + dx * w, x + dx * q_ + dz * w, base - 1, z + dz * q_ + dx * w, st.wall)
    far = r.i(0, 3)
    for k in range(4):                                  # alcoves at the ends of the causeways
        dx, dz = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]
        ax, az = x + dx * 24, z + dz * 24
        c.box(ax - 3, base - 2, az - 3, ax + 3, base + 5, az + 3, st.wall, only=lambda a: ~is_air[a])
        c.box(ax - 2, base, az - 2, ax + 2, base + 3, az + 2, AIR); c.box(ax - 2, base - 1, az - 2, ax + 2, base - 1, az + 2, st.floor)
        c.box(x + dx * 20 - abs(dz), base, z + dz * 20 - abs(dx), x + dx * 22 + abs(dz), base + 3, z + dz * 22 + abs(dx), AIR)
        face = {(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}[(dx, dz)]
        if k == far:
            ctx.hoard(c, ax + dx, base, az + dz, face)
            for s in (-1, 1): c.set(ax + dx + dz * s, base, az + dz + dx * s, r.pick(["gold_block", "raw_gold_block", "raw_iron_block"])); candles(c, ax + dz * 2 * s, base, az + dx * 2 * s)
        else:
            ctx.chest(c, ax + dx, base, az + dz, face, r.pick(["deep", "rich", "mine"]), .85)
            ctx.spawner(c, ax + dz * 2, base, az + dx * 2, "deep", .6)
    for _ in range(170):                                # veins glitter in the walls
        a, b = r.f(0, 6.283), r.f(.05, 1.3)
        for q_ in range(4, 28):
            px, py, pz = x + int(math.cos(a) * math.cos(b) * q_), base + int(math.sin(b) * q_), z + int(math.sin(a) * math.cos(b) * q_)
            if not c.air(px, py, pz):
                if c.get(px, py, pz) != B("lava"): c.set(px, py, pz, r.wpick(ORES))
                break
    # Mine levels, wider the deeper they lie.
    n = 3 if F - base > 110 else 2
    levels = [int(q_) for q_ in np.linspace(F - 22, base + 24, n)]
    nodes = 0
    for k, y in enumerate(levels):
        lim = 24 + 9 * k
        (x0, z0, x1, z1) = rect(site, -40, -72, 40, -6)
        P, _ = maze(c, ctx, st, x - 33, z - 33, 7, 7, 11, y, "mine", 1 if k else 0,
                    lambda a, b: math.hypot(a - x, b - z) < lim and x0 < a < x1 and z0 < b < z1, (3, 3))
        nodes += len(P)
    # The shaft last, so that nothing blocks it.
    c.cyl(x, z, R + 1, base + 15, F - 2, st.wall, only=lambda a: ~is_air[a]); c.cyl(x, z, R + 1, base + 15, F - 2, st.wall, R)
    c.cyl(x, z, R, base, F + 6, AIR)
    ph = r.f()
    helix(c, x, z, 3, R, base, F, 10, st.wall, st.slab, "round", ph, 4, 2, st.fence)
    c.cyl(x, z, R + 3, F - 1, F - 1, st.floor, R)
    landing(c, x, z, 3, R + 1, base, F, 10, ph, st.floor)
    for y in levels: gallery(c, x, z, y, R, st.wall)
    for y in range(base + 20, F - 3, 11):
        a = r.f(0, 6.28); c.set(x + round(math.cos(a) * (R + 1)), y, z + round(math.sin(a) * (R + 1)), "shroomlight" if r.ch(.7) else "ochre_froglight")
    c.cyl(x, z, 2, base - 1, base - 1, "sea_lantern", 1)
    ctx.secret = "mine"
    return dict(shaft=F - base, mines=len(levels), tunnels=nodes)
