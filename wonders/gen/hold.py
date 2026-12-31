"""Dwarf-holds: a colossal pillared hall, a chasm with a slender bridge, a throne rotunda, side halls and mines."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..styles import BLACK, DEEP
from ..voxel import Mix, Vox, arch, helix, landing, noise, rubble
from ..world import Canvas
from .parts import (battlement, candles, column, full, furnish, gallery, lantern, maze, sarcophagus, skull, stairwell, statue, vaulted)

ROCK = Mix("deepslate*5 cobbled_deepslate tuff")


def _room(ctx, st, w, d, h, vault=True):
    v = Vox(ctx.rng, -3, -5, -3, w + 2, h + 10, d + 2)
    if vault:
        nx = max(1, round(w / 9))
        nz = max(1, round(d / 9))
        c = vaulted(v, [round(k * (w - 1) / nx) for k in range(nx + 1)], [round(k * (d - 1) / nz) for k in range(nz + 1)], 0,
                    h - 4, 4, st.wall, st.floor, full(st.stair), st.pillar, st.trim, 2, pr=1, glow=.45)
    else:
        v.box(-2, -2, -2, w + 1, h + 2, d + 1, st.wall); v.box(0, 0, 0, w - 1, h - 1, d - 1, AIR)
        v.box(0, -1, 0, w - 1, -1, d - 1, st.floor)
        c = lambda X, Z: h - 1
    m = w // 2
    arch(v, "x", m - 2, m + 2, d - 1, d + 2, 0, 4, st.wall, 8, st.trim)
    return v, c, m


def forge(ctx, st):
    w, d = 23, 21
    v, c, m = _room(ctx, st, w, d, 12)
    r = ctx.rng
    v.box(2, -2, 1, w - 3, -2, 4, "magma_block"); v.box(2, -1, 1, w - 3, -1, 4, "lava")
    for x in range(3, w - 3, 5):                               # lava falls from the wall
        v.box(x, 0, 0, x, 7, 0, AIR); v.set(x, 7, 0, "lava"); v.tick(x, 7, 0, "lava")
        v.box(x - 1, 8, 0, x + 1, 8, 0, st.trim)
    for x in (m - 6, m, m + 6):
        v.box(x - 1, 0, 7, x + 1, 0, 9, "polished_blackstone_bricks")
        v.set(x, 1, 8, f"{r.pick(['anvil', 'chipped_anvil', 'damaged_anvil'])}[facing=north]")
        v.set(x - 2, 0, 8, "water_cauldron[level=3]"); v.set(x + 2, 0, 8, f"blast_furnace[facing=south]")
        for y in range(3, 7): v.set(x + 3, y + 1, 7, "iron_chain[axis=y]") if v.get(x + 3, y + 2, 7) == AIR else None
    furnish(v, ctx, st, 0, 6, w - 1, d - 1, 0, 8, "smith", .9)
    return v


def treasury(ctx, st):
    w, d = 19, 21
    v, c, m = _room(ctx, st, w, d, 10)
    r = ctx.rng
    v.box(m - 2, 0, d - 1, m + 2, 5, d - 1, "iron_bars", only=lambda a: a == AIR)
    v.box(m - 1, 0, d - 1, m, 2, d - 1, AIR)
    v.box(m - 3, 0, 1, m + 3, 0, 6, full(st.stair)); v.box(m - 2, 1, 2, m + 2, 1, 5, st.trim)
    ctx.hoard(v, m, 2, 3, "south")
    for s in (-1, 1):
        ctx.hoard(v, m + s * 2, 2, 3, "south") if r.ch(.35) else ctx.chest(v, m + s * 2, 2, 3, "south", "rich")
        for z in (8, 12, 16):
            ctx.chest(v, m + s * 7, 0, z, "west" if s > 0 else "east", "rich", .75)
            for _ in range(3):
                v.set(m + s * r.i(5, 8), 0, z + r.i(-1, 1), r.wpick({"raw_gold_block": 2, "gold_block": 1, "raw_copper_block": 4, "raw_iron_block": 3, "lapis_block": 1}))
            candles(v, m + s * 5, 0, z + 2)
    ctx.spawner(v, m, 0, 10, "hall", .8)
    return v


def tomb(ctx, st):
    w, d = 21, 21
    v, c, m = _room(ctx, st, w, d, 13)
    z = d // 2 - 1
    v.box(m - 3, 0, z - 4, m + 3, 0, z + 4, full(st.stair)); v.box(m - 2, 1, z - 3, m + 2, 1, z + 3, st.trim)
    v.box(m, 2, z - 1, m, 2, z + 1, "smooth_quartz"); v.box(m, 3, z - 1, m, 3, z + 1, "smooth_quartz_slab")
    ctx.hoard(v, m, 2, z, "east")
    v.box(m - 1, 13, z - 1, m + 1, 22, z + 1, AIR); v.box(m - 1, 22, z - 1, m + 1, 22, z + 1, "sea_lantern")   # shaft of light
    ctx.secret = "tomb"
    ctx.lectern(v, m, 1, z + 4, "south")
    for x, zz in ((2, 3), (w - 3, 3), (2, d - 5), (w - 3, d - 5)):
        sarcophagus(v, ctx, x, 0, zz, "z", st.pillar, st.slab + "_slab")
    for _ in range(10): skull(v, ctx.rng.i(1, w - 2), 0, d - 3)
    ctx.spawner(v, m, 0, 1, "crypt", .8)
    return v


def library(ctx, st):
    w, d = 23, 19
    v, c, m = _room(ctx, st, w, d, 10)
    r = ctx.rng
    for z in range(1, d - 5, 3):
        for s in (-1, 1):
            for x in range(3, 10):
                h = r.i(0, 4)
                if h: v.box(m + s * x, 0, z, m + s * x, h - 1, z, Mix("bookshelf*6 cobweb*.4 dark_oak_planks"))
    v.box(m - 1, 0, 1, m + 1, 0, 2, st.trim); v.set(m, 1, 1, "enchanting_table")
    ctx.lectern(v, m - 1, 1, 2, "south"); ctx.lectern(v, m + 1, 1, 2, "south")
    for x in (1, w - 2): ctx.chest(v, x, 0, d - 3, "north", "library", .95)
    ctx.chest(v, m, 0, 3, "south", "library", .7)
    for x in (m - 1, m + 1): candles(v, x, 0, d - 5)
    return v


def barracks(ctx, st):
    w, d = 25, 17
    v, c, m = _room(ctx, st, w, d, 9)
    r = ctx.rng
    for x in range(1, w - 1, 3):
        for y in (0, 2):
            if r.ch(.75):
                v.box(x, y, 1, x, y, 2, "dark_oak_slab[type=top]")
                v.set(x, y + 1, 1, "white_carpet")
        v.box(x + 1, 0, 1, x + 1, 3, 1, "dark_oak_fence")
        if r.ch(.35): ctx.chest(v, x, 0, 3, "south", "barracks", .8)
    furnish(v, ctx, st, 0, 6, w - 1, d - 1, 0, 6, "barracks", .8)
    ctx.spawner(v, m, 0, 7, "hall", .9)
    return v


def feast(ctx, st):
    w, d = 21, 27
    v, c, m = _room(ctx, st, w, d, 11)
    r = ctx.rng
    for s in (-1, 1):
        for z in range(3, d - 6):
            if r.ch(.85):
                v.set(m + s * 5, 0, z, "dark_oak_slab[type=top]")
                if r.ch(.2): candles(v, m + s * 5, 1, z)
            if r.ch(.7): v.set(m + s * 7, 0, z, f"dark_oak_stairs[facing={'east' if s > 0 else 'west'}]")
            if r.ch(.7): v.set(m + s * 3, 0, z, f"dark_oak_stairs[facing={'west' if s > 0 else 'east'}]")
    v.box(m - 1, 0, 5, m + 1, 0, d - 8, st.trim); v.box(m, 0, 6, m, 0, d - 9, "campfire[lit=true]")
    for x in range(1, w - 1, 2):
        for y in range(r.i(1, 3)): v.set(x, y, 0, "barrel[facing=south]")
    for z in (8, 16): lantern(v, m, int(c(m, z)) + 1, z, 4)
    furnish(v, ctx, st, 0, 0, w - 1, d - 2, 0, 6, "hall", .7)
    return v


def cistern(ctx, st):
    w, d = 25, 25
    v, c, m = _room(ctx, st, w, d, 9)
    v.box(-1, -5, -1, w, -2, d, st.wall)
    v.box(1, -4, 1, w - 2, -1, d - 4, "water", only=lambda a: a != B(st.pillar))
    v.box(m - 1, -1, 1, m + 1, -1, d - 4, st.floor); v.box(m - 1, -1, 10, m + 1, -1, 13, "water")
    ctx.chest(v, m, 0, 1, "south", "rich", 1)
    for x in (m - 1, m + 1): v.set(x, 0, 1, "sea_lantern")
    ctx.chest(v, m + 6, -4, 8, "south", "deep", .8)
    return v


ROOMS = dict(forge=forge, treasury=treasury, tomb=tomb, library=library, barracks=barracks, feast=feast, cistern=cistern)


def make_hold(ctx, F):
    """Build the hold as a local piece. Returns (piece, stair centre z, info)."""
    r = ctx.rng
    st = DEEP() if r.ch(.7) else BLACK()
    st.light = "lantern"
    nave, aisle, bl = r.pick([15, 17]), r.pick([11, 12]), r.pick([13, 14, 15])
    nb = r.i(6, 8)
    spring, rise = r.i(17, 22), nave // 2 + 3
    hw = nave // 2 + 1 + aisle
    zh = 34
    zc = zh + nb * bl                         # hall end
    gap = r.i(30, 38)                         # chasm width
    zt = zc + gap                             # throne side
    R = r.i(19, 23)
    zR = zt + R + 6
    X = hw + 40
    v = Vox(r, -X, -60 - F, 0, X, spring + rise + 14, zR + R + 6)
    # -- vestibule and great hall ------------------------------------------------
    vaulted(v, [-11, 0, 11], [2, 14, 27], 0, 8, 5, st.wall, st.floor, full(st.stair), st.pillar, st.trim, glow=1)
    v.box(-2, 0, 12, 2, 12, 16, AIR)
    xb = [-hw, -(nave // 2) - 1, nave // 2 + 1, hw]
    zb = [zh + k * bl for k in range(nb + 1)]
    ceil = vaulted(v, xb, zb, 0, spring, rise, st.wall, st.floor, full(st.stair), st.pillar, st.trim, 3, rises=[aisle // 2 + 2, rise, aisle // 2 + 2], glow=.75)
    v.box(-3, -1, zh, 3, -1, zc, "polished_blackstone"); v.box(-4, -1, zh, -4, -1, zc, st.trim); v.box(4, -1, zh, 4, -1, zc, st.trim)
    for k in range(nb):                       # floor medallions
        v.where((-3, -1, zb[k], 3, -1, zb[k + 1]), lambda X_, Y, Z: (abs(X_) + abs(Z - zb[k] - bl // 2) == 3) & (Y == Y), "gilded_blackstone" if r.ch(.5) else st.trim)
    for s in (-1, 1):                         # lava channels light the aisles from below
        x = s * (nave // 2 + 5)
        v.box(x, -3, zh + 2, x + s, -3, zc - 4, st.wall); v.box(x - 1, -3, zh + 1, x + 2, -2, zc - 3, st.wall)
        lo, hi = sorted((x, x + s))
        v.box(lo, -2, zh + 2, hi, -2, zc - 4, "lava"); v.box(lo, -1, zh + 2, hi, -1, zc - 4, AIR)
        for z in range(zh + 2, zc - 3):
            if r.ch(.2) or z % bl < 3: v.box(lo, -1, z, hi, -1, z, "iron_bars" if z % bl >= 3 else full(st.stair))
    arch(v, "x", -4, 4, 26, zh + 1, 0, 9, st.wall, 15, st.trim)
    v.box(-5, -2, 26, 5, -1, zh, st.floor, only=lambda a: a == 0)              # no crack under the gate when a cave lies below
    for k in range(nb):
        z = (zb[k] + zb[k + 1]) // 2
        if r.ch(.85): lantern(v, 0, int(ceil(0, z)) + 1, z, r.i(8, 15), "lantern")
        for s in (-1, 1):
            if r.ch(.5): lantern(v, s * (nave // 2 + 1 + aisle // 2), int(ceil(s * (nave // 2 + 1 + aisle // 2), z)) + 1, z, r.i(5, 9), "soul_lantern")
    for x in (xb[1], xb[2]):                  # some pillars have fallen
        for z in zb[1:-1]:
            if r.ch(.16):
                h = r.i(5, 12)
                n = noise(r, (9, 9), 3)
                v.where((x - 4, h - 2, z - 4, x + 4, spring - 2, z + 4), lambda X_, Y, Z: Y > h + n[X_ - x + 4, Z - z + 4] * 3, AIR,
                        only=lambda a: a != 0)
                rubble(v, x + r.i(-3, 3), 0, z + r.i(-3, 3), 4, st.rubble, 3)
    for _ in range(r.i(4, 8)):
        rubble(v, r.i(-hw + 4, hw - 4), 0, r.i(zh + 4, zc - 6), r.i(2, 4), st.rubble)
    # -- chasm -------------------------------------------------------------------
    y0, y1 = -57 - F, spring + 6
    bx = (-X + 6, y0, zc - 6, X - 6, y1, zt + 6)
    n1 = noise(r, (2 * X - 11, y1 - y0 + 1), 14, 2)
    n2 = noise(r, (2 * X - 11, y1 - y0 + 1), 14, 2)

    def rift(X_, Y, Z):
        q, w = n1[X_ + X - 6, Y - y0], n2[X_ + X - 6, Y - y0]
        e = np.clip((np.abs(X_) - 30) / (X - 36), 0, 1) * gap * .6       # narrows toward its ends
        t = np.clip((Y - 6) / (y1 - 6), 0, 1) ** 2 * gap * .45
        return (Z > zc + 1 + q * 5 * (Y < -3) + e + t) & (Z < zt - 1 + w * 5 * (Y < -3) - e - t)
    v.where((bx[0] - 2, y0 - 1, bx[2] - 2, bx[3] + 2, y1 + 2, bx[5] + 2), lambda X_, Y, Z: rift(np.clip(X_, bx[0], bx[3]), np.clip(Y, y0, y1), Z), ROCK,
            only=lambda a: a == 0)
    v.where(bx, rift, AIR)
    v.where((bx[0], y0, bx[2], bx[3], -53 - F, bx[5]), rift, "lava")
    v.box(-hw, 0, zc - 4, hw, spring - 3, zc + 5, AIR); v.box(-hw, -1, zc - 4, hw, -1, zc, st.floor)
    v.box(-hw, -3, zc, hw, -1, zc + 1, full(st.stair))
    for k in range(r.i(3, 6)):                # stone fangs rising out of the lava
        x, z = r.i(-X + 14, X - 14), zc + gap // 2 + r.i(-8, 8)
        if abs(x) > 5: v.cone(x, z, r.i(2, 4), y0, r.i(10, 26), "blackstone")
    for s in (-1, 1):                         # lava falls into the rift
        if r.ch(.8):
            x = s * r.i(12, 30)
            v.box(x, r.i(4, 14), zt + 1, x, 16, zt + 9, AIR, only=lambda a: False)
            v.set(x, -4, zc + 2, "lava"); v.tick(x, -4, zc + 2, "lava")
    # The bridge: three wide, no parapet, one long arch.
    n = noise(r, (3, gap + 9), 4)
    for z in range(zc - 1, zt + 4):
        t = (z - zc - gap / 2) / (gap / 2)
        depth = int(1 + 9 * t ** 4 + 1.5 * t * t)
        rise_ = int(round(3 * (1 - t * t))) if abs(t) < 1 else 0
        for x in (-1, 0, 1):
            if x and n[x + 1, z - zc + 1] > .62: continue
            v.box(x, rise_ - 1 - depth, z, x, rise_ - 1, z, st.wall)
        v.box(-1, rise_, z, 1, rise_ + 4, z, AIR)
        if z % 8 == 0 and abs(t) < 1:
            for x in (-1, 1): v.set(x, rise_ - 1, z, st.trim)
            if r.ch(.6): v.set(r.pick([-1, 1]), rise_, z, "lantern")
    # -- throne rotunda -----------------------------------------------------------
    H = 13
    v.cyl(0, zR, R + 3, -4, H + R + 2, st.wall)
    v.where((-R, 0, zR - R, R, H + R, zR + R), lambda X_, Y, Z: (X_ ** 2 + (Z - zR) ** 2 + np.maximum(0, (Y - H) * 1.15) ** 2) <= (R + .3) ** 2, AIR)
    v.cyl(0, zR, R, -1, -1, st.floor)
    for rr in (R - 3, R // 2):
        v.cyl(0, zR, rr, -1, -1, "polished_blackstone", rr - 1)
    for k in range(12):
        a = math.radians(k * 30 + 15)
        x, z = round(math.cos(a) * (R - 4)), zR + round(math.sin(a) * (R - 4))
        column(v, x, z, 0, H + 3, st.pillar, st.trim, 1, "ochre_froglight[axis=y]" if k % 2 else None)
    v.cyl(0, zR, 3, H + R - 7, H + R + 3, AIR); v.cyl(0, zR, 3, H + R + 4, H + R + 5, "sea_lantern")
    v.box(-hw, 0, zt - 1, hw, 14, zt + 5, AIR, only=lambda a: a != 0)
    v.box(-12, -5, zt - 2, 12, -1, zt + 8, st.wall); v.box(-9, 0, zt - 2, 9, 12, zt + 5, AIR)
    v.box(-13, 0, zt + 4, 13, 18, zt + 8, st.wall)
    arch(v, "x", -4, 4, zt + 3, zR - R + 3, 0, 9, st.wall, 15, st.trim)
    for k in range(4):
        v.box(-6 + k, k, zR + R - 11 + k, 6 - k, k, zR + R - 2, full(st.stair) if k % 2 else st.trim)
        v.box(-6 + k, k, zR + R - 11 + k, 6 - k, k, zR + R - 11 + k, f"{st.stair}_stairs[facing=south]")
    tz = zR + R - 5
    v.box(-2, 4, tz + 1, 2, 9, tz + 2, st.pillar); v.box(-1, 10, tz + 1, 1, 11, tz + 1, "gilded_blackstone")
    v.set(0, 4, tz, f"{st.stair}_stairs[facing=south]")
    for s in (-1, 1): v.box(s, 4, tz, s, 5, tz, st.trim); candles(v, s * 3, 4, tz)
    v.box(-1, 0, tz - 1, 1, 2, tz + 1, AIR); ctx.hoard(v, 0, 0, tz + 1, "north"); ctx.chest(v, 1, 0, tz + 1, "north", "rich", .8)
    v.box(-1, 0, tz + 2, 1, 1, zR + R, AIR); v.box(0, 0, tz + 2, 0, 1, zR + R - 1, AIR)            # crawlway behind the throne
    ctx.secret = "throne"
    ctx.lectern(v, 4, 0, zR, "north")
    sm = r.pick([("polished_deepslate", "chiseled_deepslate", "polished_tuff"), ("polished_blackstone", "gilded_blackstone", "polished_andesite")])
    st_ = statue(r, "dwarf", *sm)
    for x in (-R + 1, R - 13): v.stamp(st_, x, 0, zR - 5, 3 if x < 0 else 1)
    for x in (-19, 7): v.stamp(st_, x, 0, zc - 16, 2)
    # -- side halls -----------------------------------------------------------------
    kinds = r.shuffled(["forge", "treasury", "tomb", "library", "barracks", "feast", "cistern"])
    slots = [(s, zh + 14 + 29 * k) for s in (-1, 1) for k in range((nb * bl - 14) // 29)]
    mine_slot = r.pick(slots)
    slots = [q for q in r.shuffled(slots) if q != mine_slot]
    built = []
    for (s, z), k in zip(slots, kinds + kinds):
        p = ROOMS[k](ctx, st)
        q = p.rotated(3 if s < 0 else 1)
        dx, dz = q.arr.shape[0], q.arr.shape[2]
        x = -hw - 5 - dx if s < 0 else hw + 6
        v.stamp(p, x, 0, z - dz // 2, 3 if s < 0 else 1)
        lo, hi = sorted((s * (hw - 1), s * (hw + 9)))
        v.box(lo, -2, z - 4, hi, 8, z + 4, st.wall, only=lambda a: a == 0)
        arch(v, "z", z - 2, z + 2, lo, hi, 0, 4, st.wall, 7, st.trim)
        v.box(lo, -1, z - 2, hi, -1, z + 2, st.floor)
        built.append(k)
    # -- the deeps ---------------------------------------------------------------------
    s, z = mine_slot
    x = s * (hw + 12)
    lo, hi = sorted((s * (hw - 1), x))
    v.box(lo, -2, z - 4, hi, 8, z + 4, st.wall); arch(v, "z", z - 2, z + 2, lo, hi, 0, 4, st.wall, 7, st.trim)
    v.box(lo, -1, z - 2, hi, -1, z + 2, st.floor)
    dy = max(-46 - F, -34)
    phase = stairwell(v, x + s * 5, z, dy, 0, 5, st.wall, st.slab, 8, None, .5 if s > 0 else 0)
    v.cyl(x + s * 5, z, 6, 0, 8, st.wall, 5); v.dome(x + s * 5, 7, z, 6, 5, st.wall, 1.2, AIR)
    v.box(min(x - s, x + s * 2), 0, z - 2, max(x - s, x + s * 2), 4, z + 2, AIR)
    v.box(x - s, -1, z - 2, x + s, -1, z + 2, st.floor)                 # landing
    cell = 11
    px, pz = x + s * 5, z
    nx = min(6, max(3, (abs(px) + 20) // cell))
    gx = px if s < 0 else px - (nx - 1) * cell
    nz = min(9, (zc - 24 - 10) // cell)
    j = min(nz - 1, max(0, (z - 14) // cell))
    gz = z - j * cell
    P, ends = maze(v, ctx, st, gx, gz, nx, nz, cell, dy, "mine", 1, lambda a, b: 8 < b < zc - 14 and abs(a) < X - 7,
                   (0 if s < 0 else nx - 1, j))
    gallery(v, px, pz, dy, 5, st.wall)
    helix(v, px, pz, 1, 5, dy, dy + 7, 8, st.wall, st.slab, "round", phase, 3, 1)
    return v, st, dict(rooms=built, hall=(2 * hw + 1, spring + rise, nb * bl), length=v.hi[2], floor=F)


def build(world, ctx, site):
    r = ctx.rng
    F = site.y
    p, st, info = make_hold(ctx, F)
    q = p.rotated(site.rot)
    dx, dz = q.arr.shape[0], q.arr.shape[2]
    x0, z0 = site.x - dx // 2, site.z - dz // 2
    c = Canvas(world, r, x0 - 2, z0 - 2, x0 + dx + 1, z0 + dz + 1)
    c.stamp(p, x0, F, z0, site.rot)
    # Where did the stair vestibule (local x=0, z=14) end up?
    lx, lz = -p.o[0], 14
    d, w = p.arr.shape[2], p.arr.shape[0]
    for _ in range(site.rot):
        lx, lz, d, w = d - 1 - lz, lx, w, d
    sx, sz = x0 + lx, z0 + lz
    grand_stair(c, ctx, st, sx, sz, F)
    site.entrance = (sx, int(c.ground()[sx - c.o[0], sz - c.o[2]]) + 1, sz)
    n = c.commit()
    return n, info


def grand_stair(c, ctx, st, x, z, F, r=8):
    """The Endless Stair: a wide open well from the hold up to a ruined gate on the surface."""
    g = c.ground()
    gx, gz = x - c.o[0], z - c.o[2]
    zone = g[max(0, gx - 13):gx + 14, max(0, gz - 13):gz + 14]
    G = int(np.median(zone)) + 1
    m = np.zeros(g.shape, bool)
    XX, ZZ = np.ogrid[0:g.shape[0], 0:g.shape[1]]
    m[(XX - gx) ** 2 + (ZZ - gz) ** 2 <= 15 ** 2] = True
    c.clear_plants(m, g)
    c.cyl(x, z, r + 2, F + 14, G - 1, st.wall)
    c.cyl(x, z, 14, G - 4, G - 1, st.wall)
    c.where((x - 14, G, z - 14, x + 14, G + 24, z + 14), lambda X, Y, Z: (X - x) ** 2 + (Z - z) ** 2 <= 14.3 ** 2, AIR)
    c.cyl(x, z, r, F, G + 2, AIR)
    c.cyl(x, z, r, F - 1, F - 1, st.floor); c.cyl(x, z, 2, F - 1, F - 1, "sea_lantern", 1)
    ph = ctx.rng.f()
    helix(c, x, z, 4, r, F, G, 12, st.wall, st.slab, "round", ph, 5, 2, st.fence)
    for y in range(F + 10, G - 3, 9):         # lamps in the shaft wall
        a = ctx.rng.f(0, 6.28)
        c.set(x + round(math.cos(a) * (r + 1)), y, z + round(math.sin(a) * (r + 1)), "shroomlight" if ctx.rng.ch(.6) else st.trim)
    c.cyl(x, z, 14, G - 1, G - 1, st.floor, r)
    landing(c, x, z, 4, r + 1, F, G, 12, ph, st.floor)
    for k in range(10):
        a = k * math.pi / 5 + .3
        px, pz = x + round(math.cos(a) * 11.5), z + round(math.sin(a) * 11.5)
        h = 13 if ctx.rng.ch(.6) else ctx.rng.i(3, 9)
        column(c, px, pz, G, G + h - 1, st.pillar, st.trim, 1)
        if h == 13:
            a2 = (k + 1) * math.pi / 5 + .3
            q = (x + round(math.cos(a2) * 11.5), G + 13, z + round(math.sin(a2) * 11.5))
            c.line((px, G + 13, pz), q, st.wall, 1)
    ctx.lectern(c, x + 12, G, z, "west")
    ctx.chest(c, x - 12, G, z, "east", "common", .8)


def footprint():
    return 150, 250
