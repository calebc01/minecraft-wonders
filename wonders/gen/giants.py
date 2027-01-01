"""Things too large to be sensible: the world tree, a leviathan's bones, and lighthouses nobody tends."""
import math
import numpy as np
from ..blocks import AIR, B, STATES, is_air, is_leaf
from ..styles import STONE, WHITE, surface_style
from ..voxel import Mix, arch, helix, landing, noise, overgrow, rubble
from ..world import Canvas
from .hermit import wood_for
from .parts import candles, full, furnish, ladder_shaft, round_tower, skull
from .small import vault, ground_at

BONE = Mix("bone_block*6 bone_block[axis=x]*2 calcite*2")


# -- the world tree ----------------------------------------------------------------

def leaves(c, r, x, y, z, R, h, ids):
    """An irregular cushion of foliage, only where there is still air."""
    k = int(R + 2)
    q = c.view(x - k, y - int(h) - 1, z - k, x + k, y + int(h) + 1, z + k)
    if q is None: return
    a, X, Y, Z = q
    n = noise(r, a.shape, 5, 2)
    m = ((X - x) / R) ** 2 + ((Z - z) / R) ** 2 + ((Y - y) / h) ** 2 + .38 * n < 1
    m &= (a == AIR) & (r.g.random(a.shape) < .93)
    a[m] = ids.sample(r, int(m.sum()))


