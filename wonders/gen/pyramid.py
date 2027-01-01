"""Jungle pyramids, and the traps their priests left running.

The mechanisms are plain redstone that the game runs itself. A pressure plate powers the block it stands on, dust under
the floor carries that to a wall, and a ladder of torches climbs inside the wall. The last torch either fires dispensers
or, by changing state beside loose gravel, makes that gravel notice that nothing is holding it up.
"""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..styles import STONE, TUFF
from ..voxel import Mix, Vox, helix, overgrow, rubble, ruin
from ..world import Canvas
from .city import level_ground, regrow
from .parts import candles, column, full, gallery, sarcophagus, skull, stairwell, tree

PLATE = "stone_pressure_plate"
SPIKE = "pointed_dripstone[thickness=tip,vertical_direction=up]"


def wire(v, st, x0, x1, y, z, plates):
    """Dust along x under a floor whose walking level is *y*, with plates above it."""
    x0, x1 = sorted((x0, x1))
    v.box(x0, y - 3, z, x1, y - 3, z, st.trim)
    v.box(x0, y - 2, z, x1, y - 2, z, "redstone_wire[east=side,west=side]")
    v.box(x0, y - 1, z, x1, y - 1, z, st.trim)
    for x in plates: v.set(x, y, z, PLATE)


def tower(v, st, x, z, y, top):
    """Torch ladder buried in a wall, from the dust level up to a torch at *top* that stays dark until a plate is pressed."""
    v.set(x, y - 2, z, st.trim)
    for k, h in enumerate(range(y - 1, top + 1, 2)):
        v.set(x, h, z, f"redstone_torch[lit={'false' if k % 2 else 'true'}]")
        v.set(x, h + 1, z, st.trim)


def arrows(v, ctx, st, z, y, plates=(-1, 0, 1)):
    """Poisoned arrows from both walls of a three-wide corridor along z: at the chest going in, at the shins going out."""
    wire(v, st, -2, 2, y, z, plates)
    for s in (-1, 1):
        f = "west" if s > 0 else "east"
        v.box(s * 2, y, z, s * 4, y + 3, z, st.wall)
        tower(v, st, s * 3, z, y, y + 1)
        for h in (0, 1): ctx.darts(v, s * 2, y + h, z, f)


def roof(v, st, x0, z0, x1, z1, y, z, plates):
    """A ceiling of loose gravel two thick, four above the floor, that comes down all at once."""
    v.box(x0, y + 4, z0, x1, y + 5, z1, "gravel"); v.box(x0 - 1, y + 6, z0 - 1, x1 + 1, y + 6, z1 + 1, st.wall)
    wire(v, st, x0 - 1, x1 + 1, y, z, plates)
    for x, s, f in ((x0 - 1, -1, "east"), (x1 + 1, 1, "west")):
        v.box(x, y, z, x + s * 2, y + 6, z, st.wall)
        tower(v, st, x + s, z, y, y + 3)                                  # ends lit, feeding the block above it
        v.set(x, y + 4, z, f"redstone_wall_torch[facing={f},lit=false]")      # beside the gravel, out of sight


def slab_door(v, st, x, z, y):
    """A sealed doorway in a thick wall across x: loose blocks over a hidden slot. Triggered, they drop and leave it open for good."""
    v.box(x - 1, y - 4, z - 3, x + 1, y + 4, z + 3, st.wall)
    v.box(x - 1, y, z - 1, x + 1, y + 2, z + 1, AIR); v.box(x - 1, y - 1, z - 1, x + 1, y - 1, z + 1, st.floor)
    # The slab starts one below the floor, beside the torch: only its bottom row can start the fall.
    v.box(x, y - 1, z - 1, x, y + 2, z + 1, "gray_concrete_powder"); v.box(x, y - 4, z - 1, x, y - 2, z + 1, AIR)
    v.box(x - 1, y - 5, z - 2, x + 1, y - 5, z + 2, st.wall)
    tower(v, st, x, z + 2, y, y - 1)


