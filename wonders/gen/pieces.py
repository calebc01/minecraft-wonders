"""A stock of standalone architecture that any city, roadside or lonely hill can draw from.

Every piece is a function of (ctx, style, W, L): the room there is for it. It returns a Vox centred on (0, 0) with its
front to the south and y = 0 the level one walks in at. CATALOGUE says how much room each needs and which traditions
it belongs to. A city favours one or two traditions, so two cities built from the same stock look like different peoples built them.
"""
import copy
import math
import numpy as np
from .. import lore
from ..blocks import AIR, STATES, is_air, is_fluid
from ..styles import surface_style
from ..voxel import FACE, Vox, arch, overgrow, ruin
from ..world import Canvas
from .decay import weather
from .parts import (building, candles, column, cornice, full, furnish, lantern, roof_gable, roof_spire, sarcophagus, skull, statue, tree)

DOMES = ["oxidized_cut_copper", "weathered_cut_copper", "prismarine_bricks", "dark_prismarine", "cyan_terracotta", "light_blue_terracotta", "smooth_quartz", "white_terracotta", "smooth_sandstone", "warped_planks"]
TILES = ["cyan_terracotta", "light_blue_terracotta", "blue_terracotta", "prismarine_bricks", "dark_prismarine", "green_terracotta", "orange_terracotta"]
CARPETS = ["red_carpet", "cyan_carpet", "green_carpet", "blue_carpet", "brown_carpet", "purple_carpet"]
STAINED = ["red", "blue", "yellow", "purple", "lime", "light_blue", "orange", "magenta"]
FLOWERS = ["poppy", "azure_bluet", "oxeye_daisy", "cornflower", "allium", "dandelion", "red_tulip", "white_tulip", "lily_of_the_valley"]
DRY = ("desert", "badlands", "savanna", "beach")


# -- helpers --------------------------------------------------------------------

def new(ctx, a, b, H, dn=6):
    return Vox(ctx.rng, -a - 2, -dn, -b - 2, a + 2, H, b + 2)


def base(v, st, a, b, floor=None):
    v.box(-a, v.o[1], -b, a, -1, b, st.wall)
    v.box(-a + 1, -1, -b + 1, a - 1, -1, b - 1, floor or st.floor)


def tiers(v, st, a, b, n, wide=2, mat=None):
    """*n* steps up to a platform, with stairs in the middle of the front. Returns the level on top."""
    base(v, st, a, b)
    for k in range(n):
        v.box(-a + k, k, -b + k, a - k, k, b - k, mat or st.wall)
        v.box(-wide, k, b - k, wide, k, b - k, f"{st.stair}_stairs[facing=north]")
    v.box(-a + n, n - 1, -b + n, a - n, n - 1, b - n, st.floor)
    return n


def mend(v, st, amt, vines=1.0):
    """Every piece ends here: whatever time has done to it."""
    ruin(v, amt, 0, v.rng.i(3, 6))
    overgrow(v, v.rng, st.vines * vines, st.moss)
    return v


WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "crimson", "warped")


def sheet(prefix):
    """The full block that goes with a roof's stairs, wooden roofs included."""
    return prefix + "_planks" if prefix in WOODS else full(prefix)


def onion(v, x, y, z, r, mat, fat=1.12):
    """A bulbous dome drawn to a point. Returns the height of its tip."""
    h = max(4, round(r * 1.75))
    R = lambda t: r * (1 + (fat - 1) * math.sin(min(1, t / .5) * math.pi)) if t < .3 else r * fat * max(0, 1 - ((t - .3) / .72) ** 1.7) ** .85
    q = [R((k + .3) / h) for k in range(h + 1)]
    for k in range(h):
        v.cyl(x, z, q[k], y + k, y + k, mat, min(q[k], q[k + 1]) - 1.3 if q[k + 1] > 1.4 else -1)
        if q[k] > 2.2: v.cyl(x, z, min(q[k], q[k + 1]) - 1.35, y + k, y + k, AIR)
    return y + h - 1


def finial(v, st, x, y, z, bright=False):
    v.box(x, y, z, x, y + 1, z, st.fence)
    v.set(x, y + 2, z, "end_rod" if bright else "lightning_rod")


def portal(v, st, z, half, spring, depth=1, pointed=False, trim=None):
    """An arched doorway through the south wall at *z*."""
    for a in range(-half - 1, half + 2):
        top = spring + (max(0, half + 1 - abs(a)) if pointed else int(round(math.sqrt(max(0, (half + .5) ** 2 - a * a)))))
        for d in range(depth):
            if abs(a) <= half: v.box(a, 0, z - d, a, top - 1, z - d, AIR)
        v.set(a, top if abs(a) <= half else spring - 1, z, trim or st.trim)
        if abs(a) == half + 1: v.box(a, 0, z, a, spring, z, trim or st.trim)


def window(v, x, y0, y1, z, glass):
    """A tall window, glazed unless it has been broken since."""
    gone = v.rng.ch(.55 * min(1, v.rng.wear))
    for y in range(y0, y1 + 1): v.set(x, y, z, AIR if gone and v.rng.ch(.8) else glass)


def stained(r, st): return st.glass if r.ch(.4) else r.pick(STAINED) + "_stained_glass_pane"


def climb(v, x, z, y0, y1):
    """A ladder on the wall just north of (x, z)."""
    for y in range(y0, y1 + 1): v.set(x, y, z, "ladder[facing=south]")


def skirt(v, st, a, b, y, n, fill=True):
    """A lean-to roof all round a rectangle, starting one block outside it and rising inwards *n* courses."""
    for k in range(n):
        p, q = a + 1 - k, b + 1 - k
        v.box(-p, y + k, q, p, y + k, q, f"{st.roof}_stairs[facing=north]"); v.box(-p, y + k, -q, p, y + k, -q, f"{st.roof}_stairs[facing=south]")
        v.box(-p, y + k, -q + 1, -p, y + k, q - 1, f"{st.roof}_stairs[facing=east]"); v.box(p, y + k, -q + 1, p, y + k, q - 1, f"{st.roof}_stairs[facing=west]")
        for sx in (-1, 1):
            for sz in (-1, 1): v.set(sx * p, y + k, sz * q, sheet(st.roof))
        if fill and k: v.shell(-p + 1, y + k - 1, -q + 1, p - 1, y + k - 1, q - 1, st.wood + "_planks")


def green(v, x, z, dry=False, y=0):
    """Something growing, on ground that will bear it."""
    r = v.rng
    if dry: v.set(x, y - 1, z, "coarse_dirt"); v.set(x, y, z, "dead_bush"); return
    v.set(x, y - 1, z, "grass_block"); v.set(x, y, z, r.pick(FLOWERS) if r.ch(.5) else r.pick(["short_grass", "fern"]))


def arid(ctx): return any(k in ctx.site.biome for k in DRY)


def figure(v, x, y, z, body, pale, trim, pose=0):
    """A stone person seven blocks tall, facing south."""
    v.box(x - 1, y, z, x + 1, y + 1, z, body); v.box(x - 1, y + 2, z, x + 1, y + 4, z, body)
    v.set(x, y + 5, z, pale); v.set(x, y + 6, z, trim)
    if pose == 0: v.box(x, y + 1, z + 1, x, y + 3, z + 1, trim)                        # a sword held point down
    elif pose == 1: v.set(x + 1, y + 5, z, body); v.set(x + 1, y + 6, z, "lantern")    # a lamp held high
    elif pose == 2: v.box(x - 1, y + 3, z + 1, x + 1, y + 3, z + 1, pale)              # an open book
    else: v.box(x + 1, y, z + 1, x + 1, y + 6, z + 1, trim)                            # a staff


def minaret(v, st, x, z, h, dome, tile):
    """A slender tower, climbed by a ladder inside, with a gallery near the top."""
    v.cyl(x, z, 2, v.o[1], -1, st.wall); v.cyl(x, z, 2, 0, h, st.wall); v.box(x - 1, 0, z - 1, x + 1, h, z + 1, AIR)
    for y in range(6, h - 3, 6): v.cyl(x, z, 2, y, y, tile, 1.3)
    g = h - 5
    v.cyl(x, z, 3, g, g, st.wall, 1.5); v.cyl(x, z, 3, g + 1, g + 1, st.fence, 2.2)
    for dx, dz in FACE.values(): v.box(x + dx * 2, g + 1, z + dz * 2, x + dx * 2, g + 2, z + dz * 2, AIR)
    v.box(x - 1, g, z - 1, x + 1, g, z + 1, st.floor)
    v.box(x - 1, h + 1, z - 1, x + 1, h + 1, z + 1, st.trim)
    v.cyl(x, z, 2, h + 1, h + 1, tile, 1.3)
    climb(v, x, z - 1, 0, g)
    t = onion(v, x, h + 2, z, 2, dome)
    finial(v, st, x, t + 1, z, True)
    if v.rng.ch(.6): v.set(x + 1, h, z + 1, "lantern[hanging=true]")


# -- churches ---------------------------------------------------------------------