def tree(world, ctx, site):
    r = ctx.rng
    x, z, H = site.x, site.z, site.H
    c = Canvas(world, r, x - 52, z - 52, x + 52, z + 52)
    g = c.ground()
    G = int(np.median(g[x - 9 - c.o[0]:x + 10 - c.o[0], z - 9 - c.o[2]:z + 10 - c.o[2]])) + 1
    w = wood_for(r, site.biome)
    bark, plank = Mix(f"{w}_wood*9 stripped_{w}_wood*.5"), f"{w}_planks"
    leaf = Mix(f"{w}_leaves[persistent=true]*12 azalea_leaves[persistent=true]*1.2 flowering_azalea_leaves[persistent=true]*.5")
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    D = np.hypot(X - x, Z - z)
    c.clear_plants(D < 23, g)
    base = G - 20
    top = G + H
    ph = r.f(0, 6.28)
    # Trunk, flaring into buttresses.
    ang = np.arctan2(np.broadcast_to(Z - z, D.shape), np.broadcast_to(X - x, D.shape))
    for y in range(G - 12, top + 7):
        f = 11 * math.exp(-max(0, y - G + 1) / 7) if y > G - 5 else 6
        rad = 10 - 1.8 * max(0, y - G) / H + f * (.45 + .55 * np.cos(ang * 6 + ph + (y - G) * .015)) + .6 * np.cos(ang * 11 - ph)
        m = D <= np.maximum(8.6, rad)
        col = c.arr[:, y - c.o[1], :]
        col[m] = bark.sample(r, int(m.sum()))
    # Roots running out over the ground.
    for k in range(9):
        a, bend = k * 6.283 / 9 + r.f(-.2, .2), r.f(-.012, .012)
        L = r.i(20, 34)
        for q in range(11, L * 2):
            if q > L: break
            px, pz = x + math.cos(a + bend * (q - 11)) * q, z + math.sin(a + bend * (q - 11)) * q
            i, j = int(round(px)), int(round(pz))
            y = int(g[i - c.o[0], j - c.o[2]]) + max(-1, round(3.4 * (1 - q / L) + math.sin(q * .5)))
            s = 1 if q < L * .7 else 0
            c.box(i - s, y - 2, j - s, i + s, y, j + s, bark)
    # Limbs: broad enough to walk, each ending in a platform hidden in leaves.
    levels = [G + int(H * t) for t in (.42, .62, .82)]
    limbs = []
    for n, y in enumerate(levels):
        a0 = r.f(0, 6.28)
        for k in range(2 if n else 3):
            limbs.append((y, a0 + k * (3.14 if n else 2.09) + r.f(-.3, .3), r.i(27, 35) - 5 * n))
    for y, a, L in limbs:
        tx, tz = x + math.cos(a) * L, z + math.sin(a) * L
        for q in range(6, L + 1):
            px, pz = x + math.cos(a) * q, z + math.sin(a) * q
            t = 3.4 - 1.6 * q / L
            c.where((px - 5, y - 1 - int(2 * t), pz - 5, px + 5, y - 1, pz + 5), lambda X_, Y, Z_: (X_ - px) ** 2 + (Z_ - pz) ** 2 + (Y - y + 1 + t * .7) ** 2 <= t * t + .4, bark)
        leaves(c, r, int(tx), y + 5, int(tz), r.i(12, 15), 8, leaf)
        leaves(c, r, int(x + math.cos(a + .35) * L * .8), y + 9, int(z + math.sin(a + .35) * L * .8), 9, 6, leaf)
    leaves(c, r, x, top + 3, z, 27, 15, leaf); leaves(c, r, x + r.i(-8, 8), top + 13, z + r.i(-8, 8), 16, 9, leaf)
    for k in range(5): a = r.f(0, 6.28); leaves(c, r, x + int(math.cos(a) * 18), top - r.i(2, 9), z + int(math.sin(a) * 18), 11, 7, leaf)
    # Hollow it out: stair, ring landings, walkways along the limbs.
    y1 = top
    c.cyl(x, z, 5, base, y1 + 3, AIR)
    helix(c, x, z, 1, 5, base, y1, 10, plank, w, "round", r.f(), 4, 1)
    c.cyl(x, z, 0, base, y1 + 3, f"stripped_{w}_log")
    for y in range(base + 4, y1, 9): c.set(x, y, z, "shroomlight")

    def ring(y):
        c.cyl(x, z, 7, y - 1, y - 1, plank, 5); c.cyl(x, z, 7, y, y + 3, AIR, 5)
    for y in levels + [G, base, y1]: ring(y)
    for y, a, L in limbs:
        for q in np.arange(6, L + 2, .5):
            for o in (-1, -.5, 0, .5, 1):
                i, j = round(x + math.cos(a) * q - math.sin(a) * o), round(z + math.sin(a) * q + math.cos(a) * o)
                c.box(i, y, j, i, y + 3, j, AIR); c.set(i, y - 1, j, plank if q % 5 < .6 else bark)
        i, j = round(x + math.cos(a) * L), round(z + math.sin(a) * L)
        nest(c, ctx, w, plank, i, y, j, a)
    # Crown: a lookout in the leaves.
    c.cyl(x, z, 9, y1 - 1, y1 - 1, plank, 5); c.cyl(x, z, 9, y1, y1 + 4, AIR, 5); c.cyl(x, z, 5, y1, y1 + 4, AIR, 0)
    c.cyl(x, z, 9, y1, y1, f"{w}_fence", 8)
    ctx.chest(c, x + 7, y1, z, "west", "rich", 1); c.set(x - 7, y1, z, "lantern"); ctx.lectern(c, x, y1, z + 7, "north")
    # The door between two roots.
    a = (math.pi - ph) / 6 + r.i(0, 5) * math.pi / 3
    lvl = G
    for q in np.arange(6, 26, .5):
        i, j = round(x + math.cos(a) * q), round(z + math.sin(a) * q)
        if q > 13:
            gy = int(g[i - c.o[0], j - c.o[2]]) + 1
            if q % 1 == 0: lvl += (gy > lvl) - (gy < lvl)
        for o in (-1, -.5, 0, .5, 1):
            i, j = round(x + math.cos(a) * q - math.sin(a) * o), round(z + math.sin(a) * q + math.cos(a) * o)
            c.box(i, lvl, j, i, lvl + 4, j, AIR); c.set(i, lvl - 1, j, plank if q < 13 else "rooted_dirt" if r.ch(.5) else "moss_block")
    c.set(round(x + math.cos(a + .28) * 13), G + 3, round(z + math.sin(a + .28) * 13), "shroomlight")
    heart(c, ctx, w, x, base, z)
    site.entrance = (round(x + math.cos(a) * 22), lvl, round(z + math.sin(a) * 22))
    site.home = (x + 6, G, z)
    return c.commit(), dict(wood=w, height=H, limbs=len(limbs))