def make(ctx, st):
    r = ctx.rng
    v = Vox(r, -34, -20, -34, 34, 46, 34)
    tiers = [28, 24, 20, 16, 12, 8]
    v.box(-28, -8, -28, 28, -1, 28, st.wall)
    for k, e in enumerate(tiers):
        v.box(-e, 4 * k, -e, e, 4 * k + 3, e, st.wall)
        v.shell(-e, 4 * k + 3, -e, e, 4 * k + 3, e, st.trim)
        v.shell(-e, 4 * k + 1, -e, e, 4 * k + 1, e, full(st.stair))
    # The temple on top, crowned with a comb.
    T = 24
    v.box(-6, T, -6, 6, T + 6, 6, st.wall); v.box(-7, T + 7, -7, 7, T + 7, 7, st.trim); v.box(-5, T + 8, -5, 5, T + 9, 5, st.wall)
    v.box(-5, T + 10, -1, 5, T + 15, 0, st.wall)
    for x in range(-4, 5, 2): v.box(x, T + 11, -1, x, T + 13, 0, AIR)
    ruin(v, r.f(.18, .4), 0, 7, 8)
    v.box(-5, T, -5, 5, T + 5, 5, AIR); v.box(-7, T - 1, -7, 7, T - 1, 7, st.floor)
    for dx, dz in ((1, 0), (-1, 0), (0, -1), (0, 1)): v.box(dx * 6 - abs(dz) * 1, T, dz * 6 - abs(dx) * 1, dx * 6 + abs(dz) * 1, T + 3, dz * 6 + abs(dx) * 1, AIR)
    # Stairs up three faces; the fourth holds the mouth.
    for dx, dz, f in ((1, 0, "west"), (-1, 0, "east"), (0, -1, "south")):
        for j in range(T):
            q = 8 + T - j
            for w in range(-3, 4):
                x, z = dx * q + dz * w, dz * q + dx * w
                v.box(x, -6, z, x, j - 1, z, st.wall)
                if abs(w) == 3: v.box(x, j, z, x, j + 1, z, st.trim if j % 4 == 0 else st.wall)
                else:
                    v.set(x, j, z, f"{st.stair}_stairs[facing={f}]" if r.ch(.93) else st.rubble); v.box(x, j + 1, z, x, j + 4, z, AIR)
    overgrow(v, r, .1, .22)
    # The mouth: a carved face whose jaws are the door.
    v.box(-7, 0, 26, 7, 11, 30, st.wall); v.box(-8, 0, 27, 8, 1, 31, st.trim)
    v.box(-3, 0, 27, 3, 5, 31, AIR); v.box(-3, -1, 25, 3, -1, 33, st.floor)
    for x in (-3, -1, 1, 3): v.set(x, 5, 30, "pointed_dripstone[thickness=tip,vertical_direction=down]"); v.set(x, 6, 30, "dripstone_block")
    for s in (-1, 1):
        v.box(s * 4, 7, 31, s * 6, 9, 31, st.trim); v.set(s * 5, 8, 31, "shroomlight"); v.box(s * 6, 2, 31, s * 7, 6, 31, "moss_block")
    v.box(-1, 7, 31, 1, 8, 31, st.pillar); v.box(-6, 12, 27, 6, 12, 30, st.trim)
    inside(v, ctx, st)
    # The summit shrine is the honest reward for a climb.
    v.box(-2, T, -2, 2, T, 0, st.trim)
    ctx.chest(v, 0, T + 1, -1, "south", "jungle", 1); candles(v, -2, T + 1, -1); candles(v, 2, T + 1, -1)
    ctx.lectern(v, 3, T, 3, "west")
    return v


