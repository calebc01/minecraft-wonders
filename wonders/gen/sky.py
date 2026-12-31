"""Cities on the clouds. No stair leads up: they are for those who can fly, or are willing to build very high."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..styles import WHITE
from ..voxel import Mix, noise, rubble
from ..world import Canvas
from .city import lay_city
from .parts import candles, column, full, statue, tree

CLOUD = Mix("white_wool*7 snow_block*4 white_concrete*2")
SHADE = Mix("light_gray_wool*3 white_wool*4 light_blue_stained_glass*.4")
WISP = Mix("white_stained_glass*4 white_wool*3")


def cloud(c, r, x, z, top, R, h):
    """A flat-topped cumulus: billows underneath, puffs round the rim, wisps trailing off the edge."""
    k = int(R + 9)
    X, Z = np.ogrid[x - k:x + k + 1, z - k:z + k + 1]
    d = np.hypot(X - x, Z - z)
    n = noise(r, d.shape, max(6, R / 4), 3)
    e = d / R * (1 - .16 * n)
    big = noise(r, d.shape, max(5, R / 6), 2)
    t = h * np.sqrt(np.clip(1 - e * e, 0, 1)) * (.75 + .5 * big) + 2.5 * (e < 1)
    puff = np.where((e > .86) & (e < 1.02), np.clip(big * 5 + 1, 0, 4), 0)
    q = c.view(x - k, top - int(h * 1.6) - 4, z - k, x + k, top + 5, z + k)
    a, _, Y, _ = q
    t, puff, e = t[:, None, :], puff[:, None, :], e[:, None, :]
    body = (Y <= top + np.floor(puff)) & (Y > top - t) & (e < 1.02)
    a[body] = CLOUD.sample(r, int(body.sum()))
    under = body & (Y < top - t * .72)
    a[under] = SHADE.sample(r, int(under.sum()))
    wisp = (e >= 1) & (e < 1.13 + .1 * n[:, None, :]) & (np.abs(Y - top + 2 + 2 * big[:, None, :]) < 1) & (a == AIR)
    a[wisp] = WISP.sample(r, int(wisp.sum()))


def span(c, r, st, p, q, y):
    """A slim arched footbridge with gaps to jump."""
    n = int(math.hypot(q[0] - p[0], q[1] - p[1])) * 2
    gap = r.f(.4, .6) if r.ch(.4) else None
    dx, dz = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    L = math.hypot(dx, dz)
    for k in range(n + 1):
        t = k / n
        if gap and abs(t - gap) < 1.6 / (n / 2): continue
        up = int(round(3 * math.sin(math.pi * t)))
        for o in (-1.5, -1, -.5, 0, .5, 1, 1.5):
            x, z = round(p[0] + dx * k - dz / L * o), round(p[1] + dz * k + dx / L * o)
            c.box(x, y + up - 1 - int(2.5 * abs(2 * t - 1) ** 3), z, x, y + up, z, st.wall)
            c.box(x, y + up + 1, z, x, y + up + 3, z, AIR)


def build(world, ctx, site):
    r = ctx.rng
    x, z, R, top = site.x, site.z, site.R, site.y
    m = R + 62
    c = Canvas(world, r, x - m, z - m, x + m, z + m)
    st = WHITE()
    site.vents = []
    st.vines = .0
    if r.ch(.4): st.roof, st.trim = "waxed_oxidized_cut_copper", "honeycomb_block"
    elif r.ch(.5): st.roof = "purpur"; st.pillar = "purpur_pillar"
    cloud(c, r, x, z, top, R + 13, 19)
    T = np.full(c.arr.shape[::2], top, np.int32)
    out = lay_city(c, ctx, x, z, R, T, st, walls=False, plaza_kind="ziggurat", lot=(9, 15), slack=5)
    # A broken balustrade where the streets meet the sky.
    for k in range(int(6.3 * R)):
        a = k / R
        i, j = x + round(math.cos(a) * R), z + round(math.sin(a) * R)
        if min(abs(i - x), abs(j - z)) < 5: continue
        if c.air(i, top + 1, j) and not c.air(i, top, j) and math.sin(a * 5) > -.55: c.set(i, top + 1, j, st.fence); (c.set(i, top + 2, j, "lantern") if k % 11 == 0 else None)
    # Lesser clouds around it, some joined by bridges and some not.
    n = r.i(5, 7)
    a0 = r.f(0, 6.283)
    prize = r.i(0, n - 1)
    isles = 0
    for k in range(n):
        a = a0 + k * 2 * math.pi / n + r.f(-.15, .15)
        rr = r.i(9, 13)
        q = R + 28 + rr * .6 + r.i(0, 5)
        i, j = x + int(math.cos(a) * q), z + int(math.sin(a) * q)
        joined = k != prize and r.ch(.55)
        y = top if joined else top + r.pick([-12, -8, 7, 11, 16])
        if y > 296: y = top - 8
        cloud(c, r, i, j, y, rr, 8)
        c.box(i - 5, y + 1, j - 5, i + 5, y + 4, j + 5, AIR)
        isles += 1
        if joined: span(c, r, st, (x + math.cos(a) * (R + 7), z + math.sin(a) * (R + 7)), (i - math.cos(a) * (rr - 3), j - math.sin(a) * (rr - 3)), y)
        if k == prize:                                   # the one that matters is the one with no bridge
            shrine(c, ctx, st, i, y + 1, j, True)
            site.guard = [(i, y + 1, j)]
            ctx.spawner(c, i, y, j, "air")
        elif r.ch(.6): shrine(c, ctx, st, i, y + 1, j, False)
        else:
            tree(c, i, y + 1, j, r.pick(["cherry", "birch"]), r.i(6, 8))
            ctx.chest(c, i + 2, y + 1, j + 1, "south", "rich", .5)
    # The wind lives here now.
    vents = 0
    for _ in range(80):
        a, q = r.f(0, 6.283), r.f(R * .3, R * .85)
        i, j = x + int(math.cos(a) * q), z + int(math.sin(a) * q)
        if vents == 4: break
        if any(math.hypot(i - p, j - q_) < R * .55 for p, q_ in site.vents) or not all(c.air(i + dx, top + 1 + dy, j + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1) for dy in (0, 1, 2)) or c.air(i, top, j): continue
        c.box(i - 1, top, j - 1, i + 1, top, j + 1, st.trim); ctx.spawner(c, i, top, j, "air"); site.vents.append((i, j)); vents += 1
    # Something fell from here once.
    fallen = drop(c, ctx, st, x, z, R)
    ctx.secret = "wings"
    site.entrance = (x + 5, top + 1, z + 12)
    return c.commit(), {**out["info"], "altitude": top, "isles": isles, "fallen": fallen}


def shrine(c, ctx, st, x, y, z, best):
    r = ctx.rng
    c.cyl(x, z, 5, y - 1, y - 1, st.floor); c.cyl(x, z, 5, y - 1, y - 1, st.trim, 4)
    for k in range(6):
        a = k * math.pi / 3
        px, pz = x + round(math.cos(a) * 4), z + round(math.sin(a) * 4)
        c.box(px, y, pz, px, y + 4, pz, st.pillar)
    c.cyl(x, z, 5, y + 5, y + 5, st.trim); c.dome(x, y + 6, z, 4, 4, full(st.roof), 1.2, AIR)
    c.set(x, y + 4, z, "lantern[hanging=true]")
    c.set(x, y, z, st.trim)
    if best: ctx.hoard(c, x, y + 1, z, "south", wings=True); candles(c, x + 1, y, z); candles(c, x - 1, y, z)
    else: ctx.chest(c, x, y + 1, z, "south", "rich", .9)


def drop(c, ctx, st, x, z, R):
    """A piece of the city lying broken on the ground below: the only hint that there is anything overhead."""
    r = ctx.rng
    g = c.ground()
    for _ in range(60):
        a, q = r.f(0, 6.283), r.f(0, R * .8)
        i, j = x + int(math.cos(a) * q), z + int(math.sin(a) * q)
        s = g[i - 5 - c.o[0]:i + 6 - c.o[0], j - 5 - c.o[2]:j + 6 - c.o[2]]
        y = int(g[i - c.o[0], j - c.o[2]]) + 1
        if np.ptp(s) > 5 or c.get(i, y, j) == B("water") or y < 60: continue
        X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
        c.clear_plants(np.hypot(X - i, Z - j) < 7, g)
        c.where((i - 6, y - 3, j - 6, i + 6, y + 1, j + 6), lambda X, Y, Z: ((X - i) / 6) ** 2 + ((Z - j) / 6) ** 2 + ((Y - y - 1) / 3.5) ** 2 <= 1, "coarse_dirt", only=lambda q_: ~is_air[q_])
        rubble(c, i, y, j, 4, Mix("quartz_bricks*4 calcite*2 white_wool*2 smooth_quartz"), 3)
        c.box(i + 3, y - 1, j - 2, i + 3, y + r.i(3, 5), j - 2, st.pillar); c.line((i - 5, y, j + 3), (i - 1, y, j + 5), "quartz_pillar[axis=x]")
        ctx.chest(c, i - 3, y if c.air(i - 3, y, j - 3) else y + 1, j - 3, "south", "common", 1)
        return [i, y, j]
    return None