def nest(c, ctx, w, plank, x, y, z, a):
    """What people once built at the end of a limb."""
    r = ctx.rng
    c.cyl(x, z, 5, y - 1, y - 1, plank); c.cyl(x, z, 5, y, y + 4, AIR); c.cyl(x, z, 5, y, y, f"{w}_fence", 4)
    for q in (2, 3, 4, 5, 6):                           # keep the way in open
        for o in (-1, 0, 1):
            i, j = round(x - math.cos(a) * q - math.sin(a) * o), round(z - math.sin(a) * q + math.cos(a) * o)
            c.box(i, y, j, i, y + 3, j, AIR)
            if c.air(i, y - 1, j): c.set(i, y - 1, j, plank)
    c.box(x, y, z, x, y + 3, z, f"{w}_log"); c.cyl(x, z, 3, y + 4, y + 4, plank); c.cyl(x, z, 2, y + 5, y + 5, f"{w}_slab")
    c.set(x + 1, y + 3, z, "lantern[hanging=true]")
    dx, dz = round(math.cos(a) * 3), round(math.sin(a) * 3)
    face = ("west" if dx > 0 else "east") if abs(dx) >= abs(dz) else ("north" if dz > 0 else "south")
    ctx.chest(c, x + dx, y, z + dz, face, r.pick(["rich", "common", "library", "home"]), .85)
    k = r.i(0, 3)
    p = (x - dz, z + dx)
    if k == 0: ctx.lectern(c, p[0], y, p[1], "south")
    elif k == 1: c.set(p[0], y, p[1], "beehive[facing=south,honey_level=5]")
    elif k == 2: c.box(p[0], y, p[1], p[0], y + 1, p[1], "bookshelf")
    else: ctx.pot(c, p[0], y, p[1])


def heart(c, ctx, w, x, y, z):
    """The chamber the roots grew around."""
    r = ctx.rng
    c.where((x - 16, y, z - 16, x + 16, y + 11, z + 16), lambda X, Y, Z: (((X - x) / 15) ** 2 + ((Z - z) / 15) ** 2 + ((Y - y) / 10) ** 2 <= 1) & ((X - x) ** 2 + (Z - z) ** 2 > 30), AIR)
    c.cyl(x, z, 16, y - 2, y - 1, Mix("moss_block*5 rooted_dirt*3 mud")); c.cyl(x, z, 14, y - 1, y - 1, "water", 11); c.cyl(x, z, 6, y - 1, y - 1, f"{w}_planks", 5)
    for k in range(10):                                  # roots hanging through the roof and down the walls
        a = k * .628 + r.f(-.2, .2)
        if k == 0: continue
        for q in np.arange(8, 15.5, .5):
            i, j = round(x + math.cos(a) * q), round(z + math.sin(a) * q)
            yy = y + int(10 * math.sqrt(max(0, 1 - (q / 15) ** 2)))
            c.box(i, max(y - 1, yy - 1), j, i, yy + 1, j, f"{w}_wood")
        if r.ch(.5): c.box(round(x + math.cos(a) * 14), y - 1, round(z + math.sin(a) * 14), round(x + math.cos(a) * 14), y + 6, round(z + math.sin(a) * 14), f"{w}_wood")
    for _ in range(26):
        a, q = r.f(0, 6.28), r.f(6, 14)
        i, j = x + round(math.cos(a) * q), z + round(math.sin(a) * q)
        yy = next((k for k in range(y + 1, y + 13) if not c.air(i, k, j)), None)
        if yy and c.air(i, yy - 1, j): c.set(i, yy - 1, j, "hanging_roots"); c.set(i, yy, j, "rooted_dirt")
        if yy and r.ch(.35): c.set(i, yy, j, "shroomlight")
    i = x + 9
    for k in range(10, 15): c.set(x + k, y - 1, z, "moss_block"); c.set(x + k, y - 1, z + 1, "moss_block")
    c.set(i, y, z, "amethyst_block"); ctx.hoard(c, i, y + 1, z, "west")
    for a, b in ((0, 1), (0, -1), (1, 0)): c.set(i + a, y, z + b, "amethyst_cluster[facing=up]")
    for a in (2.2, 3.6): ctx.chest(c, x + round(math.cos(a) * 9), y, z + round(math.sin(a) * 9), "south", r.pick(["crypt", "rich"]), .8)
    for _ in range(14):
        a, q = r.f(0, 6.28), r.f(7, 10)
        p = (x + round(math.cos(a) * q), y, z + round(math.sin(a) * q))
        if c.air(*p) and c.get(p[0], y - 1, p[2]) == B("moss_block"): c.set(*p, r.pick(["azalea", "moss_carpet", "flowering_azalea", "moss_carpet"]))
    ctx.secret = "root"


# -- bones -------------------------------------------------------------------------------