def inside(v, ctx, st):
    r = ctx.rng
    lining = st.wall
    # 1. Entrance passage: arrows.
    v.box(-4, -3, 16, 4, 5, 27, lining); v.box(-1, 0, 16, 1, 3, 27, AIR); v.box(-1, -1, 16, 1, -1, 27, st.floor)
    arrows(v, ctx, st, 21, 0, (-1, 0, 1) if r.ch(.5) else (0, r.pick([-1, 1])))
    for s in (-1, 1): skull(v, s, 0, r.i(18, 19))
    # 2. The low hall: its roof is waiting.
    v.box(-9, -4, 3, 9, 8, 16, lining); v.box(-6, 0, 4, 6, 3, 14, AIR); v.box(-6, -1, 4, 6, -1, 14, st.floor); v.box(-1, 0, 14, 1, 2, 16, AIR)
    roof(v, st, -6, 4, 6, 14, 0, 9, r.shuffled(range(-3, 4))[:3] + [0])
    for x in (-4, 4):
        for z in (6, 12): v.box(x, 0, z, x, 5, z, st.pillar); v.set(x, 1, z, st.trim)
    for s in (-1, 1): ctx.chest(v, s * 6, 0, 13, "north", "jungle", .6); ctx.pot(v, s * 6, 0, 5)
    # 3. The hall of masks: two walls that are not walls.
    v.box(-16, -5, -11, 16, 6, 2, lining); v.box(-5, 0, -10, 5, 4, 1, AIR); v.box(-5, -1, -10, 5, -1, 1, st.floor); v.box(-1, 0, 1, 1, 2, 4, AIR)
    v.box(-1, -1, 1, 1, -1, 4, st.floor)
    for s in (-1, 1):
        lo, hi = sorted((s * 9, s * 14))
        v.box(lo, 0, -9, hi, 3, -1, AIR); v.box(lo, -1, -9, hi, -1, -1, st.floor)
        slab_door(v, st, s * 7, -6, 0)
        for z in (-8, -5, -2): ctx.spawner(v, s * 12, 0, z, "jungle", 1)
        for z in (-9, -1): ctx.chest(v, s * 14, 0, z, "west" if s > 0 else "east", "rich" if z == -9 else "jungle", 1)
        for _ in range(5): v.set(s * r.i(10, 13), r.i(1, 3), r.pick([-7, -6, -4, -3, -1]), "cobweb")
        for z in (-10, 0): v.box(s * 5, 0, z, s * 5, 4, z, st.pillar)
    wire(v, st, -6, 6, 0, -4, [0] + r.shuffled([-2, -1, 1, 2])[:2])
    v.set(0, 4, -5, "lantern[hanging=true]") if r.ch(.6) else None
    # 4. The passage whose floor is only gravel.
    v.box(-4, -9, -17, 4, 5, -11, lining); v.box(-1, 0, -17, 1, 3, -10, AIR); v.box(-1, -1, -17, 1, -1, -11, st.floor)
    v.box(-1, -7, -16, 1, -1, -13, AIR); v.box(-1, -1, -16, 1, -1, -13, "gravel")
    v.box(-1, -8, -16, 1, -8, -13, "dripstone_block")
    for x in (-1, 0, 1):
        for z in (-15, -14, -13):
            if r.ch(.4): v.set(x, -7, z, SPIKE)
            elif r.ch(.2): v.set(x, -7, z, "cobweb")
    for y in range(-7, 0): v.set(0, y, -16, "ladder[facing=south]"); v.set(0, y, -17, st.wall)
    v.set(r.pick([-1, 0, 1]), 0, -14, PLATE); v.set(r.pick([-1, 1]), 0, -15, PLATE)
    # 5. The priests' stair.
    v.box(-7, -2, -27, 7, 4, -17, lining); v.box(-5, 0, -26, 5, 2, -18, AIR); v.box(-5, -1, -26, 5, -1, -18, st.floor); v.box(-1, 0, -18, 1, 2, -16, AIR)
    Y = -16
    # 6. Below: one more volley, then the tomb.
    v.box(-13, Y - 4, -8, 13, -6, 20, lining); v.box(-4, Y - 3, -20, 4, Y + 5, -8, lining)
    v.box(-1, Y, -19, 1, Y + 2, -7, AIR); v.box(-1, Y - 1, -19, 1, Y - 1, -7, st.floor)
    arrows(v, ctx, st, -11, Y)
    v.box(-10, Y, -6, 10, Y + 7, 17, AIR); v.box(-10, Y - 1, -6, 10, Y - 1, 17, st.floor)
    v.box(-1, Y, -8, 1, Y + 2, -6, AIR)
    for x in (-6, 6):
        for z in (-3, 3, 9, 15): column(v, x, z, Y, Y + 7, st.pillar, st.trim, 1, "verdant_froglight[axis=y]" if r.ch(.6) else None)
    # The decoy: a fine chest sitting on powder.
    v.box(-1, Y, -1, 1, Y, 1, st.trim); v.set(0, Y, 0, "tnt"); v.set(0, Y - 1, 0, "tnt"); v.set(1, Y - 1, 0, "tnt")
    if not ctx.chest(v, 0, Y + 1, 0, "north", "common", 1, "trapped_chest"): v.set(0, Y + 1, 0, "trapped_chest[facing=north]")
    # The true one lies behind the sarcophagus.
    for k in range(3): v.box(-4 + k, Y + k, 10 + k, 4 - k, Y + k, 17, full(st.stair) if k % 2 else st.trim)
    for k in range(3): v.box(-1, Y + k, 10 + k, 1, Y + k, 10 + k, f"{st.stair}_stairs[facing=south]")
    sarcophagus(v, ctx, 0, Y + 3, 14, "x", st.pillar, st.slab + "_slab", 0)
    ctx.hoard(v, 0, Y + 3, 16, "north")
    for s in (-1, 1):
        candles(v, s * 2, Y + 3, 16); v.set(s * 2, Y + 3, 13, "gold_block")
        for z, t in ((0, "jungle"), (6, "crypt"), (12, "rich")): ctx.chest(v, s * 10, Y, z, "west" if s > 0 else "east", t, .7)
        ctx.spawner(v, s * 9, Y, 16, "jungle", .7)
        for z in (-5, 3): ctx.pot(v, s * 9, Y, z)
    stairwell(v, 0, -22, Y, 0, 3, st.wall, st.slab, 6)
    gallery(v, 0, -22, Y, 3, st.wall); gallery(v, 0, -22, 0, 3, st.wall)
    v.box(-1, Y, -19, 1, Y + 2, -17, AIR)


