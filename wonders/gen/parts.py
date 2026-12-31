"""Reusable architecture: vaults, statues, buildings, towers, furniture, trees and mazes."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..styles import Style
from ..voxel import CW, FACE, OPP, Mix, Vox, arch, helix, noise, overgrow, rubble, ruin

BONES = Mix("bone_block*5 bone_block[axis=x]*3 packed_mud*2 coarse_dirt")


def full(prefix):
    """Full block belonging to a stair/slab family prefix."""
    return prefix + "s" if prefix.endswith(("brick", "tile")) else {"quartz": "quartz_block", "purpur": "purpur_block", "crimson": "crimson_planks", "warped": "warped_planks"}.get(prefix, prefix)


# -- rooms and vaults ---------------------------------------------------------

def vaulted(v, xb, zb, y0, spring, rise, wall, floor, rib, pillar=None, base=None, thick=2, rises=None, pr=2, glow=0.0):
    """A hall of groin vaults. xb / zb are bay boundary coordinates; pillars stand on inner crossings.

    Returns the ceiling height function so that callers can hang things from it.
    """
    xb, zb = sorted(xb), sorted(zb)
    rises = rises or [rise] * (len(xb) - 1)
    x0, x1, z0, z1 = xb[0], xb[-1], zb[0], zb[-1]
    top = y0 + spring + max(rises)

    def bays(A, bs):
        k = np.clip(np.searchsorted(bs, A, side="right") - 1, 0, len(bs) - 2)
        b = np.asarray(bs, float)
        c, h = (b[k] + b[k + 1]) / 2, (b[k + 1] - b[k]) / 2
        return k, np.clip(np.abs(A - c) / h, 0, 1)

    def ceil(X, Z):
        kx, u = bays(np.asarray(X), xb)
        _, w = bays(np.asarray(Z), zb)
        r = np.asarray(rises, float)[kx]
        return y0 + spring + np.maximum(r * np.sqrt(1 - u * u), r * np.sqrt(1 - w * w))

    def ribs(X, Z):
        _, u = bays(np.asarray(X), xb)
        _, w = bays(np.asarray(Z), zb)
        on = np.zeros(np.broadcast(X, Z).shape, bool)
        for b in zb:
            on = on | (np.abs(Z - b) <= 1)
        for b in xb:
            on = on | (np.abs(X - b) <= 1)
        return on
    v.box(x0 - thick, y0 - 2, z0 - thick, x1 + thick, top + thick, z1 + thick, wall)
    bx = (x0, y0, z0, x1, top + 1, z1)
    v.where(bx, lambda X, Y, Z: Y <= ceil(X, Z), AIR)
    # Ribs: lower the shell by one block along the bay lines.
    v.where(bx, lambda X, Y, Z: ribs(X, Z) & (Y <= ceil(X, Z)) & (Y > ceil(X, Z) - 1.1) & (Y >= y0 + spring), rib)
    v.box(x0, y0 - 1, z0, x1, y0 - 1, z1, floor)
    if pillar:
        for x in xb[1:-1]:
            for z in zb[1:-1]:
                column(v, x, z, y0, y0 + spring, pillar, base or rib, pr, "ochre_froglight[axis=y]" if v.rng.ch(glow) else None)
        for x in (x0, x1):                      # engaged half columns
            for z in zb[1:-1]:
                v.box(x - 1, y0, z - 1, x + 1, y0 + spring, z + 1, pillar)
    return ceil


def column(v, x, z, y0, y1, shaft, trim, r=2, light=None):
    """Massive chamfered column with a stepped plinth and a flaring capital."""
    v.where((x - r, y0, z - r, x + r, y1, z + r),
            lambda X, Y, Z: (abs(X - x) + abs(Z - z) <= 2 * r - (1 if r > 1 else 0)) & (Y == Y), shaft)
    v.box(x - r - 1, y0, z - r - 1, x + r + 1, y0, z + r + 1, trim)
    v.box(x - r, y0 + 1, z - r, x + r, y0 + 1, z + r, trim)
    for k in range(3):
        e = r + 1 - k // 2 if k < 2 else r
        v.where((x - e, y1 - k, z - e, x + e, y1 - k, z + e),
                lambda X, Y, Z: (abs(X - x) + abs(Z - z) <= 2 * e - 1) & (Y == Y), trim)
    m = y0 + min(6, (y1 - y0) // 2)
    v.where((x - r, m, z - r, x + r, m, z + r), lambda X, Y, Z: (abs(X - x) + abs(Z - z) <= 2 * r - 1) & (Y == Y), trim)
    if light:                                    # glowing runes set into the shaft
        for a, b in ((r, 0), (-r, 0), (0, r), (0, -r)):
            v.set(x + a, m, z + b, light); v.set(x + a, y1 - 4, z + b, light)


def lantern(v, x, y_ceiling, z, drop, light="lantern"):
    """Hang a lantern on a chain below the ceiling block at y_ceiling."""
    for k in range(1, drop):
        v.set(x, y_ceiling - k, z, "iron_chain[axis=y]")
    v.set(x, y_ceiling - drop, z, f"{light}[hanging=true]")


def candles(v, x, y, z):
    v.set(x, y, z, f"candle[candles={v.rng.i(1, 4)},lit={'true' if v.rng.ch(.7) else 'false'}]")


def skull(v, x, y, z):
    v.set(x, y, z, f"skeleton_skull[rotation={v.rng.i(0, 15)}]")


def sarcophagus(v, ctx, x, y, z, axis="z", mat="polished_andesite", lid="smooth_stone_slab", loot=.45, theme="crypt"):
    dx, dz = (1, 0) if axis == "x" else (0, 1)
    f = "south" if axis == "x" else "east"
    for k in (-1, 0, 1):
        v.set(x + dx * k, y, z + dz * k, mat)
        if k != -1 or v.rng.ch(.7):
            v.set(x + dx * k, y + 1, z + dz * k, lid)
    if not ctx.chest(v, x, y, z, f, theme, loot) and v.rng.ch(.6):
        v.set(x, y, z, "bone_block[axis=%s]" % axis)


def statue(rng, kind="dwarf", body="polished_deepslate", trim="chiseled_deepslate", pale="polished_tuff", eye="sea_lantern"):
    """A colossal figure facing south on a plinth. 13 wide, about 22 tall."""
    v = Vox(rng, 0, 0, 0, 12, 27, 10)
    v.box(1, 0, 1, 11, 1, 10, trim); v.box(2, 2, 2, 10, 2, 9, body)
    y = 3
    if kind == "dwarf":
        v.box(3, y, 3, 5, y + 1, 8, "deepslate_tiles"); v.box(7, y, 3, 9, y + 1, 8, "deepslate_tiles")   # boots
        v.box(3, y + 2, 3, 9, y + 5, 7, body)                                             # kilt
        v.box(3, y + 6, 3, 9, y + 6, 7, trim)                                             # belt
        v.box(2, y + 7, 3, 10, y + 12, 7, body)                                           # chest
        v.box(1, y + 10, 3, 11, y + 13, 7, body)                                          # shoulders
        v.box(1, y + 6, 4, 1, y + 9, 7, body); v.box(11, y + 6, 4, 11, y + 9, 7, body)    # arms
        v.box(1, y + 6, 8, 3, y + 7, 9, pale); v.box(9, y + 6, 8, 11, y + 7, 9, pale)     # hands
        v.box(4, y + 14, 3, 8, y + 17, 7, pale)                                           # head
        for k in range(7):                                                                # beard
            w = max(0, 2 - k // 3)
            v.box(6 - w, y + 14 - k, 8, 6 + w, y + 14 - k, 8, pale)
        v.box(6, y + 15, 8, 6, y + 15, 8, pale)
        v.set(5, y + 16, 7, eye); v.set(7, y + 16, 7, eye)
        v.box(3, y + 17, 2, 9, y + 18, 8, trim, only=lambda a: (a == 0)); v.box(4, y + 19, 3, 8, y + 19, 7, trim)
        v.box(5, y + 20, 4, 7, y + 20, 6, trim)
        v.box(2, y + 19, 5, 2, y + 21, 5, pale); v.box(10, y + 19, 5, 10, y + 21, 5, pale)
        v.box(6, 3, 9, 6, y + 9, 9, "polished_basalt")                                    # great axe
        v.box(4, y + 7, 9, 8, y + 9, 9, "iron_block" if rng.ch(.2) else "polished_andesite")
        v.box(3, y + 8, 9, 9, y + 9, 9, "polished_andesite")
    else:
        v.box(3, y, 3, 9, y + 7, 7, body); v.box(2, y, 2, 10, y + 1, 8, body)             # robes
        v.box(3, y + 8, 3, 9, y + 13, 7, body); v.box(2, y + 11, 3, 10, y + 13, 7, body)
        v.box(5, y + 14, 4, 7, y + 17, 6, pale)
        v.box(4, y + 14, 3, 8, y + 18, 5, trim, only=lambda a: a == 0); v.box(5, y + 18, 4, 7, y + 18, 6, trim)
        v.box(3, y + 8, 8, 9, y + 9, 8, body)
        v.box(6, 3, 9, 6, y + 14, 9, trim); v.box(5, y + 15, 9, 7, y + 15, 9, trim); v.box(6, y + 10, 9, 6, y + 17, 9, trim)
    return v


# -- buildings ------------------------------------------------------------------

def cornice(v, x0, z0, x1, z1, y, stair):
    """Ring of upside-down stairs around a rectangle of walls."""
    v.box(x0 - 1, y, z1 + 1, x1 + 1, y, z1 + 1, f"{stair}_stairs[facing=north,half=top]")
    v.box(x0 - 1, y, z0 - 1, x1 + 1, y, z0 - 1, f"{stair}_stairs[facing=south,half=top]")
    v.box(x0 - 1, y, z0, x0 - 1, y, z1, f"{stair}_stairs[facing=east,half=top]")
    v.box(x1 + 1, y, z0, x1 + 1, y, z1, f"{stair}_stairs[facing=west,half=top]")


def battlement(v, x0, z0, x1, z1, y, wall, cap):
    v.shell(x0, y, z0, x1, y, z1, wall)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x in (x0, x1) or z in (z0, z1)) and ((x - x0) + (z - z0)) % 3 != 2:
                v.set(x, y + 1, z, wall)
                v.set(x, y + 2, z, cap + "_slab")


def roof_gable(v, x0, z0, x1, z1, y, st, axis="z"):
    """Pitched roof with one block of overhang; the ridge runs along *axis*."""
    a0, a1, b0, b1 = (x0, x1, z0, z1) if axis == "z" else (z0, z1, x0, x1)
    lo, hi = ("east", "west") if axis == "z" else ("south", "north")
    put = (lambda a, yy, p, q, m: v.box(a, yy, p, a, yy, q, m)) if axis == "z" else \
          (lambda a, yy, p, q, m: v.box(p, yy, a, q, yy, a, m))
    k = 0
    while a0 - 1 + k <= a1 + 1 - k:
        l, r = a0 - 1 + k, a1 + 1 - k
        if l == r:
            put(l, y + k, b0 - 1, b1 + 1, full(st.roof))
            put(l, y + k + 1, b0 - 1, b1 + 1, st.roof + "_slab")
        else:
            put(l, y + k, b0 - 1, b1 + 1, f"{st.roof}_stairs[facing={lo}]")
            put(r, y + k, b0 - 1, b1 + 1, f"{st.roof}_stairs[facing={hi}]")
            for a in range(l + 1, r):
                put(a, y + k, b0, b1, AIR)
                for b in (b0, b1):
                    if a0 <= a <= a1:
                        put(a, y + k, b, b, st.wall)
        k += 1
    m = (a0 + a1) // 2
    if a1 - a0 >= 8:                       # attic window
        for b in (b0, b1):
            put(m, y + 2, b, b, AIR); put(m, y + 3, b, b, AIR)
    return y + k


def roof_spire(v, x0, z0, x1, z1, y, st, steep=2):
    v.box(x0 - 1, y, z0 - 1, x1 + 1, y, z1 + 1, full(st.roof))
    k = 0
    while x0 + k <= x1 - k and z0 + k <= z1 - k:
        for j in range(steep):
            yy = y + 1 + k * steep + j
            v.shell(x0 + k, yy, z0 + k, x1 - k, yy, z1 - k, full(st.roof))
            if x1 - k - (x0 + k) > 1:              # two thick, so each course carries the next
                v.shell(x0 + k + 1, yy, z0 + k + 1, x1 - k - 1, yy, z1 - k - 1, full(st.roof))
            if x1 - k - (x0 + k) > 3:
                v.box(x0 + k + 2, yy, z0 + k + 2, x1 - k - 2, yy, z1 - k - 2, AIR)
        k += 1
    top = y + 1 + k * steep
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
    v.box(cx, top, cz, cx, top + 1, cz, st.fence)
    v.set(cx, top + 2, cz, "lightning_rod")
    return top + 2


def windows(v, st, x0, z0, x1, z1, y, h, bay, broken=.6, wide=1):
    """Punch evenly spaced arched windows into the four walls of a storey."""
    for face in FACE:
        horiz = face in ("north", "south")
        a0, a1 = (x0, x1) if horiz else (z0, z1)
        c = {"north": z0, "south": z1, "west": x0, "east": x1}[face]
        n = max(1, (a1 - a0 - 2) // bay)
        for k in range(n):
            m = a0 + round((k + .5) * (a1 - a0) / n)
            for e in range(wide):
                a = m + e - (wide - 1) // 2
                if not a0 + 1 < a < a1 - 1:
                    continue
                for yy in range(y, y + h):
                    q = (a, yy, c) if horiz else (c, yy, a)
                    v.set(*q, AIR if v.rng.ch(broken * min(1, v.rng.wear)) else st.glass)
            s = 1 if face in ("south", "east") else -1
            for a in range(m - 1, m + wide + 1 - (wide - 1) // 2):
                q = (a, y - 1, c + s) if horiz else (c + s, y - 1, a)
                if a0 < a < a1:
                    v.set(*q, f"{st.slab}_slab[type=top]")
            q = (m, y + h, c) if horiz else (c, y + h, m)
            v.set(*q, st.trim)


def furnish(v, ctx, st, x0, z0, x1, z1, y, h, theme="home", loot=.5, avoid=(), fill=.35):
    """Scatter remains of daily life along the walls of a room."""
    r = v.rng
    spots = [(x, z0, "south") for x in range(x0, x1 + 1)] + [(x, z1, "north") for x in range(x0, x1 + 1)] + \
            [(x0, z, "east") for z in range(z0 + 1, z1)] + [(x1, z, "west") for z in range(z0 + 1, z1)]
    spots = [(x, z, f) for x, z, f in r.shuffled(spots)
             if v.get(x, y, z) == AIR and not v.air(x, y - 1, z) and not v.air(x - FACE[f][0], y, z - FACE[f][1])
             and (x, z) not in avoid]
    kit = {"home": "barrel bookshelf crafting pot pot cobweb hay loom cauldron", "library": "bookshelf bookshelf bookshelf bookshelf lectern candle cobweb",
           "smith": "anvil blast grindstone barrel cauldron coal", "barracks": "target hay barrel fletch rack cobweb",
           "crypt": "candle skull pot cobweb bone", "hall": "pot candle barrel cobweb"}[theme].split()
    if r.wear < .5: kit = [k for k in kit if k != "cobweb"]
    area = (x1 - x0 + 1) * (z1 - z0 + 1)
    for x, z, f in spots[:max(2, int(len(spots) * fill))]:
        k = r.pick(kit)
        if k == "bookshelf":
            v.box(x, y, z, x, y + min(h - 2, r.i(1, 2)), z, "bookshelf", only=lambda a: a == AIR)
        elif k == "pot": ctx.pot(v, x, y, z)
        elif k == "candle": candles(v, x, y, z)
        elif k == "skull": skull(v, x, y, z)
        elif k == "lectern" and r.ch(.3): ctx.lectern(v, x, y, z, f)
        elif k == "anvil": v.set(x, y, z, f"{r.pick(['chipped_anvil', 'damaged_anvil'])}[facing={CW[f]}]")
        elif k == "blast": v.set(x, y, z, f"blast_furnace[facing={f}]")
        elif k == "barrel": v.set(x, y, z, f"barrel[facing={r.pick(['up', f])}]")
        else:
            nm = {"crafting": "crafting_table", "cobweb": "cobweb", "hay": "hay_block", "loom": f"loom[facing={f}]",
                  "cauldron": "cauldron", "grindstone": f"grindstone[face=floor,facing={f}]", "coal": "coal_block",
                  "target": "target", "fletch": "fletching_table", "rack": "polished_blackstone_wall", "bone": "bone_block"}.get(k)
            if nm: v.set(x, y, z, nm)
    n = 0
    for x, z, f in spots[max(2, int(len(spots) * fill)) + 1:]:
        if n >= 1 + area // 90:
            break
        n += 1
        ctx.chest(v, x, y, z, f, theme if theme != "hall" else "common", loot)
    if min(x1 - x0, z1 - z0) >= 5 and r.ch(.6):          # a table
        cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
        for k in (-1, 0, 1):
            if v.get(cx + k, y, cz) == AIR and not v.air(cx + k, y - 1, cz):
                v.set(cx + k, y, cz, f"{st.wood}_slab[type=top]")
                if r.ch(.3): candles(v, cx + k, y + 1, cz)


def building(ctx, st, w, d, floors, fh=5, roof="gable", theme="home", decay=.4, bay=4, foundation=5, grand=False,
             light=.35, loot=.5, door=True):
    """A multi-storey building with its door in the middle of the south side (z = d - 1).

    y = 0 is the walking level of the ground floor.
    """
    r = ctx.rng
    decay *= r.wear
    H = floors * fh - 1
    v = Vox(r, -2, -foundation - 1, -2, w + 1, H + max(w, d) * 2 + 8, d + 1)
    X, Z = w - 1, d - 1
    v.box(0, -foundation - 1, 0, X, -2, Z, st.wall)
    v.box(-1, -foundation - 1, -1, X + 1, -1, Z + 1, st.wall, only=lambda a: a == 0)
    v.box(0, 0, 0, X, H, Z, AIR)
    v.shell(0, 0, 0, X, H, Z, st.wall)
    for x in (0, X):
        for z in (0, Z):
            v.box(x, 0, z, x, H, z, st.pillar)
    v.shell(0, 0, 0, X, 0, Z, full(st.stair))
    if grand:                                                  # projecting piers
        for z in (-1, Z + 1):
            for x in range(0, w, max(3, bay)):
                v.box(x, -1, z, x, H - 1, z, st.pillar)
        for x in (-1, X + 1):
            for z in range(0, d, max(3, bay)):
                v.box(x, -1, z, x, H - 1, z, st.pillar)
    tower = w >= 9 and w == d and w % 2 == 1 and floors > 3
    planks = f"{st.wood}_planks"
    fl = Mix(f"{planks}*5 {full(st.slab)}") if not (st.dark or grand) else st.floor
    for k in range(floors + 1):
        y = k * fh - 1
        v.box(1, y, 1, X - 1, y, Z - 1, st.floor if k in (0, floors) else fl)
        if 0 < k:
            v.shell(0, y, 0, X, y, Z, st.trim if k % 2 or grand else full(st.stair))
            cornice(v, 0, 0, X, Z, y, st.stair)
        if k < floors:
            windows(v, st, 0, 0, X, Z, k * fh + 1 if k else 2, fh - 3 if k else fh - 4 + (fh > 5), bay, .35 + decay, 2 if bay > 4 else 1)
    # Vertical circulation.
    avoid = set()
    if tower:
        rr = (w - 3) // 2
        c = w // 2
        helix(v, c, c, rr, rr, 0, H + 1, 2 * fh if 2 * fh <= 4 * rr else fh, full(st.slab), st.slab, "square", (.86 + r.f(-.03, .03) - .625) % 1, 3, 1)     # clear of the door, as in round_tower
        avoid = {(x, z) for x in range(1, X) for z in range(1, Z) if max(abs(x - c), abs(z - c)) == rr}
    elif w >= fh + 5 and d >= 7:
        for k in range(floors - (roof != "flat")):
            z, y = 1 + k % 2, k * fh
            up = k % 2 == 0
            for j in range(fh):
                x = (2 + j) if up else (2 + fh - 1 - j)
                v.box(x, y + j, z, x, y + max(j + 3, fh), z, AIR)
                v.set(x, y + j, z, f"{st.stair}_stairs[facing={'east' if up else 'west'}]")
                if j:
                    v.set(x, y + j - 1, z, f"{st.stair}_stairs[facing={'west' if up else 'east'},half=top]")
        avoid = {(x, z) for x in range(1, fh + 4) for z in (1, 2)}
    else:
        for k in range((floors - (roof != "flat")) * fh):
            v.set(1, k, 1, "ladder[facing=south]")
        avoid = {(1, 1), (1, 2)}
    if door:
        m = X // 2
        a, b = (m - 1, m + 1) if w % 2 and w > 8 else (m, m + (1 - w % 2))
        v.box(a - 1, 0, Z, b + 1, 4 if fh > 5 else 3, Z, st.trim)
        v.box(a, 0, Z - 1, b, 2, Z + 1, AIR)
        if b > a:
            v.set(a, 2, Z, f"{st.stair}_stairs[facing=west,half=top]"); v.set(b, 2, Z, f"{st.stair}_stairs[facing=east,half=top]")
        v.box(a - 1, 3, Z + 1, b + 1, 3, Z + 1, f"{st.slab}_slab[type=top]")
        avoid |= {(x, Z - 1) for x in range(a, b + 1)}
    if roof == "gable":
        roof_gable(v, 0, 0, X, Z, H, st, "z" if w <= d or r.ch(.3) else "x")
    elif roof == "spire":
        cornice(v, 0, 0, X, Z, H, st.stair)
        roof_spire(v, 0, 0, X, Z, H, st, 2 if w < 10 else r.i(1, 2))
    elif roof == "dome":
        v.box(0, H, 0, X, H, Z, st.floor)
        rr = min(w, d) / 2 - .5
        v.dome(X / 2, H + 1, Z / 2, rr, rr * 1.1, full(st.roof), 1.3, AIR)
        v.box(X // 2, H + int(rr * 1.1), Z // 2, X // 2, H + int(rr * 1.1) + 3, Z // 2, st.fence)
        battlement(v, 0, 0, X, Z, H + 1, full(st.stair), st.slab)
    else:
        battlement(v, 0, 0, X, Z, H + 1, full(st.stair), st.slab)
        for x in (0, X):
            for z in (0, Z):
                v.box(x, H + 1, z, x, H + 3, z, st.pillar); v.set(x, H + 4, z, st.fence)
    for k in range(floors):
        i0, i1, j0, j1 = (1, X - 1, 1, Z - 1) if not tower else (2, X - 2, 2, Z - 2)
        furnish(v, ctx, st, i0, j0, i1, j1, k * fh, fh, theme if r.ch(.75) else r.pick(["home", "library", "hall"]), loot, avoid)
        if r.ch(light):
            q = ((i0 + i1) // 2, (j0 + j1) // 2)
            if q not in avoid and not v.air(q[0], (k + 1) * fh - 1, q[1]) and v.get(q[0], (k + 1) * fh - 2, q[1]) == AIR:
                v.set(q[0], (k + 1) * fh - 2, q[1], f"{st.light}[hanging=true]")
    ruin(v, decay * r.f(.7, 1.2), 0, r.i(2, 5))
    if decay > .3 and r.ch(.7):
        rubble(v, r.i(2, max(2, X - 2)), 0, r.i(2, max(2, Z - 2)), r.i(1, 3), st.rubble)
    overgrow(v, r, st.vines, st.moss)
    return v


def round_tower(ctx, st, R, floors, fh=5, roof="cone", decay=.3, foundation=10, doors=("south",), loot=.6, theme="barracks"):
    """Cylindrical tower centred on (0, 0) with an interior spiral stair."""
    r = ctx.rng
    decay *= r.wear
    H = floors * fh
    v = Vox(r, -R - 3, -foundation, -R - 3, R + 3, H + R * 3 + 6, R + 3)
    v.cyl(0, 0, R, -foundation, -1, st.wall)
    v.cyl(0, 0, R + 1, -foundation, 0, st.wall, R)
    v.cyl(0, 0, R, 0, H, st.wall)
    v.cyl(0, 0, R - 2 if R > 4 else R - 1, 0, H + 1, AIR)
    ri = R - 2 if R > 4 else R - 1
    for k in range(floors + 1):
        v.cyl(0, 0, ri, k * fh - 1, k * fh - 1, st.floor if k in (0, floors) else f"{st.wood}_planks")
        v.cyl(0, 0, R, k * fh - 1, k * fh - 1, full(st.stair), ri)
        for face, (dx, dz) in FACE.items():
            if k < floors:
                for e in range(ri + 1, R + 2):
                    v.box(dx * e, k * fh + 1, dz * e, dx * e, k * fh + 2, dz * e, AIR)
    pitch = fh if 2 * math.pi * ri * .5 < 2 * fh else 2 * fh
    # The stair sets off just past the door and is overhead when it comes round again, so the doorway never cuts through it.
    dx, dz = FACE[doors[0]] if doors else (1, 0)
    helix(v, 0, 0, ri - .4, ri, 0, H, pitch, full(st.slab), st.slab, "round", (.86 + r.f(-.03, .03) - math.atan2(dz, dx) / (2 * math.pi)) % 1, 3, 1)
    for f in doors:
        dx, dz = FACE[f]
        for e in range(ri, R + 3):
            v.box(dx * e - abs(dz), 0, dz * e - abs(dx), dx * e + abs(dz), 2, dz * e + abs(dx), AIR)
            v.set(dx * e, 3, dz * e, st.trim)
    v.cyl(0, 0, R + 1, H, H, st.wall, ri)
    if roof == "cone":
        for k in range(6):                                      # arcaded belfry under the cone
            v.cyl(0, 0, R, H + k, H + k, st.wall, R - 1)
        for a in range(0, 360, 45):
            x, z = round(math.cos(math.radians(a)) * R), round(math.sin(math.radians(a)) * R)
            v.box(x - 1, H + 1, z - 1, x + 1, H + 3, z + 1, AIR)
        v.cone(0, 0, R + 1.5, H + 5, int(R * 2.2), full(st.roof))
        v.box(0, H + 5 + int(R * 2.2) - 1, 0, 0, H + 7 + int(R * 2.2), 0, st.fence)
    else:
        v.cyl(0, 0, R + 1, H + 1, H + 1, st.wall, R)
        v.where((-R - 2, H + 2, -R - 2, R + 2, H + 3, R + 2),
                lambda X, Y, Z: (np.hypot(X, Z) <= R + 1.35) & (np.hypot(X, Z) > R + .35)
                & (np.floor(np.degrees(np.arctan2(Z, X)) / 360 * round(6.28 * R / 3) * 2) % 2 == 0), st.wall)
    for k in range(floors):
        m = ri - 2
        if m >= 1:
            e = min(m, int((ri - 1) * .7))                    # a square of furniture that stays clear of the round stair
            furnish(v, ctx, st, -e, -e, e, e, k * fh, fh, theme, 0)
            for x, z, f in r.shuffled([(m, 0, "west"), (-m, 0, "east"), (0, -m, "south")])[:1]:
                if not v.air(x, k * fh - 1, z):
                    ctx.chest(v, x, k * fh, z, f, theme, loot)
        if r.ch(.4) and not v.air(0, (k + 1) * fh - 1, 0):
            v.set(0, (k + 1) * fh - 2, 0, f"{st.light}[hanging=true]")
    ruin(v, decay, 0, r.i(5, 10))
    overgrow(v, r, st.vines, st.moss)
    return v


def cathedral(ctx, st, nave=13, aisle=7, bays=5, bl=8, spring=13, decay=.3):
    """Vaulted three-aisle church with twin western towers; door faces south. Origin x is the central axis."""
    r = ctx.rng
    decay *= r.wear
    hw = nave // 2 + aisle
    L = bays * bl
    xb = [-hw, -(nave // 2) - 1, nave // 2 + 1, hw]
    zb = [k * bl for k in range(bays + 1)]
    rn = nave // 2 + 1
    top = spring + rn
    v = Vox(r, -hw - 8, -7, -14, hw + 8, 90, L + 14)
    v.box(-hw - 3, -7, -3, hw + 3, -1, L + 3, st.wall)
    v.cyl(0, 0, rn + 2, -7, -1, st.wall)
    ceil = vaulted(v, xb, zb, 0, spring, rn, st.wall, st.floor, full(st.stair), st.pillar, st.trim, 1,
                   rises=[4, rn, 4], pr=1)
    # Lower the aisle roofs so the nave stands proud above them.
    v.box(-hw - 1, spring + 6, -1, -nave // 2 - 1, top + 3, L + 1, AIR)
    v.box(nave // 2 + 3, spring + 6, -1, hw + 1, top + 3, L + 1, AIR)
    body = v.arr[:, :, 1 - v.o[2]:].copy()
    v.dome(0, 0, 0, rn + 1, spring + rn, st.wall, 1.4, AIR)                                       # apse
    v.arr[:, :, 1 - v.o[2]:] = body                    # only the half behind the altar: the nave runs straight into it
    v.box(-rn, 0, 0, rn, spring + rn - 1, 2, AIR, only=lambda a: a == B(st.pillar))
    v.where((-rn - 1, 0, -rn - 2, rn + 1, top, -1), lambda X, Y, Z: (X % 4 == 0) & (Y > 3) & (Y < spring) & (Z < 0), st.glass,
            only=lambda a: ~is_air[a] & (a != 0))
    v.where((-rn, -1, -rn, rn, -1, 0), lambda X, Y, Z: X * X + Z * Z <= rn * rn, st.floor)
    for z in range(0, L + 1, bl):                                                                 # flying buttresses
        for s in (-1, 1):
            e = s * (hw + 2)
            v.box(e, -3, z, s * (hw + 4), spring - 1, z, st.wall)
            v.box(e, spring, z, s * (hw + 3), spring + 3, z, st.trim)
            v.set(s * (hw + 3), spring + 4, z, st.fence)
            for k in range(aisle + 1):
                v.box(s * (hw + 2 - k), spring + 4 + k // 2 + 1, z, s * (hw + 2 - k), spring + 5 + k // 2 + 1, z, st.wall)
    for k in range(bays):                                                                         # lancets
        m = k * bl + bl // 2
        for s in (-1, 1):
            for dz in (-1, 0, 1):
                for y in range(3, spring + (1 if dz == 0 else 0)):
                    for e in (hw + 1,):
                        v.set(s * e, y, m + dz, AIR if r.ch(.35 * min(1, r.wear) + decay) else r.pick([st.glass, st.glass, "red_stained_glass_pane", "blue_stained_glass_pane"]))
                for y in range(spring + 7, top - 1):
                    v.box(s * (nave // 2 + 1), y, m + dz, s * (nave // 2 + 2), y, m + dz, AIR if r.ch(.6) else st.glass)
    # South front: portal, rose window, towers.
    v.box(-hw - 1, 0, L + 1, hw + 1, top + 2, L + 2, st.wall)
    arch(v, "x", -2, 2, L, L + 3, 0, 6, st.wall, 9, st.trim)
    v.box(-4, 0, L + 3, -4, 10, L + 3, st.pillar); v.box(4, 0, L + 3, 4, 10, L + 3, st.pillar)
    ry = spring + 1
    v.where((-6, ry - 5, L + 1, 6, ry + 5, L + 2), lambda X, Y, Z: (X * X + (Y - ry) ** 2 <= 20) & (Z == Z), AIR)
    v.where((-6, ry - 6, L + 1, 6, ry + 6, L + 2),
            lambda X, Y, Z: (X * X + (Y - ry) ** 2 <= 20) & ((X == 0) | (Y == ry) | (abs(X) == abs(Y - ry)) | (X * X + (Y - ry) ** 2 < 3)) & (Z == L + 1), st.trim)
    v.where((-6, ry - 5, L + 1, 6, ry + 5, L + 1), lambda X, Y, Z: (X * X + (Y - ry) ** 2 <= 20) & (Z == Z), st.glass,
            only=lambda a: a == AIR)
    roof_gable(v, -rn - 1, 0, rn + 1, L + 2, top + 2, st, "z")
    v.box(-rn, top + 1, -1, rn, top + 1, L + 2, st.floor)
    tw = 9
    fl = r.i(6, 9)
    for s in (-1, 1):
        t = building(ctx, st, tw, tw, fl if s < 0 else max(5, fl - r.i(0, 3)), 5, "spire", "hall", decay * .8, 4, 6, True, door=False)
        x = -hw - 4 if s < 0 else hw - 4
        v.stamp(t, x - 2, 0, L - 4)
        v.box(s * (hw - 1), 0, L - 3, s * (hw - 1), 2, L - 3, AIR)
        v.box(s * hw - 1, 0, L - 3, s * hw + 1, 2, L - 1, AIR)
    # Furnishings.
    v.box(-3, 0, -4, 3, 0, 2, full(st.slab)); v.box(-1, 1, -2, 1, 1, -2, st.trim)
    for x in (-3, 3): candles(v, x, 1, -2)
    ctx.lectern(v, 0, 1, 0, "south")
    for z in range(bl, L - 6, 3):
        for s in (-1, 1):
            if r.ch(.65):
                v.box(s * 2, 0, z, s * (nave // 2 - 1), 0, z, f"{st.wood}_stairs[facing=south]")
    for k in range(bays):
        if r.ch(.7):
            z = k * bl + bl // 2
            lantern(v, 0, int(ceil(0, z)) + 1, z, r.i(4, 9), st.light)
    for s in (-1, 1):
        ctx.chest(v, s * (rn - 3), 0, -3, "south", "rich", .8)
        for z in (bl, bl * 2):
            sarcophagus(v, ctx, s * (hw - 2), 0, z + bl // 2, "z", st.pillar, st.slab + "_slab")
    ruin(v, decay, 0, 8, 10)
    overgrow(v, r, st.vines, st.moss)
    return v, hw, L, rn


def tree(v, x, y, z, kind="oak", h=None):
    r = v.rng
    h = h or r.i(5, 9)
    leaf = f"{kind}_leaves[persistent=true]"
    for k in range(-1, 2):
        rad = 3 - abs(k) if h > 6 else 2 - (k == 1)
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                for dy in (0, 1):
                    if dx * dx + dz * dz <= rad * rad + 1 and r.ch(.9) and v.air(x + dx, y + h + k * 2 + dy - 1, z + dz):
                        v.set(x + dx, y + h + k * 2 + dy - 1, z + dz, leaf)
    for k in range(h):
        v.set(x, y + k, z, f"{kind}_log")


# -- mazes ------------------------------------------------------------------------

def maze(v, ctx, st, gx, gz, nx, nz, cell, y, theme="crypt", hoards=1, allowed=None, start=(0, 0), h=4):
    """Labyrinth of nx x nz nodes with node (0,0) at (gx, gz); feet level y. Returns node positions and dead ends."""
    r = ctx.rng
    ok = lambda i, j: 0 <= i < nx and 0 <= j < nz and (allowed is None or allowed(gx + i * cell, gz + j * cell))
    seen, stack, edges = {start}, [start], set()
    while stack:
        i, j = stack[-1]
        opts = [(i + a, j + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if ok(i + a, j + b) and (i + a, j + b) not in seen]
        if not opts:
            stack.pop()
            continue
        n = r.pick(opts)
        seen.add(n); stack.append(n)
        edges.add(tuple(sorted(((i, j), n))))
    for i, j in seen:
        for n in ((i + 1, j), (i, j + 1)):
            if n in seen and r.ch(.18):
                edges.add(((i, j), n))
    deg = {n: 0 for n in seen}
    for a, b in edges:
        deg[a] += 1; deg[b] += 1
    P = {n: (gx + n[0] * cell, gz + n[1] * cell) for n in seen}
    mine = theme == "mine"
    ends = [n for n in seen if deg[n] == 1 and n != start]
    far = sorted(ends, key=lambda n: -abs(n[0] - start[0]) - abs(n[1] - start[1]))
    rooms = {}
    for n in seen:
        if n != start:
            if n in far[:hoards]: rooms[n] = "hoard"
            elif deg[n] == 1 or r.ch(.3): rooms[n] = r.pick(["tomb", "ossuary", "shrine", "den", "tomb"] if not mine else ["dig", "store", "den", "dig"])
    lining = st.wall if not mine else None
    # Shells first so that later corridors cut cleanly through them.
    for n, k in rooms.items():
        x, z = P[n]
        q = cell // 2 - 1
        if lining: v.box(x - q, y - 1, z - q, x + q, y + h + 1, z + q, lining)
    for a, b in edges:
        (x0, z0), (x1, z1) = P[a], P[b]
        if lining: v.box(min(x0, x1) - 2, y - 1, min(z0, z1) - 2, max(x0, x1) + 2, y + h, max(z0, z1) + 2, lining,
                         only=lambda a_: a_ > 0)
    for n, k in rooms.items():
        x, z = P[n]
        q = cell // 2 - 2
        v.box(x - q, y, z - q, x + q, y + h, z + q, AIR)
        v.box(x - q, y - 1, z - q, x + q, y - 1, z + q, st.floor if not mine else Mix("gravel cobbled_deepslate*2 deepslate*3"))
    for a, b in edges:
        (x0, z0), (x1, z1) = P[a], P[b]
        x0, x1 = sorted((x0, x1)); z0, z1 = sorted((z0, z1))
        v.box(x0 - 1, y - 1, z0 - 1, x1 + 1, y - 1, z1 + 1, st.floor if not mine else Mix("gravel cobbled_deepslate*2 deepslate*2"))
        v.box(x0 - 1, y, z0 - 1, x1 + 1, y + h - 2, z1 + 1, AIR)
        if x1 > x0: v.box(x0 - 1, y + h - 1, z0, x1 + 1, y + h - 1, z0, AIR)
        else: v.box(x0, y + h - 1, z0 - 1, x0, y + h - 1, z1 + 1, AIR)
    for a, b in edges:
        (x0, z0), (x1, z1) = P[a], P[b]
        ew = x1 != x0
        for t in range(3, cell - 2):
            x, z = (min(x0, x1) + t, z0) if ew else (x0, min(z0, z1) + t)
            sx, sz = (0, 1) if ew else (1, 0)
            if mine:
                if t % 4 == 1:
                    for s in (-1, 1):
                        if r.ch(.85): v.box(x + sx * s, y, z + sz * s, x + sx * s, y + 1, z + sz * s, f"{st.wood}_fence")
                    v.box(x - sx, y + 2, z - sz, x + sx, y + 2, z + sz, f"{st.wood}_planks")
                elif r.ch(.7):
                    v.set(x, y, z, f"rail[shape={'east_west' if ew else 'north_south'}]")
                if r.ch(.12):
                    s = r.pick([-1, 1]) * 2
                    ore = r.wpick({"coal_ore": 4, "deepslate_iron_ore": 5, "deepslate_gold_ore": 3, "deepslate_redstone_ore": 3,
                                   "deepslate_lapis_ore": 2, "deepslate_diamond_ore": 1, "deepslate_emerald_ore": .4})
                    v.set(x + sx * s, y + r.i(0, 2), z + sz * s, ore)
            else:
                for s in (-1, 1):
                    if r.ch(.16):                              # burial niches
                        nx_, nz_ = x + sx * s * 2, z + sz * s * 2
                        if not v.air(nx_, y + 1, nz_) and not v.air(nx_, y, nz_):
                            v.set(nx_, y + 1, nz_, AIR)
                            (skull if r.ch(.5) else candles)(v, nx_, y + 1, nz_)
                    elif r.ch(.05): v.set(x + sx * s, y, z + sz * s, "cobweb")
                    elif r.ch(.03): ctx.pot(v, x + sx * s, y, z + sz * s)
        if r.ch(.12):
            rubble(v, (x0 + x1) // 2, y, (z0 + z1) // 2, 2, st.rubble, 1.4)
            v.box((x0 + x1) // 2 - (1 if not ew else 2), y + 1, (z0 + z1) // 2 - (1 if ew else 2),
                      (x0 + x1) // 2 + (1 if not ew else 2), y + 2, (z0 + z1) // 2 + (1 if ew else 2), AIR)
    q = cell // 2 - 2
    for n, k in rooms.items():
        x, z = P[n]
        if k == "tomb":
            for s in (-1, 1):
                sarcophagus(v, ctx, x + s * max(1, q - 1), y, z, "z", st.pillar, st.slab + "_slab", .4)
            candles(v, x, y, z - q)
        elif k == "ossuary":
            for sx in (-1, 1):
                for sz in (-1, 1):
                    v.box(x + sx * q, y, z + sz * q, x + sx * q, y + r.i(1, h - 1), z + sz * q, BONES)
                    v.box(x + sx * (q - 1), y, z + sz * q, x + sx * (q - 1), y + r.i(0, 1), z + sz * q, BONES)
            for _ in range(3): skull(v, x + r.i(-q + 1, q - 1), y, z + r.i(-q + 1, q - 1))
        elif k == "shrine":
            v.box(x - 1, y, z - q, x + 1, y, z - q, st.trim); candles(v, x - 1, y + 1, z - q); candles(v, x + 1, y + 1, z - q)
            if r.ch(.35): ctx.lectern(v, x, y + 1, z - q, "south")
            ctx.chest(v, x + q, y, z + q, "north", "crypt", .5)
        elif k == "den":
            ctx.spawner(v, x, y, z, theme)
            for s in (-1, 1): ctx.chest(v, x + s * q, y, z + q, "north", theme, .75)
            for _ in range(4): v.set(x + r.i(-q, q), y + r.i(1, h), z + r.i(-q, q), "cobweb", None)
        elif k == "hoard":
            v.box(x - 1, y, z - 1, x + 1, y, z + 1, full(st.stair)); v.box(x, y, z, x, y, z, st.trim)
            ctx.hoard(v, x, y + 1, z, "south")
            for s in (-1, 1):
                candles(v, x + s, y + 1, z + s); v.set(x + s * q, y, z - q, r.pick(["gold_block", "raw_gold_block", "emerald_block"]))
                ctx.chest(v, x + s * q, y, z + q, "north", "rich", .8)
            ctx.spawner(v, x, y + h + 1, z, theme, .5)
        elif k == "dig":
            v.where((x - q, y, z - q, x + q, y + 1, z + q), lambda X, Y, Z: (X - x + Z - z) > q + (Y - y), Mix("gravel*3 cobbled_deepslate*3 deepslate_iron_ore raw_iron_block*.15"))
            ctx.chest(v, x - q, y, z - q, "south", "mine", .5)
        elif k == "store":
            for _ in range(7): v.set(x + r.i(-q, q), y, z + r.i(-q, q), r.pick(["barrel[facing=up]", f"{st.wood}_planks", "coal_block", "barrel[facing=up]"]))
            ctx.chest(v, x, y, z - q, "south", "mine", .7)
        if r.ch(.5) and not v.air(x, y + h + 1, z):
            v.set(x, y + h, z, f"{st.light}[hanging=true]")
    return P, ends


def stairwell(v, cx, cz, y0, y1, r, mat, slab, pitch=7, wall=None, door=None):
    """Lined round shaft with a spiral stair around a central newel.

    With *door* (an angle in turns) the top step arrives exactly there. Returns the stair phase.
    """
    phase = 0 if door is None else ((y1 - y0) % pitch) / pitch - door - .02
    v.cyl(cx, cz, r + 1, y0 - 1, y1 - 1, wall or mat)
    v.cyl(cx, cz, r, y0, y1 + 2, AIR)
    v.cyl(cx, cz, 0, y0, y1 - 1, mat)
    helix(v, cx, cz, 1, r, y0, y1, pitch, mat, slab, "round", phase, 4, 1)
    return phase


def gallery(v, x, z, y, r, mat):
    """A walkway right around a spiral stair of radius *r* where it meets the level y.

    The stair touches a level at one point only, so without this a passage arriving anywhere else would be cut off.
    """
    q = r + 1.4                                     # wide enough to walk round without squeezing past corners
    v.cyl(x, z, q + 1, y - 1, y + 3, mat, r, only=lambda a: ~is_air[a])
    v.cyl(x, z, q, y - 1, y - 1, mat, r)
    v.cyl(x, z, q, y, y + 2, AIR, r)
    return open_well(v, x, z, y, r)


def open_well(v, x, z, y, r=3, reach=(3, 8)):
    """Cut doorways from a stairwell of radius *r* into whatever rooms or passages lie around it."""
    done = 0
    for far in reach:                               # look further out only if nothing is close by
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            hit = next((k for k in range(r + 2, r + far + 1) if any(v.air(x + dx * k + dz * w, y + 1, z + dz * k + dx * w) for w in (-1, 0, 1))), None)
            if hit is None: continue
            for k in range(r + 1, hit + 1):
                for w in (-1, 0, 1): v.box(x + dx * k + dz * w, y, z + dz * k + dx * w, x + dx * k + dz * w, y + 2, z + dz * k + dx * w, AIR)
            done += 1
        if done: break
    return done


def ladder_shaft(v, x, z, y0, y1, wall, hatch="spruce"):
    """Secret ladder: y0 is the lower feet level, y1 the hatch level."""
    v.box(x - 1, y0 + 4, z - 1, x + 1, y1 - 1, z + 1, wall)
    v.box(x, y0, z - 1, x, y0 + 4, z - 1, wall)
    for y in range(y0, y1):
        v.set(x, y, z, "ladder[facing=south]")
    v.set(x, y1, z, f"{hatch}_trapdoor[facing=south,half=bottom,open=false]")
