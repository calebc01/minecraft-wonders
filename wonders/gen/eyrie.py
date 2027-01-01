"""A lone tower on a mountaintop, standing on a walled terrace where a long road ends."""
import math
import numpy as np
from ..blocks import AIR, B
from ..styles import surface_style, STONE
from ..voxel import Mix, noise, rubble
from ..world import Canvas
from .decay import weather
from .parts import building, candles, full, round_tower

R = 14


def level(h):
    """Terrace level for the terrain heights under it."""
    return int(max(np.percentile(h, 60), h.max() - 9))


def terrace(c, g, D, R, P, st, r, *_):
    """Level the top of a mountain at P: paved, walled round, and carried on masonry where the slope falls away."""
    a, Y, G3, D3 = c.arr, np.arange(c.arr.shape[1])[None, :, None] + c.o[1], g[:, None, :], D[:, None, :]
    a[(D3 < R + .5) & (Y > P) & (Y <= G3 + 1)] = AIR
    fill = (D3 < R) & (Y < P) & (Y > G3 - 1)
    a[fill] = Mix("dirt stone*3 cobblestone*2").sample(r, int(fill.sum()))
    n = noise(r, D.shape, 7, 2)
    top = (D < R) & (n > -.1)
    i, j = np.nonzero(D < R)
    a[i, P - c.o[1], j] = B("grass_block")
    i, j = np.nonzero(top)
    a[i, P - c.o[1], j] = st.road.sample(r, len(i))
    skirt = (D3 >= R - 1) & (D3 <= R + .6 + np.clip((P - 3 - Y) * .2, 0, 6)) & (Y <= P) & (Y > G3 - 4)
    a[skirt] = st.wall.sample(r, int(skirt.sum()))
    rim = (D >= R - 1) & (D <= R + .6)
    broken = noise(r, D.shape, 9, 2) > (.45 + .35 * (1 - min(1, r.wear)) if r.wear > .5 else 9)
    for k in (1, 2): a[(rim & ~broken)[:, None, :] & (Y == P + k)] = B(full(st.stair)) if k == 2 else st.wall.sample(r, int((rim & ~broken).sum()))


def build(world, ctx, site):
    r = ctx.rng
    x0, z0 = site.x, site.z
    c = Canvas(world, r, x0 - 27, z0 - 27, x0 + 27, z0 + 27)
    g = c.ground()
    st = surface_style(r, site.biome) if r.ch(.4) else STONE()
    ox, oz = c.o[0], c.o[2]
    X, Z = np.ogrid[ox:ox + g.shape[0], oz:oz + g.shape[1]]
    D = np.hypot(X - x0, Z - z0)
    P = level(g[D < R])
    fx, fz = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}[site.rot]
    c.clear_plants(D < R + 5, g)
    terrace(c, g, D, R, P, st, r)
    G = P + 1
    # The gate, facing the road: a broad arch between two piers.
    ex, ez = abs(fz), abs(fx)
    for k in range(R - 3, R + 2):
        px, pz = x0 + fx * k, z0 + fz * k
        c.box(px - 4 * ex, G - 3, pz - 4 * ez, px + 4 * ex, G + 7, pz + 4 * ez, st.wall)
        for w in range(-2, 3): c.box(px + w * ex, G, pz + w * ez, px + w * ex, G + 5 - (abs(w) == 2), pz + w * ez, AIR)
        c.box(px - 2 * ex, P, pz - 2 * ez, px + 2 * ex, P, pz + 2 * ez, st.road)
        for w in (-4, 4):
            c.set(px + w * ex, G + 8, pz + w * ez, st.trim)
            if k == R - 1: c.set(px + w * ex, G + 9, pz + w * ez, "lantern")
    # The tower stands at the back, tall enough to be seen from the foot of the road.
    q, floors = r.i(5, 6), r.wpick({5: 3, 6: 4, 7: 2, 9: .7})
    tx, tz = x0 - fx * 4, z0 - fz * 4
    face = {0: "south", 1: "west", 2: "north", 3: "east"}[site.rot]
    p = round_tower(ctx, st, q, floors, 5, r.pick(["cone", "flat"]), r.f(.05, .3), min(40, max(10, P - int(g[D < R + 6].min()) + 3)), (face,), .55, r.pick(["library", "barracks", "home"]))
    c.stamp(p, tx + p.o[0], G, tz + p.o[2])
    y = G + (floors - 1) * 5
    m = q - 4                                                      # clear of the stair, which hugs the wall
    spots = [(m, 0, "west"), (-m, 0, "east"), (0, m, "north"), (0, -m, "south")]
    for dx, dz, f in r.shuffled(spots):
        if not c.air(tx + dx, y - 1, tz + dz):
            c.box(tx + dx, y, tz + dz, tx + dx, y + 1, tz + dz, AIR); ctx.hoard(c, tx + dx, y, tz + dz, f); break
    for dx, dz, f in spots:
        if not c.air(tx + dx, G + 4, tz + dz) and c.air(tx + dx, G + 5, tz + dz): ctx.lectern(c, tx + dx, G + 5, tz + dz, f); break
    # Beside it, a guardhouse for those who kept the road.
    s = r.pick([-1, 1])
    bx, bz = x0 + s * 8 * ex + fx * 2, z0 + s * 8 * ez + fz * 2
    b = building(ctx, st, 7, 7, 1, 5, "gable", "barracks", r.f(.3, .7), 4, 6, False, .5, .7)
    k = {(1, 0): 1, (-1, 0): 3, (0, 1): 2, (0, -1): 0}[(s * ex, s * ez)]
    b2 = b.rotated(k)
    c.stamp(b, bx - b2.arr.shape[0] // 2, G, bz - b2.arr.shape[2] // 2, k)
    ax, az = x0 - s * 8 * ex + fx * 3, z0 - s * 8 * ez + fz * 3
    c.box(ax - 1, P, az - 1, ax + 1, P, az + 1, st.trim); c.set(ax, G, az, "campfire[lit=true]"); c.set(ax + ex, G, az + ez, f"{st.wood}_log[axis=x]")
    site.gate = (x0 + fx * (R + 2), z0 + fz * (R + 2), P)
    site.entrance = (x0 + fx * (R - 5), G, z0 + fz * (R - 5))
    more = weather(c, ctx, np.where(D < R, P, g), D < R + 4)
    return c.commit(), dict(floors=floors, altitude=G, **more)