def causeway(c, st, x, z, f, G, T):
    """From the foot of the pyramid to firm ground, over whatever dip or gully lies before the gate."""
    at = lambda k, w: (x + f[0] * k + abs(f[1]) * w, z + f[1] * k + abs(f[0]) * w)
    low = lambda k, w: int(T[at(k, w)[0] - c.o[0], at(k, w)[1] - c.o[2]])
    ends = [(k, int(np.median([low(k, w) for w in range(-2, 3)]))) for k in range(40, 49)]
    k1, y1 = min(ends, key=lambda e: abs(e[1] - G + 1) * 2 - e[0])              # the far end: as level with the gate as can be had
    for k in range(34, k1 + 1):
        y = round(G - 1 + (y1 - G + 1) * (k - 33) / (k1 - 33))
        for w in range(-3, 4):
            a, b = at(k, w)
            t = low(k, w)
            if abs(w) == 3:
                if t < y - 1: c.box(a, t - 1, b, a, y + (k % 4 == 0), b, st.wall)
                continue
            if t < y: c.box(a, t - 1, b, a, y - 1, b, st.wall)
            c.set(a, y, b, st.road if t >= y - 1 else st.wall)
            c.box(a, y + 1, b, a, max(y + 3, t + 1), b, AIR)


def build(world, ctx, site):
    r = ctx.rng
    x, z = site.x, site.z
    c = Canvas(world, r, x - 50, z - 50, x + 50, z + 50)
    st = r.pick([STONE, TUFF])()
    st.wall = Mix("mossy_stone_bricks*5 stone_bricks*4 cracked_stone_bricks*3 mossy_cobblestone*2") if r.ch(.6) else Mix("mossy_cobblestone*5 cobblestone*3 mossy_stone_bricks*3 tuff_bricks")
    g, T, top = level_ground(c, x, z, 36, 11, .3)
    G = int(np.median(T[abs(np.arange(T.shape[0]) - (x - c.o[0])) < 30][:, abs(np.arange(T.shape[1]) - (z - c.o[2])) < 30])) + 1
    ctx.secret = "plates"
    p = make(ctx, st)
    c.box(x - 33, G, z - 33, x + 33, G + 6, z + 33, AIR, only=lambda a: ~is_air[a])
    c.stamp(p, x + p.o[0], G, z + p.o[2], site.rot)
    f = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}[site.rot]
    for k in range(34, 46):                             # processional way, flanked by stelae
        px, pz = x + f[0] * k, z + f[1] * k
        for w in range(-2, 3):
            a, b = px + abs(f[1]) * w, pz + abs(f[0]) * w
            y = int(T[a - c.o[0], b - c.o[2]])
            if r.ch(.6): c.set(a, y, b, st.road)
        if k in (37, 43):
            for w in (-4, 4):
                a, b = px + abs(f[1]) * w, pz + abs(f[0]) * w
                y = int(T[a - c.o[0], b - c.o[2]]) + 1
                c.box(a, y - 1, b, a, y + r.i(2, 4), b, st.pillar); c.set(a, y + 1, b, st.trim)
    causeway(c, st, x, z, f, G, T)
    regrow(c, ctx, site, T, top, 36, .006)
    site.entrance = (x + f[0] * 36, G, z + f[1] * 36)
    return c.commit(), dict(traps=["poisoned arrows", "falling roof", "opening walls", "false floor", "false treasure"], height=40)