def bones(world, ctx, site):
    """A skeleton the size of a cathedral, half sunk in the ground."""
    r = ctx.rng
    x, z = site.x, site.z
    ax = site.rot                                         # 0: lies along x, 1: along z
    L = 56
    p = lambda u, w: (x + u, z + w) if ax == 0 else (x + w, z + u)
    a, b = p(-L // 2 - 8, -15), p(L // 2 + 6, 15)
    c = Canvas(world, r, a[0], a[1], b[0], b[1])
    g = c.ground()
    m = np.zeros(g.shape, bool)
    a, b = p(-L // 2 - 6, -12), p(L // 2 + 3, 12)
    m[a[0] - c.o[0]:b[0] - c.o[0] + 1, a[1] - c.o[2]:b[1] - c.o[2] + 1] = True
    c.clear_plants(m, g)
    gy = lambda u, w=0: int(g[p(u, w)[0] - c.o[0], p(u, w)[1] - c.o[2]]) + 1
    med = int(np.median(g[m])) + 1
    bend = r.f(-5, 5)
    sway = lambda u: round(bend * math.sin((u + L / 2) / L * 5))
    put = lambda u, y, w, mat=BONE: c.set(p(u, w)[0], y, p(u, w)[1], mat)
    H = r.i(11, 14)
    spine = {}
    for u in range(-L // 2 + 6, L // 2 + 1):
        t = (u + L / 2 - 6) / (L - 6)
        y = med + round(H * math.sin(math.pi * min(1, t * 1.25 + .16)) ** .8) - (1 if t < .8 else 3) if t < .67 else med + round(H * .32 * (1 - (t - .67) / .33)) - 1
        spine[u] = y
        s = 1 if t < .75 else 0
        for w in range(-s, s + 1):
            put(u, y, sway(u) + w); put(u, y - 1, sway(u) + w) if s else None
        if u % 3 == 0 and t < .8: put(u, y + 1, sway(u)); put(u, y + 2, sway(u))
    for u in range(-12, 13, 4):                           # ribs
        y0, W = spine[u] - 1, 9 - abs(u) // 5
        for s in (-1, 1):
            stop = 3.0 if r.ch(.72) else r.f(1.2, 2.2)
            for q in np.arange(0, stop, .06):
                w, y = s * W * math.sin(q), med - 2 + (y0 - med + 2) * (1 + math.cos(q)) / 2
                w, y = round(w), round(y)
                put(u, y, sway(u) + w); put(u, y, sway(u) + w + s) if q < 1.6 else None
    skull_(c, ctx, p, put, -L // 2 + 1, sway(-L // 2 + 6), med, r)
    # Those who came to look, and what the wind has covered.
    sand = STATES[int(c.orig[x - c.o[0], g[x - c.o[0], z - c.o[2]] - c.o[1], z - c.o[2]])][0]
    for _ in range(7):
        u, w = r.i(-16, 16), r.i(-6, 6)
        ctx.suspicious(c, *p(u, w)[:1], gy(u, w) - 1, p(u, w)[1], "sand" if "sand" in sand else "gravel")
    for _ in range(90):
        u, w = r.i(-22, 20), r.i(-9, 9)
        put(u, gy(u, w) - 1, w, r.pick(["soul_soil", "coarse_dirt", "soul_soil"]) if c.get(p(u, w)[0], gy(u, w) - 1, p(u, w)[1]) != B("suspicious_gravel") else "suspicious_gravel") if r.ch(.5) and "sand" not in sand and STATES[c.get(p(u, w)[0], gy(u, w) - 1, p(u, w)[1])][0] in ("grass_block", "dirt", "podzol", "stone") else None
    u, w = 8, sway(8)
    put(u, gy(u, w + 2), w + 2, "campfire[lit=false]")
    q = p(u + 2, w - 1); ctx.chest(c, q[0], gy(u + 2, w - 1), q[1], "south", "common", .9)
    e = p(-L // 2 + 4, 13)
    site.entrance = (*e[:1], gy(-L // 2 + 4, 13), e[1])
    return c.commit(), dict(length=L + 8, height=H)


def skull_(c, ctx, p, put, u0, w0, y0, r):
    """Head lowered to the ground, jaws open: you can walk in between the teeth."""
    for u in range(-9, 8):
        t = (u + 9) / 16
        W = round(3 + 3 * t ** .8)
        for w in range(-W, W + 1):
            edge = abs(w) == W
            roof = y0 + 4 + round(4 * math.sin(math.pi * min(1, t * .75 + .1))) - (abs(w) > W - 2)
            for y in range(y0 - 1, roof + 1):
                if y == y0 - 1: put(u, y, w0 + w)
                elif y >= roof - 1 or (edge and (y > y0 + 2 or u > 1)) or (u == 7 and y > y0 + 3): put(u, y, w0 + w)
                else: put(u, y, w0 + w, AIR)
            if edge and u <= 1 and u % 2 == 0: put(u, y0, w0 + w, "calcite"); put(u, y0 + 2, w0 + w, "calcite")
            if u == -9 and w % 2 == 0: put(u, y0 + 2, w0 + w, "calcite"); put(u, y0 + 3, w0 + w)
    for s in (-1, 1):                                     # eye sockets, faintly lit
        for u in (0, 1, 2):
            for y in (y0 + 4, y0 + 5, y0 + 6): put(u, y, w0 + s * 5, AIR); put(u, y, w0 + s * 6, AIR)
        for u in (3, 4, 5): 
            for h in range(4 + u - 3): put(u + 2 + h // 2, y0 + 7 + h, w0 + s * (3 + (u - 3) // 2 + h // 3))      # horns
    q = p(5, w0)
    c.set(q[0], y0, q[1], "bone_block"); ctx.hoard(c, q[0], y0 + 1, q[1], "west" if q[1] == p(0, w0)[1] else "north")
    for s in (-1, 1): put(5, y0, w0 + 2 * s, "soul_lantern")
    ctx.spawner(c, p(3, w0)[0], y0 + 5, p(3, w0)[1], "hall", .4)


# -- lighthouse ---------------------------------------------------------------------------

def lighthouse(world, ctx, site):
    r = ctx.rng
    x, z = site.x, site.z
    c = Canvas(world, r, x - 18, z - 18, x + 18, z + 18)
    g = c.ground()
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    D = np.hypot(X - x, Z - z)
    G = max(64, int(np.median(g[D < 8])) + 1)
    c.clear_plants(D < 12, g)
    st = r.pick([STONE, WHITE])()
    c.cyl(x, z, 11, min(int(g[D < 11].min()), G) - 3, G - 1, st.wall); c.cyl(x, z, 11, G, G + 40, AIR); c.cyl(x, z, 10, G - 1, G - 1, st.floor)
    fl = r.wpick({5: 3, 6: 4, 7: 3, 10: .8})
    door = r.pick(["north", "south", "east", "west"])
    p = round_tower(ctx, st, 7, fl, 5, "flat", 0, 10, (door,), .45, r.pick(["library", "home", "barracks"]))
    c.stamp(p, x + p.o[0], G, z + p.o[2])
    y, band = G + fl * 5, r.pick(["red_terracotta", "blue_terracotta", "black_terracotta"])
    for k in range(2, fl * 5, 10): c.cyl(x, z, 7, G + k, G + k + 3, band, 6, only=lambda a: ~is_air[a])
    # The lamp still burns.
    c.cyl(x, z, 5, y + 2, y + 6, "glass", 4)
    for k in range(8): c.box(x + round(math.cos(k * .785) * 5), y, z + round(math.sin(k * .785) * 5), x + round(math.cos(k * .785) * 5), y + 7, z + round(math.sin(k * .785) * 5), st.pillar)
    c.cyl(x, z, 6, y + 7, y + 7, st.trim); c.cone(x, z, 6, y + 8, 8, "waxed_exposed_cut_copper"); c.box(x, y + 15, z, x, y + 17, z, "lightning_rod")
    c.box(x - 1, y + 3, z - 1, x + 1, y + 5, z + 1, "sea_lantern"); c.box(x, y + 6, z, x, y + 6, z, "iron_chain[axis=y]")
    for s in ((2, 2), (-2, 2), (2, -2), (-2, -2)):
        if not c.air(x + s[0], y - 1, z + s[1]) and c.air(x + s[0], y, z + s[1]):
            ctx.chest(c, x + s[0], y, z + s[1], "south", "rich", 1); break
    # Smugglers' cellar under the hatch outside the door.
    dx, dz = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[door]
    hx, hz = x + (0 if dx else 9), z + (9 if dx else 0)
    vault(c, ctx, st, hx, hz, G - 11, 4)
    ladder_shaft(c, hx, hz, G - 11, G - 1, st.wall)
    c.box(hx, G, hz, hx, G + 2, hz, AIR)
    ctx.chest(c, hx + 4, G - 11, hz, "west", "rich", .8); c.set(hx - 4, G - 11, hz, "barrel[facing=up]")
    site.entrance = (x + dx * 10, G, z + dz * 10)
    site.home = (x, G, z)
    return c.commit(), dict(height=y + 15 - G)
