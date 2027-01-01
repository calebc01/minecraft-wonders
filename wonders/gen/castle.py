"""Castles on high ground: irregular curtain walls, round towers, a great keep, and a dungeon with a way out."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_full
from ..styles import surface_style, STONE, DEEP
from ..voxel import CW, FACE, Mix, Vox, arch, noise, overgrow, rubble, ruin
from ..world import Canvas
from .decay import hollow, unhang, weather
from .scars import crater
from .parts import building, candles, full, furnish, lantern, gallery, maze, round_tower, stairwell, tree


def build(world, ctx, site):
    r = ctx.rng
    R = site.R
    x0, z0 = site.x, site.z
    c = Canvas(world, r, x0 - R - 18, z0 - R - 18, x0 + R + 18, z0 + R + 18)
    st = surface_style(r, site.biome) if r.ch(.5) else STONE()
    g = c.ground()
    ox, oz = c.o[0], c.o[2]
    X, Z = np.ogrid[ox:ox + g.shape[0], oz:oz + g.shape[1]]
    # Irregular polygon with a flat side facing the gate direction (south in local terms, then rotated).
    n = r.i(5, 8)
    rot = site.rot
    base = {0: math.pi / 2, 1: math.pi, 2: -math.pi / 2, 3: 0}[rot]
    fx, fz = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}[rot]
    ang = [base + math.pi / n + 2 * math.pi * k / n for k in range(n)]
    V = []
    for k, a in enumerate(ang):
        q = R * (.82 if k in (0, n - 1) else r.f(.78, 1.0))
        V.append((x0 + round(math.cos(a) * q), z0 + round(math.sin(a) * q)))
    ga, gb = V[n - 1], V[0]                           # the gate edge
    ins = np.ones(np.broadcast(X, Z).shape, bool)
    dist = np.full(ins.shape, 1e9)
    para = np.zeros(ins.shape)
    for k in range(n):
        (ax, az), (bx, bz) = V[k], V[(k + 1) % n]
        dx, dz = bx - ax, bz - az
        L2 = dx * dx + dz * dz
        t = np.clip(((X - ax) * dx + (Z - az) * dz) / L2, 0, 1)
        d = np.hypot(X - ax - t * dx, Z - az - t * dz)
        para = np.where(d < dist, t * math.sqrt(L2), para)
        dist = np.minimum(dist, d)
        ins &= (dx * (Z - az) - dz * (X - ax)) >= 0
    core = ins | (dist < 3)
    P = int(np.percentile(g[ins], 65))                # courtyard level
    P = max(P, int(np.percentile(g[ins], 95)) - 9)
    c.clear_plants(core | (dist < 7), g)
    Y = np.arange(c.arr.shape[1])[None, :, None] + c.o[1]
    a = c.arr
    G3 = g[:, None, :]
    top = B("grass_block") if not any(k in site.biome for k in ("desert", "badlands", "beach")) else B("sand" if "desert" in site.biome or "beach" in site.biome else "red_sand")
    a[core[:, None, :] & (Y > P) & (Y <= G3 + 1)] = AIR
    fill = core[:, None, :] & (Y < P) & (Y > G3 - 1)
    a[fill] = Mix("dirt*3 stone*2 cobblestone").sample(r, int(fill.sum()))
    a[ins[:, None, :] & (Y == P)] = top
    # Battered retaining wall: widens as it goes down the slope.
    skirt = (dist[:, None, :] <= 2.3 + np.clip((P - 3 - Y) * .22, 0, 7)) & (~ins[:, None, :] | (dist[:, None, :] < 2.3)) & (Y <= P) & (Y > G3 - 4)
    a[skirt] = st.wall.sample(r, int(skirt.sum()))
    H = r.i(9, 13)
    bite = noise(r, ins.shape, 15, 2)
    rh = np.where(bite > .5, (bite - .5) * 24 * (r.wear if r.wear > .5 else 0), 0).astype(int)
    body = (dist <= 2.3)[:, None, :] & (Y > P) & (Y <= P + H - rh[:, None, :])
    a[body] = st.wall.sample(r, int(body.sum()))
    rim = (dist > 1.4) & (dist <= 2.3)
    outer = rim & ~ins & (rh == 0)
    a[(outer[:, None, :]) & ((Y == P + H + 1) | ((Y == P + H + 2) & (np.floor(para / 2) % 2 == 0)[:, None, :]))] = B(full(st.stair))
    a[(rim & (rh == 0))[:, None, :] & (Y == P + H - 2)] = B(st.trim)
    # Paved court with worn paths.
    pn = noise(r, ins.shape, 9, 2)
    ii, jj = np.nonzero(ins & (pn > .05) & (dist > 2))
    a[ii, P - c.o[1], jj] = st.road.sample(r, len(ii))
    G = P + 1
    # Corner towers.
    for vx, vz in V:
        inward = ("west" if vx > x0 else "east") if abs(vx - x0) > abs(vz - z0) else ("north" if vz > z0 else "south")
        p = round_tower(ctx, st, r.i(5, 7), r.i(3, 5), 5, r.pick(["cone", "cone", "flat"]), r.f(.08, .4), min(40, max(10, P - int(g.min()) + 3)), (inward,), .7)
        c.stamp(p, vx + p.o[0], G, vz + p.o[2], 0, None)
        dig_free(c, vx, vz, p, G)
    # Gatehouse.
    mx, mz = (ga[0] + gb[0]) // 2, (ga[1] + gb[1]) // 2
    for s in (-1, 1):
        p = round_tower(ctx, st, 5, 4, 5, r.pick(["flat", "cone"]), r.f(.05, .3), min(40, max(10, P - int(g.min()) + 3)), ({0: "north", 1: "east", 2: "south", 3: "west"}[rot],), .5)
        c.stamp(p, mx + (s * 8 if fz else 0) + p.o[0], G, mz + (s * 8 if fx else 0) + p.o[2])
    for k in range(-5, 6):
        px, pz = mx + fx * k, mz + fz * k
        ex, ez = abs(fz), abs(fx)
        c.box(px - 3 * ex, G - 4, pz - 3 * ez, px + 3 * ex, G + H + 1, pz + 3 * ez, st.wall)
        c.box(px - 2 * ex, G - 1, pz - 2 * ez, px + 2 * ex, G - 1, pz + 2 * ez, st.road)
        for w in range(-2, 3):
            c.box(px + w * ex, G, pz + w * ez, px + w * ex, G + 4 + (abs(w) < 2) + (w == 0), pz + w * ez, AIR)
        if k in (-3, 3):
            for w in range(-2, 3): c.box(px + w * ex, G + 4, pz + w * ez, px + w * ex, G + 6, pz + w * ez, "iron_bars", only=lambda q: q == AIR)
    # Ramp and causeway down to natural ground.
    lvl, k = G - 1, 6
    if site.lane: site.gate, k = (mx + fx * 6, mz + fz * 6, G - 1), 99        # a road comes all the way up
    while k < 34:
        px, pz = mx + fx * k, mz + fz * k
        if not c.inside(px + 3, 0, pz + 3) or not c.inside(px - 3, 0, pz - 3): break
        gr = int(g[px - ox, pz - oz])
        if k > 8 and abs(gr - lvl) <= 1: break
        if k > 7: lvl += -1 if gr < lvl else 1 if gr > lvl else 0
        c.box(px - 2 * abs(fz), min(gr, lvl) - 2, pz - 2 * abs(fx), px + 2 * abs(fz), lvl, pz + 2 * abs(fx), st.wall)
        c.box(px - 2 * abs(fz), lvl + 1, pz - 2 * abs(fx), px + 2 * abs(fz), max(lvl + 5, gr + 1), pz + 2 * abs(fx), AIR)
        c.box(px - 2 * abs(fz), lvl, pz - 2 * abs(fx), px + 2 * abs(fz), lvl, pz + 2 * abs(fx), st.road)
        k += 1
    # The keep, set back from the gate.
    e = r.pick([15, 17, 19]) if R > 38 else 13
    kx, kz = x0 - fx * int(R * .32), z0 - fz * int(R * .32)
    krot = {0: 0, 1: 1, 2: 2, 3: 3}[rot]
    keepfl = r.wpick({5: 3, 6: 4, 7: 2, 9: .7})
    p = building(ctx, st, e, e, keepfl, 6, r.pick(["flat", "spire", "flat"]), "library", r.f(.05, .25), 4, 10, True, .7, .8)
    crown(p, st, e, keepfl * 6 - 1)
    q = p.rotated(krot)
    c.stamp(p, kx - q.arr.shape[0] // 2, G, kz - q.arr.shape[2] // 2, krot)
    # Great hall and outbuildings against the inside of the walls.
    placed = [(kx, kz, e // 2 + 3)]
    built = 0
    for w, d, fl, roof, theme, fh in [(11, 23, 1, "gable", "hall", 9), (9, 13, 2, "gable", "barracks", 5), (9, 9, 1, "gable", "smith", 6),
                                  (11, 9, 2, "gable", "home", 5), (9, 11, 1, "flat", "smith", 5), (13, 9, 2, "gable", "home", 5)]:
        for _ in range(60):
            t, q_ = r.f(0, 6.28), r.f(.2, .75) * R
            px, pz = x0 + int(math.cos(t) * q_), z0 + int(math.sin(t) * q_)
            k = r.i(0, 3)
            ww, dd = (w, d) if k % 2 == 0 else (d, w)
            i0, j0 = px - ww // 2 - 1 - ox, pz - dd // 2 - 1 - oz
            blk = np.s_[i0:i0 + ww + 3, j0:j0 + dd + 3]
            if not ins[blk].all() or dist[blk].min() < 3.5: continue
            half = math.hypot(ww, dd) / 2
            if any(max(abs(px - a_) - ww / 2, abs(pz - b_) - dd / 2) < h_ for a_, b_, h_ in placed): continue
            if abs((px - mx) * fz + (pz - mz) * fx) < max(ww, dd) / 2 + 2 and (px - mx) * fx + (pz - mz) * fz > -14: continue
            p = building(ctx, st, w, d, fl, fh, roof, theme, r.f(.15, .55), 4, 8, w > 10, .5, .7)
            q2 = p.rotated(k)
            c.stamp(p, px - q2.arr.shape[0] // 2, G, pz - q2.arr.shape[2] // 2, k)
            placed.append((px, pz, max(ww, dd) // 2 + 2)); built += 1
            break
    # Dungeon beneath the keep.
    cell = 11
    yb = G - 11
    nx = min(5, (2 * R - 24) // cell)
    gx, gz = kx - (nx // 2) * cell, kz - (nx // 2) * cell
    lim = lambda px, pz: math.hypot(px - x0, pz - z0) < R - 8
    P_, ends = maze(c, ctx, st, gx, gz, nx, nx, cell, yb, "crypt", 1, lim, (nx // 2, nx // 2))
    cells(c, ctx, st, P_, cell, yb)
    stairwell(c, kx, kz, yb, G, 3, st.wall, st.slab, 6)
    gallery(c, kx, kz, yb, 3, st.wall)
    ctx.secret = "keep"
    # Royal chest and record at the top of the keep.
    yt = G + (keepfl - 1) * 6
    for dx, dz, f in r.shuffled([(e // 2 - 3, 0, "west"), (-e // 2 + 3, 0, "east"), (0, e // 2 - 3, "north"), (0, -e // 2 + 3, "south")]):
        if not c.air(kx + dx, yt - 1, kz + dz) and c.air(kx + dx, yt, kz + dz):
            ctx.hoard(c, kx + dx, yt, kz + dz, f); break
    for dx, dz, f in ((2, 2, "south"), (-2, -2, "north"), (2, -2, "north")):
        if not c.air(kx + dx, G + 5, kz + dz): ctx.lectern(c, kx + dx, G + 6, kz + dz, f); break
    # Courtyard well and an old tree.
    for _ in range(40):
        px, pz = x0 + r.i(-R // 2, R // 2), z0 + r.i(-R // 2, R // 2)
        if ins[px - ox, pz - oz] and all(max(abs(px - a_), abs(pz - b_)) > h_ + 4 for a_, b_, h_ in placed):
            c.box(px - 1, G - 5, pz - 1, px + 1, G - 1, pz + 1, st.wall); c.shell(px - 1, G, pz - 1, px + 1, G, pz + 1, full(st.stair))
            c.box(px, G - 4, pz, px, G - 2, pz, "water"); c.box(px, G - 1, pz, px, G, pz, AIR)
            for s in (-1, 1): c.box(px + s, G + 1, pz, px + s, G + 2, pz, st.fence)
            c.box(px - 1, G + 3, pz, px + 1, G + 3, pz, st.roof + "_slab")
            if B("grass_block") == top: tree(c, px + 5, G, pz + 1, "oak", 7)
            break
    info = dict(towers=n + 2, keep=f"{e}x{e}, {keepfl} floors", outbuildings=built, cells=len(P_))
    info.update(hollow(c, ctx, np.where(core, P, g)))
    info.update(weather(c, ctx, np.where(core, P, g), core | (dist < 9)))
    if getattr(site, "crater", False):                  # it struck anywhere but the gate
        t = math.atan2(fz, fx) + r.f(.45, 1.55) * math.pi
        info["crater"] = crater(c, ctx, x0 + int(math.cos(t) * R * .72), z0 + int(math.sin(t) * R * .72), G, r.i(14, 19), g)
    unhang(c, ctx, G)
    site.entrance = (mx + fx * 8, G, mz + fz * 8)
    site.ground, site.home = G, (x0, G, z0)
    return c.commit(), info


def dig_free(c, x, z, p, G):
    """Open a doorway from each corner tower onto the wall walk is left to the ruins; keep the courtyard door clear."""
    return


def crown(p, st, e, H):
    """Bartizans on the four corners of the keep."""
    if p.get(e // 2, H, e // 2) == 0: return
    for x in (0, e - 1):
        for z in (0, e - 1):
            if p.air(x, H - 1, z): continue
            p.cyl(x, z, 2, H - 2, H + 5, st.wall); p.cyl(x, z, 1, H + 1, H + 5, AIR)
            p.cyl(x, z, 1, H - 3, H - 3, full(st.stair))
            p.cone(x, z, 2.8, H + 6, 6, full(st.roof))


def cells(c, ctx, st, P, cell, y):
    """Barred prison cells along the first few corridors."""
    r = ctx.rng
    for (i, j), (x, z) in list(P.items()):
        if (i + 1, j) in P and not c.air(x + cell // 2, y, z + 3) and c.air(x + cell // 2, y, z + 1) and r.ch(.55):
            m = x + cell // 2
            if all(not c.air(m + a, y + 1, z + b) for a in (-1, 1) for b in (2, 5)):
                c.box(m - 2, y - 1, z + 2, m + 2, y + 3, z + 6, st.wall, only=lambda a: ~is_air[a])
                c.box(m - 1, y, z + 3, m + 1, y + 2, z + 5, AIR); c.box(m - 1, y, z + 2, m + 1, y + 2, z + 2, "iron_bars")
                if r.ch(.5): c.box(m, y, z + 2, m, y + 1, z + 2, AIR)
                c.set(m + 1, y, z + 5, f"skeleton_skull[rotation={r.i(0, 15)}]")
                c.set(m, y + 2, z + 5, "iron_chain[axis=y]"); ctx.chest(c, m - 1, y, z + 5, "north", "common", .3)