def chapel(ctx, st, W, L):
    """A small church: one gabled nave, sometimes with a bell tower over the door."""
    r = ctx.rng
    a, b = r.i(4, min(W, 13) // 2), r.i(min(7, L // 2), L // 2)
    tower = b >= 6 and r.ch(.7)
    zf, H = (b - 4 if tower else b), r.i(5, 7)
    Ht = H + a + r.i(5, 9)
    v = new(ctx, a, b, Ht + 16)
    v.box(-a, -6, -b, a, -1, zf, st.wall); v.box(-a + 1, -1, -b + 1, a - 1, -1, zf - 1, st.floor)
    v.shell(-a, 0, -b, a, H, zf, st.wall); v.box(-a + 1, 0, -b + 1, a - 1, H + a, zf - 1, AIR)
    g = stained(r, st)
    for z in range(-b + 2, zf - 1, 3):
        for x in (-a, a): window(v, x, 2, H - 2, z, g)
        for x in (-a - 1, a + 1): v.box(x, -1, z + 1, x, H - 2, z + 1, st.pillar); v.set(x, H - 1, z + 1, st.slab + "_slab")
    roof_gable(v, -a, -b, a, zf, H, st, "z")
    for x, y in ((0, 3), (0, 4), (0, 5), (-1, 4), (1, 4)): window(v, x, y, y, -b, g)
    if tower:
        v.box(-2, -6, zf, 2, -1, b, st.wall); v.shell(-2, 0, zf, 2, Ht, b, st.wall); v.box(-1, 0, zf + 1, 1, Ht, b - 1, AIR); v.box(-1, -1, zf, 1, -1, b - 1, st.floor)
        v.box(0, 0, zf, 0, 2, zf, AIR); v.set(0, 3, zf, st.trim)
        f = Ht - 5
        v.box(-1, f, zf + 1, 1, f, b - 1, st.wood + "_planks"); climb(v, -1, zf + 1, 0, f)
        for x, z in ((0, zf), (0, b), (-2, zf + 2), (2, zf + 2)): v.box(x, f + 1, z, x, f + 3, z, AIR)
        v.box(-1, Ht, zf + 1, 1, Ht, b - 1, st.wood + "_planks"); v.set(0, Ht - 1, zf + 2, "bell[attachment=ceiling]")
        for y in (H, f): cornice(v, -2, zf, 2, b, y, st.stair)
        roof_spire(v, -2, zf, 2, b, Ht, st, r.i(1, 3))
        portal(v, st, b, 1, 2)
    else:
        portal(v, st, b, 1, 3)
        v.box(0, H + a - 1, b, 0, H + a + 1, b, st.wall)
        y = H + a + 2                                                                    # a little bell-cote on the gable
        v.box(-1, y, b, 1, y, b, st.wall); v.set(-1, y + 1, b, st.wall); v.set(1, y + 1, b, st.wall); v.box(-1, y + 2, b, 1, y + 2, b, full(st.stair)); v.set(0, y + 1, b, "bell[attachment=ceiling]")
    v.box(-2, 0, -b + 1, 2, 0, -b + 2, full(st.slab)); v.box(-1, 1, -b + 1, 1, 1, -b + 1, st.trim); candles(v, -2, 1, -b + 1); candles(v, 2, 1, -b + 1)
    for z in range(-b + 5, zf - 1, 2):
        for s in (-1, 1):
            if r.ch(.75): v.box(s, 0, z, s * (a - 2), 0, z, f"{st.wood}_stairs[facing=south]")
    v.box(0, 0, -b + 3, 0, 0, zf - 1, r.pick(CARPETS))
    ctx.chest(v, a - 1, 0, -b + 1, "south", "common", .4)
    return mend(v, st, r.f(.1, .45))


def round_church(ctx, st, W, L):
    """A round church: an arcade carrying a drum, with an aisle right around it."""
    r = ctx.rng
    R = min(W, L, 17) // 2
    ri, H = R - 3, r.i(4, 6)
    v = new(ctx, R, R, H + 34)
    v.cyl(0, 0, R, -6, -1, st.wall); v.cyl(0, 0, R - 1, -1, -1, st.floor)
    v.cyl(0, 0, R, 0, H, st.wall, R - 1); v.cyl(0, 0, R - 1, 0, H + 12, AIR)
    for k in range(4): v.cyl(0, 0, R + 1 - k, H + 1 + k, H + 1 + k, full(st.roof), R - 1.2 - k)
    top = H + r.i(7, 10)
    v.cyl(0, 0, ri, H, top, st.wall, ri - 1)
    n = 8 if R > 6 else 6
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n
        x, z = round(math.cos(t) * (ri - .3)), round(math.sin(t) * (ri - .3))
        v.box(x, 0, z, x, H - 1, z, st.pillar); v.set(x, 0, z, st.trim); v.set(x, H - 1, z, st.trim)
    g = stained(r, st)
    for dx, dz in FACE.values():
        for y in range(H + 5, top): v.set(dx * ri, y, dz * ri, g)
        if dz != 1:
            for y in range(1, H - 1): v.set(dx * R, y, dz * R, g)
    if r.ch(.6): v.cone(0, 0, ri + 1.5, top + 1, int(ri * r.f(1.6, 2.4)) + 2, full(st.roof)); y = top + int(ri * 1.6) + 2
    else: v.dome(0, top + 1, 0, ri + .5, ri + 1, r.pick(DOMES), 1.4, AIR); y = top + ri + 2
    y = max(k for k in range(top, v.hi[1]) if not v.air(0, k, 0) or k == top) + 1
    finial(v, st, 0, y, 0)
    portal(v, st, R, 1, 2, 2)
    v.cyl(0, 0, 1, 0, 0, full(st.slab)); v.set(0, 1, 0, st.trim); candles(v, 1, 1, 0); candles(v, -1, 1, 0)
    ctx.chest(v, 0, 0, -R + 2, "south", "common", .4)
    return mend(v, st, r.f(.1, .45))


def stave(ctx, st, W, L):
    """A timber church of stacked roofs, dark as a ship turned upside down."""
    r = ctx.rng
    s = copy.copy(st); s.wood = r.pick(["spruce", "dark_oak", st.wood]); s.roof = r.pick([s.wood, "deepslate_tile"])
    a, b = min(W, 13) // 2, min(L, 17) // 2
    v = new(ctx, a, b, 40)
    pl, lg = s.wood + "_planks", s.wood + "_log"
    base(v, st, a, b, pl)
    roofed = sheet(s.roof)
    def cover(p, q, y, n):
        skirt(v, s, p, q, y, n, False)
        for sx in (-1, 1):
            for sz in (-1, 1):
                for k in range(n): v.set(sx * (p + 1 - k), y + k, sz * (q + 1 - k), roofed)
    v.shell(-a + 1, 0, -b + 1, a - 1, 3, b - 1, pl); v.box(-a + 2, 0, -b + 2, a - 2, 14, b - 2, AIR)
    for x in (-a + 1, a - 1):
        for z in range(-b + 1, b, 3): v.box(x, 0, z, x, 3, z, lg)
    cover(a - 1, b - 1, 4, 3)
    p, q = a - 3, b - 3
    v.shell(-p, 5, -q, p, 10, q, pl)
    for x in (-p, p):
        for z in (-q, q): v.box(x, 0, z, x, 10, z, lg)
        for z in range(-q + 2, q, 2): v.set(x, 8, z, s.glass)
    y = 11
    for k in range(p + 2):                                      # steep gable
        for x in (-p - 1 + k, p + 1 - k):
            v.box(x, y + k, -q - 1, x, y + k, q + 1, f"{s.roof}_stairs[facing={'east' if x < 0 else 'west'}]" if x else roofed)
        if k and p + 1 - k > 0:
            for z in (-q, q): v.box(-p + k - 0, y + k - 1, z, p - k, y + k - 1, z, pl)
    v.box(-p, 10 + 0, -q, p, 10, -q, pl); v.box(-p, 10, q, p, 10, q, pl)
    t = y + p + 2
    v.box(-1, y, -1, 1, t + 3, 1, lg); v.box(0, y, 0, 0, t + 2, 0, AIR)
    for dx, dz in FACE.values(): v.box(dx, t + 1, dz, dx, t + 2, dz, AIR)
    for k, e in enumerate((2, 1, 1, 0, 0)): v.box(-e, t + 4 + k, -e, e, t + 4 + k, e, roofed)
    finial(v, st, 0, t + 9, 0)
    v.box(0, 0, b - 1, 0, 2, b - 1, AIR); v.set(0, 3, b - 1, lg)
    for sx in (-1, 1): v.box(sx, 0, b, sx, 2, b, lg)
    v.box(-1, 3, b, 1, 3, b, s.wood + "_slab")
    v.box(-1, 0, -b + 2, 1, 0, -b + 2, full(st.slab)); candles(v, 0, 1, -b + 2)
    ctx.chest(v, a - 2, 0, -b + 2, "south", "common", .4)
    return mend(v, s, r.f(.1, .4))


def cloister(ctx, st, W, L):
    """A covered walk around a garden, for thinking in."""
    r = ctx.rng
    a, b = W // 2, L // 2
    v = new(ctx, a, b, 14)
    base(v, st, a, b)
    v.shell(-a, 0, -b, a, 4, b, st.wall)
    p, q, dry = a - 3, b - 3, arid(ctx)
    v.box(-a + 1, 0, -b + 1, a - 1, 12, b - 1, AIR)
    v.box(-p + 1, -1, -q + 1, p - 1, -1, q - 1, "grass_block" if not dry else "packed_mud")
    for x in range(-p, p + 1):
        for z in range(-q, q + 1):
            if abs(x) != p and abs(z) != q: continue
            post = (x + p) % 3 == 0 if abs(z) == q else (z + q) % 3 == 0
            corner = abs(x) == p and abs(z) == q
            if post or corner: v.box(x, 0, z, x, 2, z, st.pillar if corner else st.fence); v.set(x, 0, z, st.trim)
            elif r.ch(.5) and x and z: v.set(x, 0, z, st.slab + "_slab")
            v.set(x, 3, z, full(st.stair)); v.set(x, 4, z, st.trim)
    for k in range(4):                                         # the roof falls towards the garden
        v.shell(-a + k, 5 - k // 2, -b + k, a - k, 5 - k // 2, b - k, full(st.roof) if k % 2 == 0 else st.roof + "_slab[type=top]")
    v.box(0, 0, -q, 0, 2, -q, AIR); v.box(0, 0, q, 0, 2, q, AIR); v.box(-p, 0, 0, -p, 2, 0, AIR); v.box(p, 0, 0, p, 2, 0, AIR)
    v.box(0, -1, -q, 0, -1, q, st.road); v.box(-p, -1, 0, p, -1, 0, st.road)
    for _ in range(p * q): 
        x, z = r.i(1, max(1, p - 1)) * r.pick([-1, 1]), r.i(1, max(1, q - 1)) * r.pick([-1, 1])
        if v.air(x, 0, z): green(v, x, z, dry)
    if r.ch(.5) and not dry and min(p, q) > 3: tree(v, p // 2, 0, q // 2, r.pick(["oak", "birch", "cherry"]), r.i(5, 7))
    v.box(-1, 0, -1, 1, 0, 1, full(st.slab)); v.set(0, 0, 0, "water"); v.box(0, -2, 0, 0, -2, 0, st.wall)
    portal(v, st, b, 1, 2)
    for x in (-a + 1, a - 1):
        for z in range(-b + 2, b - 1, 5): v.set(x, 0, z, f"{st.stair}_stairs[facing={'west' if x < 0 else 'east'}]")
    ctx.chest(v, a - 1, 0, -b + 1, "west", "common", .4)
    if r.ch(.5): ctx.lectern(v, -a + 1, 0, -b + 1, "south")
    return mend(v, st, r.f(.1, .5))


def campanile(ctx, st, W, L, clock=False):
    """A bell tower standing alone; with *clock*, four faces near the top."""
    r = ctx.rng
    a = 3 if min(W, L) < 11 or r.ch(.4) else 4
    H = r.i(14, 23) if r.ch(.85) else r.i(24, 32)
    v = new(ctx, a + 1, a + 1, H + 22, 8)
    v.box(-a - 1, -8, -a - 1, a + 1, -1, a + 1, st.wall); v.box(-a + 1, -1, -a + 1, a - 1, -1, a - 1, st.floor)
    v.shell(-a, 0, -a, a, H, a, st.wall); v.box(-a + 1, 0, -a + 1, a - 1, H, a - 1, AIR)
    for x in (-a, a):
        for z in (-a, a): v.box(x, 0, z, x, H, z, st.pillar)
    f = H - 6
    for y in list(range(6, f - 3, 7)) + [f]:
        v.box(-a + 1, y, -a + 1, a - 1, y, a - 1, st.wood + "_planks"); cornice(v, -a, -a, a, a, y, st.stair)
    climb(v, 0, -a + 1, 0, f)
    for y in range(3, f - 5, 7):
        for dx, dz in ((1, 0), (-1, 0), (0, 1)): v.box(dx * a, y, dz * a, dx * a, y + 1, dz * a, st.glass if r.ch(.5) else AIR)
    for dx, dz in FACE.values():                                  # open belfry
        for w in range(-1, 2): v.box(dx * a + dz * w, f + 1, dz * a + dx * w, dx * a + dz * w, f + (4 if w == 0 else 3), dz * a + dx * w, AIR)
        v.box(dx * a - dz, f + 1, dz * a - dx, dx * a + dz, f + 1, dz * a + dx, st.fence)
    v.box(-a + 1, H, -a + 1, a - 1, H, a - 1, st.wood + "_planks"); v.set(0, H - 1, 0, "bell[attachment=ceiling]")
    if clock:
        y, now = f - 4, r.i(0, 7)
        hx, hy = [(0, 2), (1, 1), (2, 0), (1, -1), (0, -2), (-1, -1), (-2, 0), (-1, 1)][now]
        for dx, dz in FACE.values():
            for u in range(-2, 3):
                for w in range(-2, 3):
                    if abs(u) + abs(w) > 3: continue
                    s = u * (dz - dx)
                    m = "black_concrete" if (u, w) in ((0, 0), (hx, hy), (hx // 2 if abs(hx) > 1 else 0, hy // 2 if abs(hy) > 1 else 0), (0, 1)) else "white_concrete"
                    v.set(dx * a + (s if dz else 0), y + w, dz * a + (s if dx else 0), m)
        v.box(-a + 1, y, -a + 2, a - 1, y, -a + 2, "waxed_cut_copper", only=lambda q: is_air[q]); v.box(-1, y, 0, 1, y, 0, "waxed_exposed_cut_copper")
    k = r.wpick({"spire": 3, "dome": 2, "flat": 1})
    cornice(v, -a, -a, a, a, H, st.stair)
    if k == "spire": roof_spire(v, -a, -a, a, a, H, st, r.i(1, 3))
    elif k == "dome":
        v.box(-a, H + 1, -a, a, H + 1, a, full(st.stair)); t = onion(v, 0, H + 2, 0, a - .5, r.pick(DOMES), 1.05); finial(v, st, 0, t + 1, 0)
    else:
        for x in range(-a, a + 1):
            for z in (-a, a):
                if x % 2 == 0: v.box(x, H + 1, z, x, H + 2, z, st.wall); v.box(z, H + 1, x, z, H + 2, x, st.wall)
    portal(v, st, a, 1, 2)
    ctx.chest(v, a - 1, f + 1, a - 1, "west", "common", .35)
    return mend(v, st, r.f(.1, .4))


def clock_tower(ctx, st, W, L): return campanile(ctx, st, max(W, 11), max(L, 11), True)


# -- domes ------------------------------------------------------------------------

def mosque(ctx, st, W, L):
    """A domed prayer hall behind a porch, with one, two or four minarets."""
    r = ctx.rng
    a, b = min(W, 19) // 2, min(L, 21) // 2
    porch = 4 if b >= 7 else 0
    zf = b - porch                                              # front wall of the hall
    H = r.i(6, 8)
    zc, rr = (zf - b) // 2, min(a, (zf + b) // 2) - 1
    v = new(ctx, a, b, H + rr * 2 + 26)
    dome, tile = r.pick(DOMES), r.pick(TILES)
    base(v, st, a, b)
    v.shell(-a, 0, -b, a, H, zf, st.wall); v.box(-a + 1, 0, -b + 1, a - 1, H - 1, zf - 1, AIR)
    v.box(-a, H, -b, a, H, zf, st.wall); v.cyl(0, zc, rr - .5, H, H + 1, AIR)
    v.shell(-a, H - 1, -b, a, H - 1, zf, tile)
    for x in range(-a, a + 1, 2):
        for z in (-b, zf): v.set(x, H + 1, z, st.wall)
    for z in range(-b, zf + 1, 2):
        for x in (-a, a): v.set(x, H + 1, z, st.wall)
    v.cyl(0, zc, rr, H + 1, H + 3, st.wall, rr - 1)               # drum, ringed with windows
    for k in range(16):
        t = 2 * math.pi * (k + .5) / 16
        v.set(round(math.cos(t) * rr), H + 2, zc + round(math.sin(t) * rr), st.glass)
    v.cyl(0, zc, rr, H + 3, H + 3, tile, rr - 1)
    t = onion(v, 0, H + 4, zc, rr, dome, r.pick([1.0, 1.06, 1.14])) if r.ch(.6) else (v.dome(0, H + 4, zc, rr, rr, dome, 1.4, AIR) or H + 4 + rr)
    finial(v, st, 0, t + 1, zc, True)
    for z in range(-b + 3, zf - 1, 3):
        for x in (-a, a): window(v, x, 2, 4, z, st.glass)
    # The niche that shows the way to face, the steps beside it, and rugs in rows.
    v.box(-2, 0, -b, 2, 5, -b, tile); v.box(-1, 0, -b - 1, 1, 4, -b - 1, st.wall); v.box(-1, 0, -b, 1, 2, -b, AIR); v.set(0, 3, -b, AIR); v.set(0, 3, -b - 1, tile)
    if a > 5:
        for k in range(3): v.box(4, 0, -b + 1 + 2 - k, 4, k - 1, -b + 1 + 2 - k, full(st.slab)); v.set(4, k, -b + 3 - k, f"{st.stair}_stairs[facing=north]")
    rug = r.pick(CARPETS)
    for z in range(-b + 3, zf - 1):
        for x in range(-a + 1, a):
            if (z + b) % 2 and v.air(x, 0, z) and r.ch(1 - .5 * min(1, r.wear)): v.set(x, 0, z, rug if x % 3 else "white_carpet")
    for s in (-1, 1):
        y = H - 1
        if a > 4 and not v.air(s * (a - 1), H, zc + rr): lantern(v, s * (a - 1), H, zc + rr, 2, st.light)
    if rr >= 5:                                                  # a lamp hung from the crown of the dome
        top = next((y for y in range(H + 4, t + 2) if not v.air(0, y, zc)), None)
        if top: lantern(v, 0, top, zc, min(top - 6, 9), st.light)
    if porch:
        v.box(-a + 4, 5, zf + 1, a - 4, 5, b, st.wall); v.box(-a + 4, 5, b, a - 4, 5, b, tile)
        for x in range(-a + 4, a - 3, 1):
            if (x - (-a + 4)) % 3 == 0 and abs(x) > 1 or abs(x) == a - 4: v.box(x, 0, b, x, 4, b, st.pillar); v.set(x, 0, b, st.trim)
        for x in ((-3, 3) if a < 9 else (-4, 0, 4)): v.dome(x, 6, zf + 2, 1.6, 2, dome, 1.2)
    portal(v, st, zf, 1, 3, 1, True, tile)
    n = 2 if a >= 6 and porch else 1
    h = H + rr * 2 + r.i(4, 10)
    if porch:
        for s in ((-1, 1) if n == 2 and r.ch(.65) else (r.pick([-1, 1]),)):
            minaret(v, st, s * (a - 1), b - 2, h, dome, tile)
            v.box(s * (a - 3), 0, b - 2, s * (a - 3), 1, b - 2, AIR)
        v.set(0, 0, b, AIR)
    ctx.chest(v, -a + 1, 0, zf - 1, "north", "common", .35)
    if r.ch(.4): ctx.lectern(v, -3 if a > 4 else -2, 0, -b + 1, "south")
    return mend(v, st, r.f(.1, .4))


def lone_minaret(ctx, st, W, L):
    v = new(ctx, 3, 3, 60)
    v.box(-3, -6, -3, 3, -1, 3, st.wall); v.box(-3, 0, -3, 3, 2, 3, st.wall)
    minaret(v, st, 0, 0, ctx.rng.i(14, 22), ctx.rng.pick(DOMES), ctx.rng.pick(TILES))
    v.box(0, 0, 1, 0, 2, 3, AIR); v.box(-1, 0, -1, 1, 2, 1, AIR); climb(v, 0, -1, 0, 2)
    return mend(v, st, ctx.rng.f(.1, .4))


def bathhouse(ctx, st, W, L):
    """Steam, once. A warm pool under a dome pierced with stars."""
    r = ctx.rng
    a = min(W, L, 19) // 2
    rr = a - 3
    v = new(ctx, a, a, 26, 7)
    dome, tile = r.pick(DOMES), r.pick(TILES)
    base(v, st, a, a)
    v.box(-a, 0, -a, a, 5, a, st.wall); v.box(-a + 1, 0, -a + 1, a - 1, 4, a - 1, AIR); v.shell(-a, 4, -a, a, 4, a, tile)
    v.cyl(0, 0, rr - .5, 5, 6, AIR); v.cyl(0, 0, rr, 5, 6, st.wall, rr - 1); v.dome(0, 7, 0, rr, rr * .9, dome, 1.4, AIR)
    for x in (-a + 2, a - 2):
        for z in (-a + 2, a - 2): v.dome(x, 6, z, 1.6, 2, dome, 1.2)
    for _ in range(rr * 4):                                      # little round lights in the shell of the dome
        t, u = r.f(0, 6.283), r.f(.2, 1.2)
        x, y, z = round(math.cos(t) * math.cos(u) * rr), 7 + round(math.sin(u) * rr * .9), round(math.sin(t) * math.cos(u) * rr)
        if not v.air(x, y, z) and abs(x) + abs(z) > 1: v.set(x, y, z, "white_stained_glass")
    for x in (-rr + 1, rr - 1):
        for z in (-rr + 1, rr - 1): v.box(x, 0, z, x, 4, z, st.pillar); v.set(x, 0, z, st.trim)
    p = max(1, rr - 3)
    v.box(-p - 1, -3, -p - 1, p + 1, -2, p + 1, st.wall); v.box(-p, -2, -p, p, -2, p, tile); v.shell(-p - 1, -1, -p - 1, p + 1, -1, p + 1, full(st.slab))
    v.box(-p, -1, -p, p, -1, p, "water" if r.wear < .5 or r.ch(.6) else AIR)
    for z in range(-a + 2, a - 1, 2):
        for x in (-a + 1, a - 1): v.set(x, 0, z, f"{st.stair}_stairs[facing={'west' if x < 0 else 'east'}]")
    portal(v, st, a, 1, 3, 1, True, tile)
    v.set(-a + 1, 0, -a + 1, "water_cauldron[level=3]")
    ctx.chest(v, a - 1, 0, -a + 1, "west", "common", .35)
    return mend(v, st, r.f(.1, .4))


def tetrapylon(ctx, st, W, L):
    """Four arches under one dome, open to every wind: a crossing of two roads."""
    r = ctx.rng
    a = min(W, L, 13) // 2
    H = r.i(8, 11)
    v = new(ctx, a, a, H + a * 2 + 8)
    base(v, st, a, a)
    v.box(-a, 0, -a, a, H, a, st.wall); v.box(-a + 2, 0, -a + 2, a - 2, H - 1, a - 2, AIR)
    h = a - 3
    for ax in "xz":
        for q in ((-a, -a + 1), (a - 1, a)): arch(v, ax, -h, h, *q, 0, H - h - 4, st.wall, H, st.trim)
    v.box(-a + 2, 0, -a + 2, a - 2, H - 2, a - 2, AIR)
    for x in (-a, a):
        for z in (-a, a): v.box(x, 0, z, x, H, z, st.pillar)
    v.cyl(0, 0, a - 2, H, H, AIR); cornice(v, -a, -a, a, a, H, st.stair)
    dome = r.pick(DOMES + [full(st.roof)] * 3)
    v.cyl(0, 0, a - 1, H + 1, H + 1, st.trim, a - 2)
    if r.ch(.5): t = onion(v, 0, H + 2, 0, a - 1, dome)
    else: v.dome(0, H + 2, 0, a - 1, a - 1, dome, 1.3, AIR); t = H + a + 1
    finial(v, st, 0, t + 1, 0)
    return mend(v, st, r.f(.15, .5))


def fountain(ctx, st, W, L):
    """Bowls one above another, running if anyone still sees to the pipes."""
    r = ctx.rng
    R = min(W, L, 13) // 2 - 1
    v = new(ctx, R + 1, R + 1, 14)
    v.box(-R - 1, -6, -R - 1, R + 1, -1, R + 1, st.wall); v.box(-R - 1, -1, -R - 1, R + 1, -1, R + 1, st.road)
    tile = r.pick(TILES)
    v.cyl(0, 0, R, -1, 0, full(st.slab)); v.cyl(0, 0, R - 1, -1, -1, tile); v.cyl(0, 0, R - 1, 0, 0, AIR)
    runs = r.wear < .5 or r.ch(.35)
    if runs: v.cyl(0, 0, R - 1, 0, 0, "water")
    else:
        for _ in range(R * 2): v.set(r.i(-R // 2, R // 2), 0, r.i(-R // 2, R // 2), r.pick(["moss_carpet", st.slab + "_slab"]))
    v.box(0, 0, 0, 0, 3, 0, st.pillar)
    if R > 3: v.cyl(0, 0, 2, 2, 2, full(st.slab)); v.box(0, 3, 0, 0, 5, 0, st.pillar); v.cyl(0, 0, 1, 5, 5, full(st.slab)); y = 6
    else: v.cyl(0, 0, 1, 3, 3, full(st.slab)); y = 4
    if runs: v.set(0, y, 0, "water"); v.tick(0, y, 0, "water")
    else: v.set(0, y, 0, st.trim)
    return mend(v, st, r.f(0, .3), .3)


# -- temples ------------------------------------------------------------------------

def temple(ctx, st, W, L):
    """Columns on every side of a walled chamber, under a low gable."""
    r = ctx.rng
    a, b = min(W, 15) // 2, L // 2
    n = 2
    v = new(ctx, a, b, 24)
    y = tiers(v, st, a, b, n)
    p, q, h = a - n, b - n, r.i(6, 9)
    p -= p % 2
    for x in range(-p, p + 1, 2):
        for z in (-q, q):
            if x or z < 0: v.box(x, y, z, x, y + h - 1, z, st.pillar); v.set(x, y + h - 1, z, st.trim)
    for z in range(-q, q + 1, 2):
        for x in (-p, p): v.box(x, y, z, x, y + h - 1, z, st.pillar); v.set(x, y + h - 1, z, st.trim)
    v.box(-p - 1, y + h, -q - 1, p + 1, y + h, q + 1, full(st.slab)); v.shell(-p - 1, y + h + 1, -q - 1, p + 1, y + h + 1, q + 1, st.trim)
    for k in range(p + 3):                                       # half as steep as an ordinary roof
        e = p + 2 - k
        yy = y + h + 2 + k // 2
        m = full(st.roof) if k % 2 else st.roof + "_slab"
        for x in {-e, e}: v.box(x, yy, -q - 1, x, yy, q + 1, m)
        if e: 
            for z in (-q - 1, q + 1): v.box(-e + 1, yy, z, e - 1, yy, z, st.wall)
    if p >= 4 and q >= 5:
        i, j = p - 2, q - 2
        v.shell(-i, y, -j, i, y + h - 1, j, st.wall); v.box(-1, y, j, 1, y + 3, j, AIR); v.box(0, y + 4, j, 0, y + 4, j, AIR)
        figure(v, 0, y + 1, -j + 2, st.pillar, "polished_andesite", st.trim, r.i(0, 3)); v.box(-1, y, -j + 1, 1, y, -j + 3, st.trim)
        for s in (-1, 1): v.set(s * (i - 1), y, -j + 1, "campfire" if r.wear < .5 else st.trim)
        ctx.chest(v, i - 1, y, j - 1, "north", "common", .45)
        if r.ch(.4): ctx.lectern(v, -i + 1, y, j - 1, "north")
    else: v.box(-1, y, -1, 1, y, 1, st.trim); candles(v, 0, y + 1, 0)
    return mend(v, st, r.f(.15, .6))


def tholos(ctx, st, W, L):
    """A ring of columns and a dome, with nothing inside but a flame or a figure."""
    r = ctx.rng
    R = min(W, L, 15) // 2
    n, h = 2, r.i(5, 8)
    v = new(ctx, R, R, h + R + 14)
    v.cyl(0, 0, R, -6, 0, st.wall); v.cyl(0, 0, R - 1, 1, 1, st.wall); v.cyl(0, 0, R - 2, 1, 1, st.floor)
    v.box(-1, 0, R, 1, 0, R, f"{st.stair}_stairs[facing=north]"); v.box(-1, 1, R - 1, 1, 1, R - 1, f"{st.stair}_stairs[facing=north]"); v.box(-1, 1, R, 1, 1, R, AIR)
    k = max(6, int(2 * math.pi * (R - 2) / 3.2) // 2 * 2)
    for i in range(k):
        t = 2 * math.pi * (i + .5) / k
        x, z = round(math.cos(t) * (R - 1.6)), round(math.sin(t) * (R - 1.6))
        v.box(x, 2, z, x, 1 + h, z, st.pillar); v.set(x, 1 + h, z, st.trim)
    v.cyl(0, 0, R - 1, h + 2, h + 2, full(st.slab), R - 3); v.cyl(0, 0, R - .6, h + 3, h + 3, st.trim, R - 2.4)
    v.dome(0, h + 4, 0, R - 2, (R - 2) * r.f(.7, 1.1), r.pick(DOMES + [full(st.roof)] * 2), 1.3, AIR)
    if r.ch(.5): v.cyl(0, 0, 1, 2, 2, st.trim); v.set(0, 3, 0, f"campfire[lit={'true' if r.wear < .5 else 'false'}]")
    else: v.box(-1, 2, -1, 1, 2, 1, st.trim); figure(v, 0, 3, 0, st.pillar, "polished_andesite", st.trim, r.i(0, 3)) if h > 7 else v.box(0, 3, 0, 0, 5, 0, st.pillar)
    return mend(v, st, r.f(.15, .6))


def stoa(ctx, st, W, L):
    """A long porch with a wall at its back, where people used to argue."""
    r = ctx.rng
    a, b = W // 2, min(L, 9) // 2
    v = new(ctx, a, b, 14)
    base(v, st, a, b)
    v.box(-a, 0, -b, a, 5, -b, st.wall); v.box(-a, 0, -b, -a, 5, 0, st.wall); v.box(a, 0, -b, a, 5, 0, st.wall)
    for x in range(-a, a + 1, 3): v.box(x, 0, b, x, 4, b, st.pillar); v.set(x, 0, b, st.trim); v.set(x, 4, b, st.trim)
    v.box(-a, 5, -b, a, 5, b, full(st.slab)); v.box(-a, 5, b, a, 5, b, st.trim)
    for k in range(b + 2): v.box(-a - 1, 6 + k // 2, b + 1 - k * 1, a + 1, 6 + k // 2, b + 1 - k, st.roof + "_slab" if k % 2 == 0 else full(st.roof))
    for k in range(b + 1): v.box(-a - 1, 6 + k // 2, -b - 1 + k, a + 1, 6 + k // 2, -b - 1 + k, st.roof + "_slab" if k % 2 == 0 else full(st.roof))
    for x in range(-a + 2, a - 1, 4):
        if r.ch(.5): v.box(x, 0, -b + 1, x + 1, 0, -b + 1, f"{st.stair}_stairs[facing=north]")
        elif r.ch(.4): v.box(x, 0, -b + 1, x, 1, -b + 1, st.pillar); v.set(x, 2, -b + 1, st.trim)
        elif r.ch(.4): ctx.pot(v, x, 0, -b + 1)
    ctx.chest(v, a - 1, 0, -b + 1, "south", "common", .35)
    return mend(v, st, r.f(.15, .6))


def amphitheatre(ctx, st, W, L):
    """Half a bowl of seats around a stage."""
    r = ctx.rng
    a = min(W, L, 21) // 2
    v = new(ctx, a, a, 16)
    base(v, st, a, a, st.road)
    zc = a - 4
    q = v.view(-a, 0, -a, a, 9, zc)
    A, X, Y, Z = q
    d = np.hypot(X, Z - zc)
    lim = a + .4
    h = np.clip(np.floor((d - 3) / 1.0), 0, 8)
    m = np.broadcast_to((Y < h) & (d <= 2 * a - 4 if a > 8 else d <= 99), A.shape)
    A[m] = st.wall.sample(r, int(m.sum()))
    top = np.broadcast_to((Y == h - 1) & (h > 0), A.shape)
    A[top] = st.floor.sample(r, int(top.sum()))
    for k in range(9): v.box(-1, k, zc - 3 - k - 1, 1, k + 3, zc - 3 - k - 1, AIR); v.box(-1, k, zc - 4 - k, 1, k, zc - 4 - k, f"{st.stair}_stairs[facing=north]")
    v.box(-a + 2, 0, a - 3, a - 2, 0, a, full(st.slab)); v.box(-1, 0, a - 3, 1, 0, a - 3, f"{st.stair}_stairs[facing=south]")
    for x in range(-a + 2, a - 1, 3): v.box(x, 1, a, x, 6, a, st.pillar)
    v.box(-a + 2, 7, a, a - 2, 7, a, full(st.stair)); v.box(-a + 2, 8, a, a - 2, 8, a, st.trim)
    v.box(-1, 0, a, 1, 0, a, f"{st.stair}_stairs[facing=north]")
    return mend(v, st, r.f(.1, .5))


# -- the east -----------------------------------------------------------------------

def pagoda(ctx, st, W, L):
    """Storey upon storey, each under its own roof, around a single great post."""
    r = ctx.rng
    s = copy.copy(st)
    s.roof = r.pick(["deepslate_tile", "dark_prismarine", "oxidized_cut_copper", "mangrove", "crimson", st.roof])
    wall = r.pick([r.pick(["white_terracotta", "calcite", "smooth_quartz"]), st.wall, "mangrove_planks", "red_terracotta"])
    post = r.pick(["stripped_mangrove_log", "stripped_dark_oak_log", "stripped_crimson_stem", "stripped_spruce_log"])
    a = min(W, L, 17) // 2 - 1
    n = min(a, r.i(3, 7))
    cover = sheet(s.roof)
    v = new(ctx, a + 1, a + 1, n * 5 + 16)
    v.box(-a - 1, -6, -a - 1, a + 1, -1, a + 1, st.wall); v.box(-a, -1, -a, a, -1, a, st.floor)
    drop, e, y = (a - 2) / max(1, n - 1), a, 0
    for k in range(n):
        e = max(2, round(a - 1 - k * drop * .8)) if k else a - 1
        v.shell(-e, y, -e, e, y + 3, e, wall); v.box(-e + 1, y, -e + 1, e - 1, y + 3, e - 1, AIR)
        for x in (-e, e):
            for z in (-e, e): v.box(x, y, z, x, y + 3, z, post)
        for dx, dz in FACE.values():
            for w in range(-e + 2, e - 1, 2): v.box(dx * e + dz * w, y + 1, dz * e + dx * w, dx * e + dz * w, y + 2, dz * e + dx * w, s.wood + "_fence")
        v.box(-e, y + 4, -e, e, y + 4, e, s.wood + "_planks")
        for j in range(2):                                      # eaves, lifted at the corners
            p = e + 2 - j
            for face, (dx, dz) in FACE.items():
                for w in range(-p, p + 1): v.set(dx * p + dz * w, y + 3 + j, dz * p + dx * w, f"{s.roof}_stairs[facing={ {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}[face]}]")
            for sx in (-1, 1):
                for sz in (-1, 1): v.set(sx * p, y + 3 + j, sz * p, cover)
        for sx in (-1, 1):
            for sz in (-1, 1):
                v.set(sx * (e + 2), y + 4, sz * (e + 2), s.roof + "_slab")
                if r.ch(.5): v.set(sx * (e + 2), y + 2, sz * (e + 2), "lantern[hanging=true]")
        y += 5
    for j in range(e + 2):
        p = e + 1 - j
        v.box(-p, y + j - 1 + (j > 0) * 0, -p, p, y + j - 1, p, cover)
    top = y + e
    v.box(0, 0, 0, 0, y - 1, 0, post)
    climb_to = y - 5
    for yy in range(0, climb_to): v.set(0, yy, 1, "ladder[facing=south]")
    for q in range(5): v.box(-(q % 2 == 0 and q < 3), top + 1 + q, 0, int(q % 2 == 0 and q < 3), top + 1 + q, 0, "waxed_cut_copper" if q % 2 == 0 and q < 3 else st.fence)
    v.set(0, top + 6, 0, "lightning_rod")
    v.box(-1, 0, a - 1, 1, 2, a - 1, AIR); v.box(-1, 3, a - 1, 1, 3, a - 1, post)
    ctx.chest(v, 1, climb_to, 1 if e > 1 else 0, "south", "common", .5); candles(v, -a + 2, 0, -a + 2)
    return mend(v, s, r.f(.1, .4))


def shrine(ctx, st, W, L):
    """A gate that leads nowhere in particular, a path, and a small house for something that is not a person."""
    r = ctx.rng
    a, b = min(W, 11) // 2, L // 2
    v = new(ctx, a, b, 14)
    dry = arid(ctx)
    v.box(-a, -6, -b, a, -2, b, st.wall); v.box(-a, -1, -b, a, -1, b, "grass_block" if not dry else "sand"); v.box(-1, -1, -b + 5, 1, -1, b, st.road)
    red = r.pick(["mangrove_planks", "red_terracotta", "crimson_planks", "stripped_mangrove_log", st.pillar])
    for z in ((b - 1,) if L < 14 else (b - 1, b - 5)):
        for s in (-1, 1): v.box(s * 3, 0, z, s * 3, 5, z, red); v.set(s * 3, 0, z, "blackstone")
        v.box(-4, 4, z, 4, 4, z, red); v.box(-4, 6, z, 4, 6, z, red); v.box(0, 5, z, 0, 5, z, red); v.box(-4, 7, z, 4, 7, z, "polished_blackstone_slab")
        for s in (-1, 1): v.set(s * 5, 6, z, "polished_blackstone_slab[type=top]") if a >= 5 else None
    y0 = -b + 1
    v.box(-2, 0, y0, 2, 0, y0 + 4, full(st.slab)); v.box(-1, 0, y0 + 4, 1, 0, y0 + 4, f"{st.stair}_stairs[facing=north]")
    v.shell(-2, 1, y0, 2, 3, y0 + 3, st.wood + "_planks"); v.box(-1, 1, y0 + 1, 1, 3, y0 + 2, AIR); v.box(-1, 1, y0 + 3, 1, 2, y0 + 3, AIR)
    for x in (-2, 2):
        for z in (y0, y0 + 3): v.box(x, 1, z, x, 3, z, f"stripped_{st.wood}_log")
    roof_gable(v, -2, y0, 2, y0 + 3, 4, st, "z")
    if not ctx.chest(v, 0, 1, y0 + 1, "south", "common", .5): candles(v, 0, 1, y0 + 1)
    for z in range(y0 + 6, b - 1, 3):
        for s in (-1, 1): v.set(s * 2, 0, z, st.fence); v.set(s * 2, 1, z, "lantern" if r.ch(.5 if r.wear > .5 else 1) else st.slab + "_slab")
    for _ in range(a * 3):
        x, z = r.i(3, a) * r.pick([-1, 1]), r.i(-b + 1, b - 2)
        if v.air(x, 0, z) and not v.air(x, -1, z): green(v, x, z, dry)
    if not dry and r.ch(.6) and a > 3: tree(v, -a + 1, 0, y0 + 6, "cherry", 5)
    return mend(v, st, r.f(0, .3))


def stupa(ctx, st, W, L):
    """A solid white bell on terraces, with a niche to each quarter."""
    r = ctx.rng
    R = min(W, L, 19) // 2
    pale = r.pick(["white_concrete", "calcite", "smooth_quartz", "smooth_sandstone", st.wall])
    v = new(ctx, R, R, R * 3 + 16)
    base(v, st, R, R)
    v.box(-R, 0, -R, R, 0, R, st.wall); v.box(-1, 0, R, 1, 0, R, f"{st.stair}_stairs[facing=north]")
    v.shell(-R, 1, -R, R, 1, R, st.fence); v.box(-1, 1, R, 1, 1, R, AIR)
    q = R - 2
    v.cyl(0, 0, q, 1, 2, st.trim); v.cyl(0, 0, q - .6, 3, 3, pale); v.dome(0, 4, 0, q - 1, q - 1, pale, q - 1); v.box(0, 4, 0, 0, 4 + q - 1, 0, pale)
    v.cyl(0, 0, q - 1, 4, 4, r.pick(TILES), q - 2)
    y = 4 + q - 1
    v.box(-1, y, -1, 1, y + 1, 1, st.trim)
    for k in range(max(3, q // 2)):
        e = 1 if k < q // 4 else 0
        v.box(-e, y + 2 + 2 * k, -e, e, y + 2 + 2 * k, e, "waxed_cut_copper"); v.set(0, y + 3 + 2 * k, 0, st.fence)
    v.set(0, y + 2 + 2 * max(3, q // 2), 0, "end_rod")
    for dx, dz in FACE.values():
        v.box(dx * q - abs(dz), 1, dz * q - abs(dx), dx * q + abs(dz), 4, dz * q + abs(dx), st.trim); v.box(dx * q, 1, dz * q, dx * q, 3, dz * q, AIR)
        candles(v, dx * q, 1, dz * q)
    ctx.chest(v, 0, 1, -q, "north", "common", .4)
    return mend(v, st, r.f(.05, .35))


def bell_house(ctx, st, W, L):
    """One enormous bell in an open pavilion, and the log that rang it."""
    r = ctx.rng
    v = new(ctx, 4, 4, 20)
    base(v, st, 4, 4); v.box(-4, 0, -4, 4, 0, 4, st.wall); v.box(-1, 0, 4, 1, 0, 4, f"{st.stair}_stairs[facing=north]")
    log = f"stripped_{st.wood}_log"
    for x in (-3, 3):
        for z in (-3, 3): v.box(x, 1, z, x, 6, z, log)
    v.shell(-3, 6, -3, 3, 6, 3, st.wood + "_planks"); v.box(-3, 7, -3, 3, 7, 3, st.wood + "_planks")
    skirt(v, st, 3, 3, 7, 4, False); v.box(-1, 10, -1, 1, 10, 1, full(st.roof)); v.set(0, 11, 0, full(st.roof)); finial(v, st, 0, 12, 0)
    m = r.pick(["waxed_oxidized_copper", "waxed_exposed_copper", "waxed_weathered_copper"])
    v.box(-1, 2, -1, 1, 5, 1, m); v.box(0, 2, 0, 0, 4, 0, AIR); v.set(0, 6, 0, "iron_chain[axis=y]"); v.box(0, 3, 3, 0, 3, 5, log + "[axis=z]")
    v.set(0, 4, 3, "iron_chain[axis=y]"); v.set(0, 5, 3, "iron_chain[axis=y]")
    return mend(v, st, r.f(0, .35))


# -- the dead ------------------------------------------------------------------------

def mausoleum(ctx, st, W, L):
    """A domed tomb with a tall recess in each face, and somebody important underneath."""
    r = ctx.rng
    a = min(W, L, 15) // 2 - 1
    v = new(ctx, a + 1, a + 1, a * 3 + 18, 8)
    dome, tile = r.pick(DOMES + [full(st.roof)] * 3), r.pick(TILES + [st.trim] * 4)
    v.box(-a - 1, -8, -a - 1, a + 1, -1, a + 1, st.wall)
    H = a + 3
    v.box(-a, 0, -a, a, H, a, st.wall); v.box(-a + 2, 0, -a + 2, a - 2, H - 1, a - 2, AIR); v.box(-a + 2, -1, -a + 2, a - 2, -1, a - 2, st.floor)
    for dx, dz in FACE.values():
        for w in range(-2, 3):
            h = H - 2 - abs(w)
            v.box(dx * a + dz * w, 0, dz * a + dx * w, dx * a + dz * w, h, dz * a + dx * w, AIR if abs(w) < 2 else tile)
            v.set(dx * a + dz * w, h + (abs(w) < 2), dz * a + dx * w, tile)
            if abs(w) < 2 and dz != 1: v.box(dx * (a - 1) + dz * w, 0, dz * (a - 1) + dx * w, dx * (a - 1) + dz * w, h, dz * (a - 1) + dx * w, tile if w else st.wall)
    v.box(0, 0, a - 1, 0, 2, a - 1, AIR)
    for x in (-a, a):
        for z in (-a, a): v.box(x, 0, z, x, H + 2, z, st.pillar); v.set(x, H + 3, z, st.fence)
    v.cyl(0, 0, a - 1, H + 1, H + 2, st.wall, a - 2); v.cyl(0, 0, a - 2, H, H + 2, AIR); v.cyl(0, 0, a - 1, H + 2, H + 2, tile, a - 2)
    t = onion(v, 0, H + 3, 0, a - 1, dome); finial(v, st, 0, t + 1, 0, r.ch(.4))
    if a >= 5:                                                   # the coffin upstairs is empty; the real one is below
        v.box(-2, -6, -2, 2, -3, 2, AIR); v.box(-2, -7, -2, 2, -7, 2, st.floor)
        v.box(-a + 2, -6, -a + 2, -a + 2, -1, -a + 2, AIR)
        q = -a + 2
        v.box(q, -6, q, -2, -5, q, AIR); v.box(-2, -6, q, -2, -5, -2, AIR)
        for y in range(-6, 0): v.set(q, y, q, "ladder[facing=south]")
        sarcophagus(v, ctx, 0, -6, 0, "z", st.pillar, st.slab + "_slab", .7); skull(v, 2, -6, 2); candles(v, 2, -6, -2)
        sarcophagus(v, ctx, 0, 0, 0, "z", st.trim, st.slab + "_slab", 0)
    else: sarcophagus(v, ctx, 0, 0, 0, "z", st.trim, st.slab + "_slab", .7)
    return mend(v, st, r.f(.1, .5))


def graveyard(ctx, st, W, L):
    """Rows of the forgotten, behind a low fence."""
    r = ctx.rng
    a, b, dry = W // 2, L // 2, arid(ctx)
    v = new(ctx, a, b, 14)
    v.box(-a, -6, -b, a, -2, b, "dirt" if not dry else st.wall); v.box(-a, -1, -b, a, -1, b, "grass_block" if not dry else "sand")
    v.shell(-a, 0, -b, a, 0, b, st.wall); v.shell(-a, 1, -b, a, 1, b, "iron_bars" if r.ch(.5) else st.fence)
    for x in (-a, a):
        for z in (-b, b): v.box(x, 0, z, x, 2, z, st.pillar)
    v.box(-1, 0, b, 1, 1, b, AIR); v.box(-2, 0, b, -2, 3, b, st.pillar); v.box(2, 0, b, 2, 3, b, st.pillar); v.box(-2, 4, b, 2, 4, b, full(st.slab)); v.set(0, 5, b, st.trim)
    v.box(0, -1, -b + 1, 0, -1, b, st.road)
    stones = ["cobblestone_wall", "mossy_cobblestone_wall", st.fence, "stone_brick_stairs[facing=north]", "polished_andesite", "mossy_stone_bricks", "chiseled_stone_bricks"]
    for z in range(-b + 2, b - 3, 4):
        for x in range(-a + 2, a - 1, 2):
            if abs(x) < 1 or r.ch(.15): continue
            m = r.pick(stones)
            v.set(x, 0, z, m)
            if r.ch(.25): v.set(x, 1, z, r.pick(["stone_brick_slab", "cobblestone_slab", st.fence]))
            v.box(x, -1, z + 1, x, -1, z + 2, r.pick(["podzol", "coarse_dirt", "rooted_dirt"]))
            if r.ch(.3): v.set(x, -1, z + 1, "podzol"); v.set(x, 0, z + 1, "poppy" if r.wear < .5 else r.pick(["dead_bush", "fern"]))
            elif r.ch(.06): ctx.suspicious(v, x, -1, z + 1)
    if b > 5 and not dry: tree(v, r.pick([-1, 1]) * (a - 2), 0, b - 2, r.pick(["dark_oak", "oak", "pale_oak"]) if r.ch(.5) else "spruce", r.i(5, 8))
    v.set(-1, 0, -b + 1, "lantern"); v.box(1, 0, -b + 1, 1, 0, -b + 1, st.slab + "_slab")
    ctx.chest(v, 0, 0, -b + 1, "south", "crypt", .3)
    return mend(v, st, 0)


def steep_pyramid(ctx, st, W, L):
    """A narrow, needle-sharp pyramid with a little chapel on its front."""
    r = ctx.rng
    a = min(W, L - 4, 15) // 2
    b = a + 2
    v = new(ctx, a, b, a * 3 + 8)
    v.box(-a, -6, -b, a, -1, b, st.wall)
    H = int(a * 2.2)
    for k in range(H):
        e = int(round(a * (1 - k / H)))
        v.box(-e, k, -2 - e, e, k, -2 + e, st.wall)
        if k % 5 == 4: v.shell(-e, k, -2 - e, e, k, -2 + e, st.trim)
    v.set(0, H, -2, st.trim)
    v.box(-2, 0, a - 3, 2, 4, b, st.wall); v.box(-3, 5, a - 3, 3, 5, b, full(st.slab)); v.box(-1, 0, 2, 1, 2, b, AIR); v.box(0, 3, a - 2, 0, 3, b, AIR)
    for s in (-1, 1): v.box(s * 2, 0, b, s * 2, 4, b, st.pillar)
    h = max(1, a - 4)
    v.box(-h, 0, -2 - h, h, 2, 1, AIR); v.box(-h, -1, -2 - h, h, -1, b, st.floor)
    sarcophagus(v, ctx, 0, 0, -2, "z", st.pillar, st.slab + "_slab", .7, "crypt")
    ctx.pot(v, h, 0, -2 - h); candles(v, -h, 0, -2 - h)
    return mend(v, st, r.f(.05, .4), .3)


def tower_tomb(ctx, st, W, L):
    """A tower with a family on every floor."""
    return building(ctx, st, 9, 9, ctx.rng.i(4, 6), 5, ctx.rng.pick(["flat", "dome"]), "crypt", ctx.rng.f(.1, .5), 9, 6, True, .3, .25)


def pillar_tomb(ctx, st, W, L):
    """A stone chest on steps under an open canopy, for someone who wished to be looked at."""
    r = ctx.rng
    v = new(ctx, 4, 4, 18)
    y = tiers(v, st, 4, 4, 2, 1)
    for x in (-2, 2):
        for z in (-2, 2): v.box(x, y, z, x, y + 4, z, st.pillar)
    v.box(-2, y + 5, -2, 2, y + 5, 2, full(st.slab)); roof_spire(v, -2, -2, 2, 2, y + 5, st, r.i(1, 2))
    sarcophagus(v, ctx, 0, y, 0, "z", st.trim, st.slab + "_slab", .5)
    return mend(v, st, r.f(.1, .4))


# -- monuments -------------------------------------------------------------------------

def obelisk(ctx, st, W, L):
    r = ctx.rng
    m = r.pick([st.pillar, st.wall, "smooth_sandstone", "polished_granite", "polished_blackstone", "polished_diorite"])
    v = new(ctx, 4, 4, 34)
    y = tiers(v, st, 4, 4, 2, 1)
    h = r.i(11, 22)
    v.box(-2, y, -2, 2, y + 1, 2, st.trim); v.box(-1, y + 2, -1, 1, y + h, 1, m)
    for yy in range(y + 4, y + h - 1, 3):                          # writing that nobody can read
        for dx, dz in FACE.values():
            if r.ch(.8): v.set(dx, yy, dz, st.trim)
    v.where((-1, y + h + 1, -1, 1, y + h + 1, 1), lambda X, Y, Z: abs(X) + abs(Z) <= 1, m); v.set(0, y + h + 2, 0, m); v.set(0, y + h + 3, 0, "lightning_rod")
    return mend(v, st, r.f(0, .3))


def victory_column(ctx, st, W, L):
    """A great column wound about with its own story, and whoever paid for it on top."""
    r = ctx.rng
    v = new(ctx, 4, 4, 46)
    y = tiers(v, st, 4, 4, 1, 1)
    v.box(-3, y, -3, 3, y + 3, 3, st.wall); v.box(-3, y + 4, -3, 3, y + 4, 3, st.trim)
    h = r.i(14, 24)
    lo, hi, p = y + 5, y + 5 + h, r.i(6, 9)
    v.cyl(0, 0, 2, lo, hi, st.wall)
    v.where((-2, lo, -2, 2, hi, 2), lambda X, Y, Z: (np.hypot(X, Z) > 1.6) & (np.hypot(X, Z) <= 2.35) & (((Y - lo) / p - np.arctan2(Z, X) / (2 * math.pi)) % 1 < 1.6 / p), r.pick([st.trim, "waxed_cut_copper", "polished_deepslate", "smooth_quartz"]))
    v.box(-2, hi + 1, -2, 2, hi + 1, 2, st.trim); v.box(-3, hi + 2, -3, 3, hi + 2, 3, full(st.slab)); v.shell(-3, hi + 3, -3, 3, hi + 3, 3, st.fence)
    figure(v, 0, hi + 3, 0, st.pillar, "polished_andesite", st.trim, r.i(0, 3))
    return mend(v, st, r.f(.05, .4))


def triumph(ctx, st, W, L):
    """An arch raised for a victory that no one remembers."""
    r = ctx.rng
    a = r.i(5, min(W, 21) // 2)
    three = a >= 8
    h = 2 if a < 7 or three else 3
    b = 2 if L < 11 or r.ch(.5) else 3
    H = r.i(11, 15)
    v = new(ctx, a, b, H + 14)
    v.box(-a, -6, -b, a, -1, b, st.wall); v.box(-h, -1, -b - 1, h, -1, b + 1, st.road)
    v.box(-a, 0, -b, a, H, b, st.wall)
    arch(v, "x", -h, h, -b, b, 0, H - h - 5, st.wall, H, st.trim)
    if three:
        for s in (-1, 1):
            c = s * (h + 1 + (a - h) // 2)
            v.box(c - 1, 0, -b, c + 1, 3, b, AIR); v.box(c, 4, -b, c, 4, b, AIR); v.box(c - 1, -1, -b, c + 1, -1, b, st.road)
            for z in (-b, b): v.box(c - 1, 6, z, c + 1, 8, z, st.accent)
    for z in (-b - 1, b + 1):
        for x in (-a, -h - 2, h + 2, a): v.box(x, -1, z, x, H - 4, z, st.pillar); v.set(x, 0, z, st.trim); v.set(x, H - 4, z, st.trim)
        v.box(-a, H - 3, z, a, H - 3, z, full(st.slab))
    v.box(-a, H - 3, -b, a, H - 3, b, st.trim, only=lambda q: ~is_air[q]); cornice(v, -a, -b, a, b, H, st.stair)
    top = r.pick(["figure", "pair", "plain", "steps"])
    if top == "figure": v.box(-2, H + 1, -1, 2, H + 1, 1, st.trim); figure(v, 0, H + 2, 0, st.pillar, "polished_andesite", st.trim, r.i(0, 3))
    elif top == "pair":
        for s in (-1, 1): figure(v, s * (a - 2), H + 1, 0, st.pillar, "polished_andesite", st.trim, r.i(0, 3))
    elif top == "steps":
        for k in range(3): v.box(-a + 2 + k * 2, H + 1 + k, -b + k // 2, a - 2 - k * 2, H + 1 + k, b - k // 2, st.wall)
    return mend(v, st, r.f(.1, .5))


def colossus(kind):
    def make(ctx, st, W, L):
        r = ctx.rng
        body = r.pick([st.pillar, st.pillar, "stone_bricks", "polished_andesite", "smooth_sandstone", "polished_diorite", "polished_tuff", "weathered_copper"])
        pale = r.pick(["polished_andesite", "smooth_stone", "polished_diorite", "calcite"])
        v = {"robed": lambda: centred(statue(r, "robed", body, st.trim, pale)), "dwarf": lambda: centred(statue(r, "dwarf", body, st.trim, pale))}.get(kind, lambda: FIGURES[kind](ctx, st, body, pale))()
        q = Vox(r, v.o[0] - 1, -6, v.o[2] - 1, v.hi[0] + 1, v.hi[1], v.hi[2] + 1)
        a, b = min(v.hi[0], 6), min(v.hi[2], 8)
        q.box(-a, -6, max(v.o[2], -8), a, -1, b, st.wall)
        q.stamp(v, v.o[0], 0, v.o[2])
        return mend(q, st, r.f(.05, .45))
    return make


def centred(p):
    a, d = p.arr.shape[0] // 2, p.arr.shape[2] // 2
    v = Vox(p.rng, -a, p.o[1], -d, p.arr.shape[0] - 1 - a, p.hi[1], p.arr.shape[2] - 1 - d, p.arr)
    return v


def seated(ctx, st, body, pale):
    """A king upon a throne."""
    v = Vox(ctx.rng, -5, 0, -5, 5, 22, 6)
    v.box(-5, 0, -5, 5, 1, 6, st.trim)
    v.box(-4, 2, -4, 4, 5, 2, st.wall); v.box(-4, 6, -4, 4, 15, -4, st.wall); v.box(-3, 16, -4, 3, 16, -4, st.trim); v.set(0, 17, -4, st.trim)
    for s in (-1, 1):
        v.box(s * 4, 6, -3, s * 4, 7, 2, st.wall); v.box(s * 4, 8, 1, s * 4, 8, 2, st.trim)
        v.box(s * 1, 6, -1, s * 2, 7, 3, body); v.box(s * 1, 2, 3, s * 2, 6, 3, body); v.box(s * 1, 2, 4, s * 2, 2, 4, pale)      # knees, shins, feet
        v.box(s * 3, 9, -2, s * 3, 12, -2, body); v.box(s * 3, 8, -1, s * 3, 9, 2, body); v.set(s * 3, 9, 3, pale)
    v.box(-2, 6, -3, 2, 13, -1, body); v.box(-1, 14, -3, 1, 16, -1, pale); v.box(-1, 17, -3, 1, 17, -1, st.trim)
    for x, z in ((-1, -3), (1, -3), (-1, -1), (1, -1), (0, -1)): v.set(x, 18, z, st.trim)
    v.box(0, 13, 0, 0, 14, 0, pale); v.box(3, 9, 3, 3, 15, 3, st.trim)
    return v


def winged(ctx, st, body, pale):
    """Someone with wings, looking down."""
    v = Vox(ctx.rng, -6, 0, -4, 6, 26, 4)
    v.box(-3, 0, -3, 3, 1, 3, st.trim); v.box(-2, 2, -2, 2, 2, 2, st.wall)
    v.box(-2, 3, -1, 2, 7, 1, body); v.box(-1, 8, -1, 1, 13, 1, body); v.box(-2, 11, 0, 2, 13, 0, body); v.box(0, 14, 0, 0, 14, 0, pale); v.box(-1, 15, -1, 1, 17, 1, pale); v.box(-1, 17, -1, 1, 17, 0, st.trim)
    v.box(-2, 10, 1, 2, 10, 2, body); v.box(-1, 11, 2, 1, 11, 2, pale)
    for s in (-1, 1):
        for k, low, top in ((1, 9, 14), (2, 6, 17), (3, 7, 19), (4, 9, 19), (5, 12, 17), (6, 15, 16)):
            v.box(s * k, low, -2, s * k, top, -2, pale)
            if k < 5: v.set(s * k, top, -3, st.trim)
    v.box(-1, 11, -2, 1, 13, -2, pale)
    return v


def sentinel(ctx, st, body, pale):
    """A knight leaning on a sword taller than a house."""
    v = Vox(ctx.rng, -5, 0, -4, 5, 24, 5)
    v.box(-4, 0, -3, 4, 1, 4, st.trim)
    for s in (-1, 1): v.box(s, 2, -1, s * 2, 8, 1, body); v.box(s, 2, 2, s * 2, 2, 2, pale); v.box(s * 4, 12, -1, s * 4, 15, 1, body); v.box(s * 3, 14, -2, s * 5, 16, 2, st.trim); v.box(s * 3, 11, 1, s * 3, 12, 3, body); v.set(s * 2, 12, 3, body); v.set(s, 12, 3, pale)
    v.box(-2, 8, -1, 2, 9, 1, st.trim); v.box(-3, 10, -1, 3, 16, 1, body); v.box(-1, 17, -1, 1, 20, 1, pale); v.box(-1, 18, 1, 1, 18, 1, "black_concrete"); v.box(-1, 21, -1, 1, 21, 1, st.trim); v.box(0, 21, -2, 0, 23, 0, st.accent)
    v.box(0, 2, 3, 0, 10, 3, "polished_andesite"); v.box(-2, 11, 3, 2, 11, 3, st.trim); v.box(0, 12, 3, 0, 14, 3, st.trim)
    v.box(-3, 3, -2, 3, 15, -2, st.accent)
    return v


def sphinx(ctx, st, body, pale):
    """It has asked its question and is still waiting."""
    v = Vox(ctx.rng, -4, 0, -8, 4, 14, 8)
    v.box(-4, 0, -8, 4, 0, 8, st.wall)
    v.box(-3, 1, -7, 3, 5, 1, body); v.box(-2, 6, -7, 2, 6, 0, body)
    for s in (-1, 1): v.box(s * 2, 1, 2, s * 3, 2, 7, body); v.box(s * 4, 1, -7, s * 4, 4, -3, body)
    v.box(-2, 5, 0, 2, 7, 3, body); v.box(-3, 7, 0, 3, 11, 2, st.accent); v.box(-1, 8, 1, 1, 11, 3, pale); v.box(-2, 12, 0, 2, 12, 2, st.accent); v.box(-1, 10, 3, 1, 10, 3, pale)
    v.set(-1, 10, 3, "black_concrete"); v.set(1, 10, 3, "black_concrete"); v.box(0, 6, 3, 0, 7, 3, st.trim)
    v.box(0, 1, 4, 0, 2, 4, st.trim)
    return v


def head(ctx, st, body, pale):
    """Only the head, sunk to the chin. The rest may be down there."""
    v = Vox(ctx.rng, -5, -4, -5, 5, 12, 5)
    v.box(-3, -4, -3, 3, 8, 3, body); v.box(-4, 0, -2, 4, 6, 2, body); v.box(-2, 9, -2, 2, 9, 2, body)
    v.box(-3, 6, 4, 3, 6, 4, body); v.box(0, 2, 4, 0, 5, 4, pale); v.set(0, 2, 5, pale); v.box(-1, 2, 4, 1, 2, 4, pale)
    for s in (-1, 1): v.box(s * 1, 4, 3, s * 2, 5, 3, "black_concrete"); v.box(s * 5, 2, -1, s * 5, 5, 0, pale)
    v.box(-2, 0, 4, 2, 0, 4, pale)
    if ctx.rng.ch(.5): v.box(-4, 8, -4, 4, 9, 4, st.trim, only=lambda q: q == 0); v.box(-3, 10, -3, 3, 11, 3, st.trim, only=lambda q: q == 0)
    return v


def hand(ctx, st, body, pale):
    """A hand as big as a barn, reaching up out of the ground."""
    v = Vox(ctx.rng, -5, -4, -3, 5, 17, 5)
    v.box(-2, -4, -1, 2, 2, 1, body); v.box(-3, 3, -1, 3, 8, 1, body); v.box(-2, 4, 2, 2, 7, 2, pale)
    for x, h, bend in ((-3, 11, 1), (-1, 14, 0), (1, 13, 1), (3, 11, 2)):
        v.box(x, 9, 0, x, h - 2, 1, body); v.box(x, h - 1, bend, x, h, bend + 1, body)
    v.box(4, 4, 0, 4, 7, 1, body); v.box(5, 6, 1, 5, 9, 2, body)
    if ctx.rng.ch(.4): v.set(0, 8, 3, "sea_lantern"); v.set(0, 7, 3, pale)
    return v


def rider(ctx, st, body, pale):
    """A rider on a rearing horse. The plinth says who. It has been scratched out."""
    v = Vox(ctx.rng, -3, 0, -7, 3, 20, 7)
    v.box(-3, 0, -6, 3, 1, 6, st.trim); v.box(-2, 2, -5, 2, 3, 5, st.wall)
    for s in (-1, 1): v.box(s, 4, -4, s, 7, -3, body); v.box(s, 9, 3, s, 9, 5, body); v.box(s, 7, 5, s, 8, 5, body); v.box(s * 2, 8, -1, s * 2, 11, 0, pale)
    for k in range(7): v.box(-1, 7 + k // 2, -4 + k, 1, 9 + k // 2, -4 + k, body)
    v.box(0, 5, -6, 0, 9, -5, body); v.box(0, 11, 3, 0, 14, 4, body); v.box(-1, 11, 3, 1, 12, 3, body); v.box(0, 14, 4, 0, 15, 6, body); v.set(0, 16, 4, body)
    v.box(-1, 11, -1, 1, 15, 0, pale); v.box(0, 16, -1, 0, 17, 0, st.trim); v.box(2, 14, 0, 2, 14, 2, pale); v.box(2, 14, 3, 2, 19, 3, st.trim)
    return v


FIGURES = {"seated": seated, "winged": winged, "sentinel": sentinel, "sphinx": sphinx, "head": head, "hand": hand, "rider": rider}


def armillary(ctx, st, W, L):
    """Copper rings within rings, once turned by hand to follow the sky."""
    r = ctx.rng
    R = min(W, L, 15) // 2 - 1
    v = new(ctx, R + 1, R + 1, R * 2 + 10)
    base(v, st, R + 1, R + 1); v.cyl(0, 0, R, 0, 0, st.wall); v.box(-1, 0, R - 0, 1, 0, R, f"{st.stair}_stairs[facing=north]")
    v.box(-1, 1, -1, 1, 1, 1, st.trim); v.box(0, 2, 0, 0, 3, 0, st.pillar)
    c, cu = 3 + R, r.pick(["waxed_cut_copper", "waxed_oxidized_cut_copper", "waxed_exposed_cut_copper"])
    bx = (-R, 3, -R, R, 3 + 2 * R, R)
    ring = lambda f, w: (lambda X, Y, Z: (abs(np.sqrt(X * X + (Y - c) ** 2 + Z * Z) - R + .2) < .75) & (abs(f(X, Y - c, Z)) < w))
    for f, w in ((lambda X, Y, Z: X, .5), (lambda X, Y, Z: Z, .5), (lambda X, Y, Z: Y - X * .5, .75)): v.where(bx, ring(f, w), cu)
    v.line((0, 3, 0), (0, 3 + 2 * R, 0), st.fence); v.set(0, c, 0, "shroomlight" if r.wear < .5 else "ochre_froglight[axis=y]")
    return mend(v, st, r.f(0, .3), .3)


def sundial(ctx, st, W, L):
    r = ctx.rng
    R = min(W, L, 13) // 2
    v = new(ctx, R, R, 12)
    v.cyl(0, 0, R, -6, -1, st.wall); v.cyl(0, 0, R - 1, -1, -1, st.floor); v.cyl(0, 0, R - 1, -1, -1, st.accent, R - 2)
    for k in range(12):
        t = 2 * math.pi * k / 12
        x, z = round(math.cos(t) * (R - 1)), round(math.sin(t) * (R - 1))
        v.box(x, 0, z, x, 1 if k % 3 == 0 else 0, z, st.trim)
    for k in range(R - 1): v.box(0, 0, -k + R // 2, 0, k, -k + R // 2, st.pillar)
    return mend(v, st, r.f(0, .3), .3)


def fire_altar(ctx, st, W, L):
    """Steps up to a fire that was never supposed to go out."""
    r = ctx.rng
    a = min(W, L, 17) // 2
    n = a - 2
    v = new(ctx, a, a, n + 12)
    y = tiers(v, st, a, a, n, 1)
    v.box(-1, y, -1, 1, y, 1, st.trim)
    v.set(0, y + 1, 0, f"{r.pick(['campfire', 'soul_campfire'])}[lit={'true' if r.ch(.35) or r.wear < .5 else 'false'}]")
    for x in (-2, 2):
        for z in (-2, 2): v.box(x, y, z, x, y + r.i(3, 4), z, st.pillar)
    if a >= 6:                                                 # a room for whoever kept it burning
        v.box(-1, 0, -a + 4, 1, 2, -1, AIR); v.box(0, 0, -a, 0, 1, -a + 4, AIR)
        ctx.chest(v, 1, 0, -1, "north", "common", .6); candles(v, -1, 0, -1)
    return mend(v, st, r.f(0, .4))


# -- everyday places, built to last -----------------------------------------------------

def market(ctx, st, W, L):
    """A hall with no walls, and the stalls still standing in it."""
    r = ctx.rng
    a, b = W // 2, L // 2
    v = new(ctx, a, b, a + 14)
    base(v, st, a, b, st.road)
    H = r.i(5, 6)
    for x in sorted({-a, 0, a} if a > 5 else {-a, a}):
        for z in range(-b, b + 1, 4):
            if x == 0 and abs(z) > b - 3: continue
            v.box(x, 0, z, x, H - 1, z, st.pillar if x else f"stripped_{st.wood}_log"); v.set(x, 0, z, st.trim)
            for d in (-1, 1):
                if x: v.set(x, H - 1, z + d, f"{st.stair}_stairs[facing={'south' if d < 0 else 'north'},half=top]")
    v.shell(-a, H, -b, a, H, b, full(st.stair)); roof_gable(v, -a, -b, a, b, H + 1, st, "z")
    v.box(-a, H + 1, -b, a, H + 1, -b, st.wall); v.box(-a, H + 1, b, a, H + 1, b, st.wall)
    for z in range(-b + 2, b - 2, 5):
        for s in (-1, 1):
            if r.ch(.25): continue
            x, w = s * (a - 2), r.pick(["red", "yellow", "blue", "green", "orange", "white", "cyan"])
            v.box(x, 0, z, x, 0, z + 2, f"{st.wood}_slab[type=top]"); v.set(x, 0, z, r.pick(["barrel[facing=up]", "composter", "hay_block"]))
            v.set(x, 1, z + 1, r.pick(["flower_pot", "lantern", "candle", "potted_poppy"]))
            for zz in (z, z + 2): v.box(x - s, 0, zz, x - s, 2, zz, st.wood + "_fence")
            for zz in range(z, z + 3): v.box(x - s, 3, zz, x, 3, zz, (w if (zz - z) % 2 == 0 else "white") + "_wool")
    ctx.chest(v, a - 1, 0, -b + 1, "south", "common", .4)
    return mend(v, st, r.f(.05, .4))


def observatory(ctx, st, W, L):
    """A round tower with a slit in its dome, and the great glass still pointed at something."""
    r = ctx.rng
    R = min(W, L, 15) // 2
    H = r.i(9, 14)
    v = new(ctx, R, R, H + R + 10)
    v.cyl(0, 0, R, -6, -1, st.wall); v.cyl(0, 0, R - 1, -1, -1, st.floor)
    v.cyl(0, 0, R, 0, H, st.wall, R - 1); v.cyl(0, 0, R - 1, 0, H + R, AIR)
    m = H // 2
    for y in (m, H): v.cyl(0, 0, R - 1, y, y, st.wood + "_planks"); v.cyl(0, 0, R, y, y, full(st.stair), R - 1)
    v.cyl(0, 0, R + 1, H, H, st.trim, R)
    for y in (2, m + 2):
        for dx, dz in FACE.values():
            if (y > 2 or dz != 1) and dz != -1: v.box(dx * R, y, dz * R, dx * R, y + 1, dz * R, st.glass)
    v.dome(0, H + 1, 0, R, R, r.pick(["weathered_cut_copper", "oxidized_cut_copper", "smooth_quartz", "dark_prismarine"]), 1.4, AIR)
    v.box(-1, H + 3, 1, 1, H + R + 1, R + 1, AIR)
    v.box(0, H + 1, 0, 0, H + 2, 0, st.pillar); v.line((0, H + 2, -2), (0, H + R, R - 3 if R > 5 else 2), "waxed_cut_copper"); v.line((0, H + 3, -2), (0, H + R + 0, R - 4 if R > 5 else 1), "waxed_exposed_cut_copper")
    e = int((R - 1) * .7)
    for y in (0, m + 1): furnish(v, ctx, st, -e, -e, e, e, y, m - 1, "library", .3, {(0, z) for z in range(-R, 0)} | {(0, e)}, .45)
    climb(v, 0, -R + 1, 0, H)
    v.set(-2, H + 1, 2, "cartography_table")
    portal(v, st, R, 0 if R < 6 else 1, 2, 2)
    return mend(v, st, r.f(.1, .4))


def windmill(ctx, st, W, L):
    """Four sails, mostly. It has not turned in some time."""
    r = ctx.rng
    R, H, b = 4, r.i(11, 14), 6
    v = new(ctx, 7, b, H + 18)
    v.cyl(0, 0, R + 1, -6, -1, st.wall); v.cyl(0, 0, R - 1, -1, -1, st.floor)
    for y in range(H + 1):
        q = R + .6 * (1 - y / H)
        v.cyl(0, 0, q, y, y, st.wall if y < 5 else "white_terracotta" if st.moss else st.wall, R - 1); v.cyl(0, 0, R - 1, y, y, AIR)
    for y in (4, 9): v.cyl(0, 0, R - 1, y, y, st.wood + "_planks")
    v.cone(0, 0, R + 1.4, H + 1, 7, full(st.roof) if r.ch(.6) else st.wood + "_planks")
    climb(v, 0, -R + 1, 0, 9)
    c = H - 1
    v.box(0, c, 0, 0, c, R + 2, st.wood + "_log[axis=z]"); v.set(0, c + 1, R + 2, st.wood + "_planks"); v.set(0, c - 1, R + 2, st.wood + "_planks")
    z, tilt = R + 2, r.ch(.5)
    for sx, sy in (((1, 1), (-1, 1), (1, -1), (-1, -1)) if tilt else ((1, 0), (-1, 0), (0, 1), (0, -1))):
        torn = r.wear > .5 and r.ch(.3)
        for k in range(1, 8 if not tilt else 7):
            x, y = sx * k, c + sy * k
            v.set(x, y, z, st.wood + "_planks" if tilt else st.wood + "_fence")
            if tilt: v.set(x, y - sy, z, st.wood + "_planks")
            if k > 1 and not (torn and r.ch(.6)):
                if tilt: v.set(x + sx * 0, y + sy, z, "white_wool")
                else: v.set(x + sy, y + sx, z, "white_wool"); v.set(x + 2 * sy, y + 2 * sx, z, "white_wool") if k > 2 else None
    portal(v, st, R, 0, 2, 2); v.box(0, 0, R - 1, 0, 1, R + 1, AIR)
    furnish(v, ctx, st, -2, -2, 2, 2, 0, 4, "home", .4, {(0, -3), (0, -2), (0, 2)}, .4); v.set(1, 5, 0, "grindstone[face=floor,facing=north]"); v.set(-1, 5, 1, "hay_block"); v.set(-1, 5, 0, "barrel[facing=up]")
    return mend(v, st, r.f(.05, .35))


def greenhouse(ctx, st, W, L):
    """Glass, and what was kept warm under it, which has done very well without help."""
    r = ctx.rng
    a, b = min(W, 13) // 2, L // 2
    v = new(ctx, a, b, a + 12)
    base(v, st, a, b, "moss_block")
    gl = r.pick(["glass", "glass", "glass", "white_stained_glass", "lime_stained_glass", "light_blue_stained_glass"])
    v.shell(-a, 0, -b, a, 0, b, st.wall); v.shell(-a, 1, -b, a, 3, b, gl); v.box(-a + 1, 0, -b + 1, a - 1, 3, b - 1, AIR)
    for z in range(-b, b + 1):
        frame = (z + b) % 4 == 0 or z == b
        for x in range(-a, a + 1):
            y = 4 + int(round(math.sqrt(max(0, a * a - x * x)) * .8))
            low = 4 + int(round(math.sqrt(max(0, a * a - (abs(x) + 1) ** 2)) * .8)) if abs(x) < a else 4
            v.box(x, low, z, x, y, z, st.pillar if frame else gl)
            if z in (-b, b): v.box(x, 4, z, x, y - 1, z, gl)
        if frame: v.box(-a, 0, z, -a, 4, z, st.pillar); v.box(a, 0, z, a, 4, z, st.pillar)
    v.box(0, -1, -b + 1, 0, -1, b, st.road)
    for x in range(-a + 1, a):
        for z in range(-b + 1, b):
            if x and r.ch(.7): v.set(x, 0, z, r.pick(["azalea", "flowering_azalea", "fern", "short_grass", "sweet_berry_bush[age=1]" if r.wear < .5 else "fern", "moss_carpet"] + FLOWERS))
    tree(v, a // 2 + 0, 0, 0, r.pick(["oak", "cherry", "jungle"]), 4)
    v.set(-a + 1, 0, -b + 1, "composter"); v.box(-a + 2, 0, 0, -a + 2, 0, 0, "water_cauldron[level=3]")
    portal(v, st, b, 0, 2); ctx.chest(v, a - 1, 0, -b + 1, "west", "common", .35)
    return mend(v, st, r.f(.05, .4))


def well(ctx, st, W, L):
    r = ctx.rng
    v = new(ctx, 3, 3, 12, 9)
    v.box(-3, -9, -3, 3, -1, 3, st.wall); v.box(-3, -1, -3, 3, -1, 3, st.road); v.shell(-1, 0, -1, 1, 0, 1, st.wall); v.box(0, -7, 0, 0, -1, 0, AIR); v.box(0, -8, 0, 0, -5, 0, "water"); v.set(0, 0, 0, AIR)
    for x in (-2, 2):
        for z in (-2, 2): v.box(x, 0, z, x, 3, z, st.pillar if r.ch(.5) else st.wood + "_fence")
    v.box(-2, 4, -2, 2, 4, 2, st.wood + "_planks"); roof_spire(v, -2, -2, 2, 2, 4, st, 1); v.box(0, 2, 0, 0, 3, 0, "iron_chain[axis=y]"); v.set(0, 1, 0, "lantern[hanging=true]")
    return mend(v, st, r.f(0, .4))


def dovecote(ctx, st, W, L):
    """A round tower full of holes. The birds left with everyone else."""
    r = ctx.rng
    H = r.i(8, 12)
    v = new(ctx, 4, 4, H + 14)
    v.cyl(0, 0, 4, -6, -1, st.wall); v.cyl(0, 0, 4, 0, H, st.wall, 3); v.cyl(0, 0, 3, 0, H, AIR); v.cyl(0, 0, 3, -1, -1, st.floor)
    for y in range(4, H - 1, 2):
        for k in range(12):
            t = 2 * math.pi * (k + (y % 4 == 0) * .5) / 12
            if r.ch(.7): v.set(round(math.cos(t) * 4), y, round(math.sin(t) * 4), AIR)
    v.cone(0, 0, 5.4, H + 1, 6, full(st.roof)); v.cyl(0, 0, 5, 3, 3, full(st.stair), 4)
    portal(v, st, 4, 0, 2); v.box(-2, 0, -2, -1, 0, -2, "hay_block"); ctx.chest(v, 2, 0, -2, "south", "common", .4)
    return mend(v, st, r.f(.05, .5))


def gardens(ctx, st, W, L):
    """Terraces stepping up to the sky, planted once and never since."""
    r = ctx.rng
    a, b = W // 2, L // 2
    v = new(ctx, a, b, 24)
    base(v, st, a, b)
    n, dry = 3, arid(ctx)
    d = (2 * b + 1) // n
    for k in range(n):
        z1, h = b - k * d, 4 * k
        if k: v.box(-a, 0, -b, a, h - 1, z1, st.wall); v.box(-a, h, z1, a, h, z1, st.fence); v.box(-a, h - 1, z1, a, h - 1, z1, st.trim)
        for z in range(-b + 1 if k == n - 1 else z1 - d + 2, z1 - 1):
            for x in range(-a + 1, a):
                if abs(x) > 2 and r.ch(.75):
                    v.set(x, h - 1, z, "grass_block" if not dry else "packed_mud")
                    v.set(x, h, z, r.pick(FLOWERS + ["fern", "short_grass", "azalea", "oak_leaves[persistent=true]"]) if not dry else r.pick(["dead_bush", "acacia_leaves[persistent=true]"]))
        if k:
            for j in range(4):                                       # a flight up to this terrace
                zz = z1 + 4 - j - 1
                v.box(-1, h - 4, zz, 1, h - 4 + j - 1, zz, st.wall) if j else None
                v.box(-1, h - 4 + j, zz, 1, h + 3, zz, AIR); v.box(-1, h - 4 + j, zz, 1, h - 4 + j, zz, f"{st.stair}_stairs[facing=north]")
            v.box(-1, h, z1, 1, h + 2, z1, AIR)
            for x in range(-a + 1, a, 2):
                if abs(x) > 2:
                    for j in range(r.i(1, 3)): v.set(x, h - 2 - j, z1 + 1, "vine[north=true]")
    v.box(-a, 8, -b, a, 8, -b, st.fence)
    for s in (-1, 1): v.box(s * a, 8, -b, s * a, 12, -b, st.pillar); (tree(v, s * (a - 2), 8, -b + 2, r.pick(["cherry", "oak", "jungle"]), 5) if not dry else None)
    v.box(-a, 12, -b, a, 12, -b, full(st.stair))
    v.box(-2, 0, -b, 2, 2, -b + 2, AIR); v.box(0, 0, -b, 0, 1, -b, AIR); ctx.chest(v, 2, 0, -b + 1, "west", "common", .4)
    return mend(v, st, r.f(.05, .35), 1.5)


# name: (builder, least width, least length, traditions, weight, what it may be called)
CATALOGUE = {
    "chapel": (chapel, 9, 11, "church", 1.6, ["Chapel", "Church"]), "round church": (round_church, 11, 11, "church", 1, ["Round Church", "Chapter House"]),
    "stave church": (stave, 11, 13, "church", .8, ["Stave Church", "Ship Church"]), "cloister": (cloister, 13, 13, "church", .8, ["Cloister", "Priory"]),
    "bell tower": (campanile, 9, 9, "church classical", .8, ["Bell Tower", "Campanile"]), "winged figure": (colossus("winged"), 11, 9, "church classical", .5, ["Angel", "Winged Watcher"]),
    "graveyard": (graveyard, 9, 9, "church old", 1, ["Graveyard", "Churchyard"]),
    "mosque": (mosque, 13, 15, "domed", 2.2, ["Mosque", "Domed Mosque"]), "minaret": (lone_minaret, 9, 9, "domed", .6, ["Minaret", "Caller's Tower"]),
    "bathhouse": (bathhouse, 13, 13, "domed classical", .9, ["Bathhouse", "Baths"]), "domed tomb": (mausoleum, 11, 11, "domed old", 1.2, ["Mausoleum", "Domed Tomb"]),
    "crossing arch": (tetrapylon, 11, 11, "domed classical", .7, ["Four Arches", "Crossing"]), "fountain": (fountain, 9, 9, "domed classical civic", .6, ["Fountain"]),
    "temple": (temple, 11, 13, "classical", 1.4, ["Temple", "Treasury"]), "round temple": (tholos, 11, 11, "classical", 1, ["Rotunda", "Round Temple"]), "porch": (stoa, 13, 9, "classical civic", .7, ["Colonnade", "Long Porch"]),
    "theater": (amphitheatre, 15, 15, "classical", 1, ["Theater", "Amphitheater"]), "triumphal arch": (triumph, 11, 9, "classical", .9, ["Triumphal Arch", "Victory Arch"]),
    "victory column": (victory_column, 9, 9, "classical", .6, ["Victory Column", "Column"]), "seated king": (colossus("seated"), 11, 13, "classical old", .5, ["Seated King", "Throned King"]),
    "pagoda": (pagoda, 11, 11, "eastern", 2, ["Pagoda", "Nine Roofs"]), "shrine": (shrine, 9, 13, "eastern", 1.3, ["Shrine", "Gate Shrine"]), "stupa": (stupa, 11, 11, "eastern", 1, ["Stupa", "White Bell"]),
    "bell pavilion": (bell_house, 9, 9, "eastern", .8, ["Bell Pavilion", "Great Bell"]),
    "steep pyramid": (steep_pyramid, 11, 15, "old", 1, ["Needle Tomb", "Little Pyramid"]), "sphinx": (colossus("sphinx"), 9, 17, "old", .7, ["Sphinx", "Riddler"]), "tower tomb": (tower_tomb, 11, 11, "old", .7, ["Tower Tomb"]),
    "canopy tomb": (pillar_tomb, 9, 9, "old church", .6, ["Canopy Tomb", "Tomb"]), "obelisk": (obelisk, 9, 9, "old classical", .7, ["Obelisk", "Needle"]), "great head": (colossus("head"), 11, 11, "old", .5, ["Great Head", "Sunken Head"]),
    "great hand": (colossus("hand"), 11, 9, "old", .4, ["Great Hand", "Reaching Hand"]), "fire altar": (fire_altar, 11, 11, "old eastern", .7, ["Fire Altar", "Ever-Burning Steps"]), "terraced garden": (gardens, 13, 17, "old domed", .7, ["Hanging Gardens", "Terraces"]),
    "robed figure": (colossus("robed"), 13, 11, "church old", .4, ["Robed Figure", "Stone Prophet"]), "axe bearer": (colossus("dwarf"), 13, 11, "old", .4, ["Axe Bearer"]),
    "stone knight": (colossus("sentinel"), 11, 11, "church civic", .5, ["Stone Knight", "Sentinel"]), "horseman": (colossus("rider"), 9, 15, "civic classical", .6, ["Horseman", "Stone Rider"]),
    "clock tower": (clock_tower, 11, 11, "civic", .8, ["Clock Tower", "Stopped Clock"]), "market": (market, 11, 13, "civic", .9, ["Market Hall", "Old Market"]), "observatory": (observatory, 11, 11, "civic domed", .9, ["Observatory", "Star House"]),
    "windmill": (windmill, 15, 13, "civic", .8, ["Windmill", "Old Mill"]), "greenhouse": (greenhouse, 9, 11, "civic", .7, ["Greenhouse", "Glass Garden"]), "well": (well, 7, 7, "civic", .4, ["Well", "Wishing Well"]),
    "dovecote": (dovecote, 9, 9, "civic", .6, ["Dovecote", "Bird Tower"]), "star rings": (armillary, 11, 11, "civic domed", .6, ["Star Rings", "Armillary"]), "sundial": (sundial, 9, 9, "civic domed", .5, ["Sundial", "Hour Stones"]),
}
TRADITIONS = ("church", "domed", "classical", "eastern", "old", "civic")
OUTDOOR = {"graveyard", "windmill", "greenhouse", "terraced garden", "cloister", "shrine", "dovecote", "sundial"}      # pointless without a sky


class Stock:
    """The pieces one place draws on: weighted to its own traditions, and seldom the same thing twice."""

    def __init__(self, rng, biome="", deep=False, likes=None):
        self.r, self.deep, self.used = rng, deep, {}
        w = {t: 1.0 for t in TRADITIONS}
        if any(k in biome for k in DRY): w.update(domed=2.6, old=2, eastern=.5)
        elif any(k in biome for k in ("cherry", "bamboo", "jungle")): w.update(eastern=2.6, old=1.6)
        elif any(k in biome for k in ("snowy", "taiga", "grove")): w.update(church=2)
        self.likes = likes or [rng.wpick(w)]
        if not likes and rng.ch(.5): self.likes.append(rng.wpick({k: x for k, x in w.items() if k not in self.likes}))

    def names(self, W, L):
        return [k for k, q in CATALOGUE.items() if q[1] <= W and q[2] <= L and not (self.deep and k in OUTDOOR) and self.used.get(k, 0) < (1 if k == "well" else 3)]

    def weight(self, k):
        fam = CATALOGUE[k][3].split()
        return CATALOGUE[k][4] * (3 if any(f in self.likes for f in fam) else 1 if "civic" in fam else .35) * .12 ** self.used.get(k, 0)

    def draw(self, W, L):
        have = {k: self.weight(k) for k in self.names(W, L)}
        if not have: return None
        k = self.r.wpick(have)
        self.used[k] = self.used.get(k, 0) + 1
        return k


def make(name, ctx, st, W, L): return CATALOGUE[name][0](ctx, st, W, L)


def height(v): return int(np.nonzero((v.arr > AIR).any(axis=(0, 2)))[0].max()) + v.o[1]


def title(rng, name, near=None):
    """What people called it."""
    noun = rng.pick(CATALOGUE[name][5])
    if near and rng.ch(.45): return f"the {noun} of {near.name}" if not near.name.startswith("the ") else f"the {noun} by {near.name}"
    u = rng.f()
    if u < .4: return f"{rng.pick(lore.FIRST_M + lore.FIRST_D)}'s {noun}"
    if u < .6: return f"the {noun} of {rng.pick(lore.MAN_A)}{rng.pick(lore.MAN_B)}"
    return f"the {rng.pick(lore.KEEP_A + ['Old', 'Silent', 'Broken', 'Pale', 'Nameless', 'Lonely', 'Moonlit', 'Weeping'])} {noun}"


# -- centrepieces ------------------------------------------------------------------------
# Each returns (piece, half width, front, back, floor). The origin is just before the holy end; a round stair to the catacombs comes up at (0, -2), four blocks wide.

def grand_mosque(ctx, st, room):
    """A great dome among lesser ones, a fountain court before it, and four minarets."""
    r = ctx.rng
    h = 9 if room < 26 else r.i(10, 13)                           # half width of the hall
    rn, H = 8, r.i(9, 12)
    zf = 2 * h - rn                                                # its front wall
    court = min(22, room - zf)
    if court < 9: court = 0
    L = zf + court
    hw = h + 1
    dome, tile, rr = r.pick(DOMES), r.pick(TILES), h - 2
    v = Vox(r, -hw - 5, -7, -rn - 5, hw + 5, 80, L + 5)
    v.box(-hw - 2, -7, -rn - 2, hw + 2, -1, L + 2, st.wall)
    zc = zf - h
    v.box(-h, 0, -rn, h, H, zf, st.wall); v.box(-h + 1, 0, -rn + 1, h - 1, H - 1, zf - 1, AIR); v.box(-h + 1, -1, -rn + 1, h - 1, -1, zf - 1, st.floor)
    v.shell(-h, H - 1, -rn, h, H - 1, zf, tile); v.shell(-h, 5, -rn, h, 5, zf, st.trim)
    for k in range(-h, h + 1, 2):
        for z in (-rn, zf): v.box(k, H + 1, z, k, H + 1 + (k % 4 == 0), z, st.wall)
        for x in (-h, h): v.box(x, H + 1, zc + k, x, H + 1 + (k % 4 == 0), zc + k, st.wall)
    v.cyl(0, zc, rr, H + 1, H + 5, st.wall, rr - 1); v.cyl(0, zc, rr - 1, H, H + 5, AIR)
    for k in range(24):
        t = 2 * math.pi * (k + .5) / 24
        v.box(round(math.cos(t) * rr), H + 2, zc + round(math.sin(t) * rr), round(math.cos(t) * rr), H + 4, zc + round(math.sin(t) * rr), st.glass if k % 2 else st.pillar)
    v.cyl(0, zc, rr + 1, H + 5, H + 5, tile, rr - 1)
    t = onion(v, 0, H + 6, zc, rr, dome, r.pick([1.02, 1.08, 1.14])); finial(v, st, 0, t + 1, zc, True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = onion(v, sx * (h - 2), H + 1, zc + sz * (h - 2), 2, dome); finial(v, st, sx * (h - 2), q + 1, zc + sz * (h - 2))
            x, z = sx * (rr - 1), zc + sz * (rr - 1)
            v.box(x, 0, z, x + (sx < 0), H - 1, z + (sz < 0), st.pillar); v.box(x - 1 + (sx < 0), 0, z - 1 + (sz < 0), x + 1, 0, z + 1, st.trim, only=lambda a: is_air[a])
    g = stained(r, st)
    for k in range(-h + 3, h - 1, 3):
        for x in (-h, h): window(v, x, 2, 4, zc + k, g); window(v, x, 6, H - 3, zc + k, g)
        if abs(k) > 3: window(v, k, 6, H - 3, -rn, g)
    v.box(-3, 0, -rn, 3, H - 2, -rn, tile); v.box(-2, 0, -rn - 1, 2, 7, -rn - 1, st.wall); v.box(-1, 0, -rn, 1, 4, -rn, AIR); v.set(0, 5, -rn, AIR); v.set(0, 5, -rn - 1, tile)
    for k in range(5):                                               # the pulpit stair
        z = zc - k; v.box(h - 2, 0, z, h - 2, k - 1, z, st.wall) if k else None
        v.set(h - 2, k, z, f"{st.stair}_stairs[facing=north]"); v.box(h - 3, 0, z, h - 3, k, z, st.fence)
    v.box(h - 2, 0, zc - 5, h - 2, 4, zc - 5, st.wall)
    v.box(-4, 0, 3, 4, 0, 3, st.wood + "_fence"); v.box(-4, 0, 3, -4, 1, 3, st.pillar); v.box(4, 0, 3, 4, 1, 3, st.pillar)      # a screen before the stair down
    a, b = r.pick(CARPETS), r.pick(CARPETS)
    for z in range(4, zf - 1):
        for x in range(-h + 1, h):
            if v.air(x, 0, z) and r.ch(1 - .5 * min(1, r.wear)): v.set(x, 0, z, a if z % 3 and x % 4 else b)
    crown = next(y for y in range(H + 6, t + 2) if not v.air(0, y, zc))
    for x, z, y0 in ((0, zc, crown),): lantern(v, x, y0, z, y0 - 6, st.light)
    for sx in (-1, 1):
        x, z = sx * (h - 1), zc
        lantern(v, x, H, z, 4, st.light)
    ctx.lectern(v, -5, 0, -rn + 1, "south"); ctx.chest(v, -h + 1, 0, zf - 1, "north", "rich", .7); ctx.chest(v, h - 1, 0, zf - 1, "north", "common", .5)
    if court:
        v.box(-hw, 0, zf + 1, hw, 5, L, st.wall); v.box(-hw + 1, 0, zf + 1, hw - 1, 5, L - 1, AIR); v.box(-hw + 1, -1, zf + 1, hw - 1, -1, L - 1, st.road)
        q = hw - 4
        v.box(-hw + 1, 5, zf + 1, hw - 1, 5, L - 1, st.wall); v.box(-q + 1, 5, zf + 1, q - 1, 5, L - 5, AIR)
        for z in range(zf + 1, L - 3):
            for x in (-q, q):
                if (z - zf) % 3 == 1: v.box(x, 0, z, x, 4, z, st.pillar); v.set(x, 0, z, st.trim)
                else: v.set(x, 4, z, tile)
        for x in range(-q, q + 1):
            if (x + q) % 3 == 0 and abs(x) > 1: v.box(x, 0, L - 4, x, 4, L - 4, st.pillar); v.set(x, 0, L - 4, st.trim)
            elif abs(x) > 1: v.set(x, 4, L - 4, tile)
        for z in range(zf + 3, L - 3, 4):
            for x in (-hw + 2, hw - 2): v.dome(x, 6, z, 1.6, 2, dome, 1.2)
        for x in range(-q + 2, q - 1, 4): v.dome(x, 6, L - 2, 1.6, 2, dome, 1.2)
        m = (zf + L - 4) // 2                                        # where people washed
        v.cyl(0, m, 3, -1, 0, full(st.slab)); v.cyl(0, m, 2, 0, 0, "water"); v.box(0, 0, m, 0, 3, m, st.pillar)
        for k in range(6): v.box(round(math.cos(k * 1.047) * 3), 1, m + round(math.sin(k * 1.047) * 3), round(math.cos(k * 1.047) * 3), 3, m + round(math.sin(k * 1.047) * 3), st.fence)
        v.cyl(0, m, 3, 4, 4, full(st.slab)); v.dome(0, 5, m, 3, 3, dome, 1.3)
        v.box(-3, 0, L, 3, 9, L, st.wall); v.box(-3, 9, L, 3, 9, L, tile)
        portal(v, st, L, 2, 4, 1, True, tile)
    portal(v, st, zf, 2, 4, 1, True, tile)
    hh = H + rr * 2 + (r.i(1, 6) if r.ch(.85) else r.i(8, 16)); pair = (-rn, zf) if not court or r.ch(.5) else (-rn, L)
    if r.ch(.55): pair = pair[1:]                                        # two are enough for most
    for sx in (-1, 1):
        for z in pair:
            minaret(v, st, sx * (hw + 2), z, hh, dome, tile)
            v.box(sx * (hw + 2), 0, z + (2 if z < L else -2), sx * (hw + 2), 1, z + (2 if z < L else -2), AIR)
    return mend(v, st, r.f(.15, .35)), hw + 2, L, rn, 0


def pantheon(ctx, st, room):
    """A vast round room with a hole in the roof for the light, behind a forest of columns."""
    r = ctx.rng
    R = max(9, min((room - 1) // 2, r.i(11, 15)))
    rn = 8
    zc = R - rn
    zf = zc + R
    L = max(zf + 1, min(room, zf + 9))
    v = Vox(r, -R - 5, -7, -rn - 5, R + 5, R * 2 + 26, L + 4)
    v.cyl(0, zc, R + 1, -7, -1, st.wall)
    H = R - 1
    v.cyl(0, zc, R, 0, H + 2, st.wall, R - 2); v.cyl(0, zc, R - 2, 0, H + 2, AIR); v.cyl(0, zc, R - 2, -1, -1, st.floor)
    v.where((-R, -1, zc - R, R, -1, zc + R), lambda X, Y, Z: (np.hypot(X, Z - zc) <= R - 2) & ((X // 2 + (Z - zc) // 2) % 2 == 0), st.accent)
    for y in (4, H + 1): v.cyl(0, zc, R + .8, y, y, st.trim, R)
    for k in range(1, 8):                                          # figures in niches all round
        t = math.pi / 2 + 2 * math.pi * k / 8
        x, z = round(math.cos(t) * (R - 2)), zc + round(math.sin(t) * (R - 2))
        v.box(x, 0, z, x, 0, z, st.trim); v.box(x, 1, z, x, 3, z, st.pillar); v.set(x, 4, z, "polished_andesite")
    v.box(-2, 0, 3, 2, 0, 3, full(st.slab)); candles(v, -2, 1, 3); candles(v, 2, 1, 3); ctx.lectern(v, 0, 1, 3, "south")
    ctx.chest(v, -R + 4, 0, zc + 1, "east", "rich", .7); ctx.chest(v, R - 4, 0, zc + 1, "west", "common", .5)
    p = min(8, R - 2); p -= p % 2
    if L - zf >= 4:
        v.box(-p - 1, -7, zf - 2, p + 1, -1, L, st.wall); v.box(-p, -1, zf - 2, p, -1, L, st.floor)
        h = H - 1
        for x in range(-p, p + 1, 2):
            for z in range(L - 1, zf, -4): 
                if x: v.box(x, 0, z, x, h, z, st.pillar); v.set(x, 0, z, st.trim); v.set(x, h, z, st.trim)
        v.box(-p - 1, h + 1, zf - 1, p + 1, h + 1, L, full(st.slab)); v.box(-p - 1, h + 2, L, p + 1, h + 2, L, st.trim)
        for k in range(p + 3):
            e, y = p + 2 - k, h + 3 + k // 2
            for x in {-e, e}: v.box(x, y, zf - 1, x, y, L + 1, full(st.roof) if k % 2 else st.roof + "_slab")
            if e: v.box(-e + 1, y, L, e - 1, y, L, st.wall)
    v.dome(0, H + 3, zc, R - 1, R - 2, r.pick(DOMES + [full(st.roof), "smooth_stone"]), 1.6, AIR); v.cyl(0, zc, 2, H + R - 4, H + R + 3, AIR)
    v.box(-2, 0, zf - 3, 2, 5, L - 2 if L - zf < 4 else zf + 1, AIR); v.box(-3, 0, zf, -3, 6, zf, st.trim); v.box(3, 0, zf, 3, 6, zf, st.trim); v.box(-3, 6, zf, 3, 6, zf, st.trim)
    return mend(v, st, r.f(.12, .35)), R + 1, L, rn, 0


def great_temple(ctx, st, room):
    """Two rows of columns all round, a dark hall, and someone in stone waiting at the far end of it."""
    r = ctx.rng
    hw, rn, L = (10 if room >= 26 else 8), 9, min(room, 38)
    h = r.i(10, 13)
    v = Vox(r, -hw - 4, -7, -rn - 4, hw + 4, h + 22, L + 4)
    v.box(-hw - 2, -7, -rn - 2, hw + 2, -1, L + 2, st.wall); v.box(-hw, -1, -rn, hw, -1, L, st.floor)
    for z in range(-rn, L + 1, 3):
        for x in (-hw, hw): v.box(x, 0, z, x, h - 1, z, st.pillar); v.box(x, 0, z, x, 0, z, st.trim); v.set(x, h - 1, z, st.trim)
    for x in range(-hw, hw + 1, 4 if hw % 4 else 4):
        for z in (-rn, L, L - 3):
            if abs(x) > 1: v.box(x, 0, z, x, h - 1, z, st.pillar); v.set(x, h - 1, z, st.trim)
    v.box(-hw - 1, h, -rn - 1, hw + 1, h, L + 1, full(st.slab)); v.shell(-hw - 1, h + 1, -rn - 1, hw + 1, h + 1, L + 1, st.trim)
    v.box(-hw + 4, h, -rn + 4, hw - 4, h, L - 7, st.wood + "_planks")
    for k in range(hw + 3):
        e, y = hw + 2 - k, h + 2 + k // 2
        for x in {-e, e}: v.box(x, y, -rn - 1, x, y, L + 1, full(st.roof) if k % 2 else st.roof + "_slab")
        if e:
            for z in (-rn - 1, L + 1): v.box(-e + 1, y, z, e - 1, y, z, st.wall if abs(e) > 3 else st.accent)
    i, z0, z1 = hw - 3, -rn + 2, L - 5
    v.shell(-i, 0, z0, i, h - 1, z1, st.wall); v.box(-i + 1, 0, z0 + 1, i - 1, h - 1, z1 - 1, AIR)
    v.box(-2, 0, z1, 2, 6, z1, AIR); v.box(-3, 0, z1, -3, 7, z1, st.trim); v.box(3, 0, z1, 3, 7, z1, st.trim); v.box(-3, 7, z1, 3, 7, z1, st.trim)
    q = i - 2
    for z in range(6, z1 - 2, 4):
        for x in (-q, q): v.box(x, 0, z, x, h - 1, z, st.pillar); v.set(x, 0, z, st.trim); v.set(x, h - 1, z, st.trim)
    for z in range(8, z1 - 2, 4): v.box(-1, h, z, 1, h, z, AIR); v.box(0, h + 1, z, 0, h + 1, z, AIR)
    figure(v, 0, 1, 4, st.pillar, "polished_andesite", st.trim, r.i(0, 3)); v.box(-2, 0, 3, 2, 0, 5, st.trim)
    for s in (-1, 1):
        v.set(s * 2, 1, 5, f"campfire[lit={'true' if r.wear < .5 or r.ch(.3) else 'false'}]")
        ctx.chest(v, s * (i - 1), 0, z0 + 1, "south", "rich" if s > 0 else "common", .7)
        lantern(v, s * (i - 1), h, 2, 4, st.light)
    ctx.lectern(v, 3 if i > 4 else 2, 0, 6, "south")
    return mend(v, st, r.f(.15, .4)), hw + 1, L, rn, 0


CENTRES = {"church": None, "domed": grand_mosque, "classical": None, "eastern": great_temple, "old": great_temple, "civic": None}


def centre(r, stock):
    """The builder of the great building on the plaza; None is the cathedral."""
    t = r.pick(stock.likes) if r.ch(.8) else r.pick(TRADITIONS)
    if t == "classical": return r.pick([pantheon, great_temple])
    if t == "civic": return r.pick([None, pantheon])
    return CENTRES[t]


# -- standing alone ---------------------------------------------------------------------------

def build(world, ctx, site):
    """One piece out in the open: near a city, or a long way from anything."""
    r = ctx.rng
    W, L = site.size
    near = getattr(site, "near", None)
    st = near.style if hasattr(near, "style") and r.ch(.6) else surface_style(r, site.biome)
    p = make(site.piece, ctx, st, W, L).rotated(site.rot)
    w, d = p.arr.shape[0], p.arr.shape[2]
    x0, z0 = site.x - w // 2, site.z - d // 2
    s = (p.arr[:, -p.o[1] - 1:] > AIR).any(axis=1)
    xs, zs = np.nonzero(s.any(1))[0], np.nonzero(s.any(0))[0]
    x1, z1, x0_, z0_ = x0 + int(xs.max()), z0 + int(zs.max()), x0 + int(xs.min()), z0 + int(zs.min())
    c = Canvas(world, r, *site.box)                                 # never beyond what the planner has checked
    g = c.ground()
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    D = np.maximum(np.maximum(x0_ - X, X - x1), np.maximum(z0_ - Z, Z - z1))
    G = int(round(float(np.percentile(g[D <= 0], 60)))) + 1
    c.clear_plants(D < 3, g)
    # The ground is eased up or down to the piece over a few blocks, a step at a time.
    E = np.maximum(D, 0)
    T = np.where(E <= 5, np.clip(g, G - 1 - E, G - 1 + np.maximum(0, E - 1)), g).astype(int)
    for i, j in np.argwhere(T != g).tolist():
        a, b = i + c.o[0], j + c.o[2]
        top = STATES[int(c.orig[i, g[i, j] - c.o[1], j])][0]
        if top not in ("grass_block", "sand", "red_sand", "podzol", "snow_block", "coarse_dirt", "terracotta", "moss_block", "stone", "gravel", "mycelium"): top = "coarse_dirt"
        if T[i, j] > g[i, j]: c.box(a, g[i, j], b, a, T[i, j] - 1, b, "sandstone" if top == "sand" else "dirt")
        else: c.box(a, T[i, j] + 1, b, a, g[i, j] + 1, b, AIR)
        c.set(a, int(T[i, j]), b, top)
    c.stamp(p, x0, G, z0)
    dx, dz = {0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}[site.rot]
    ex, ez = {0: (site.x, z1), 1: (x0_, site.z), 2: (site.x, z0_), 3: (x1, site.z)}[site.rot]
    for k in range(1, 6):
        for o in (-1, 0, 1):
            a, b = ex + dx * k + dz * o, ez + dz * k + dx * o
            if c.inside(a, G, b) and r.ch(.95 - .12 * k - .25 * (r.wear > .5)): c.set(a, int(T[a - c.o[0], b - c.o[2]]), b, st.road)
    info = weather(c, ctx, T, E < 6)
    site.entrance = (ex + dx * 2, int(T[ex + dx * 2 - c.o[0], ez + dz * 2 - c.o[2]]) + 1, ez + dz * 2)
    return c.commit(), dict(piece=site.piece, near=near.name if near else None, **info)
