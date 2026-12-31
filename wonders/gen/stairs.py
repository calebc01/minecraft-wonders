"""Nine ways down. Each goes from a floor at y1 to a floor at y0 and can stand in for any other.

A stair keeps within *q* blocks of its middle (see REACH). Whoever calls it provides a walkable floor round the hole above
and an open hall round the foot below. *ceil* is the height of that hall: walls are only built above it.
"""
import math
from ..blocks import AIR, B, is_air
from ..voxel import helix, landing
from .parts import full

# kind: (half width, may it join two underground levels, weight)
REACH = {"pit": (10, True, 2), "twin": (11, True, 1), "core": (10, True, 2), "spiral": (4, True, 1.5), "square": (8, True, 2), "grand": (9, True, 2),
         "stepwell": (15, False, 2.5), "timber": (4, True, 1.5), "plunge": (5, True, 1.2)}
NAMES = {"pit": "an open shaft", "twin": "twin stairs", "core": "a stair round a great pillar", "spiral": "a spiral stair", "square": "flights round a square well",
         "grand": "a grand stair", "stepwell": "a stepwell", "timber": "a timbered shaft", "plunge": "a plunge pool"}
STEP = {(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}      # going down this way, a stair faces back up it


def _line(v, x, z, q, y0, y1, ceil, wall, square=False):
    """Hollow the shaft and wall it from the ceiling of the hall below up to the floor above."""
    lo = y0 + ceil
    if square:
        v.box(x - q - 1, lo, z - q - 1, x + q + 1, y1 - 1, z + q + 1, wall); v.box(x - q, y0, z - q, x + q, y1 + 3, z + q, AIR)
    else:
        v.cyl(x, z, q + 1.4, lo, y1 - 1, wall); v.cyl(x, z, q, y0, y1 + 3, AIR)


def _flights(v, st, wall, x, z, y0, y1, legs, w):
    """Straight flights of real steps. *legs* is a list of (start x, start z, direction, length, falls?), w the half width."""
    y = y1
    for sx, sz, (dx, dz), n, falls in legs:
        for k in range(n):
            if falls and y > y0: y -= 1; step = True
            else: step = False
            for o in range(-w, w + 1):
                i, j = x + sx + dx * k + dz * o, z + sz + dz * k + dx * o
                v.box(i, y, j, i, y + 4, j, AIR)
                v.set(i, y, j, f"{st.stair}_stairs[facing={STEP[dx, dz]}]") if step else None
                v.box(i, max(y0 - 1, y - 2), j, i, y - 1, j, wall)
    return y


def descend(v, ctx, st, kind, x, z, y0, y1, ceil=8, upper=None):
    """Build one stair. *upper* is the style of the floor above."""
    r, up = ctx.rng, upper or st
    q, leg, wall = REACH[kind][0], y1 - y0, up.wall
    if kind in ("pit", "twin"):
        _line(v, x, z, q, y0, y1, ceil, wall)
        for y in range(y0 + ceil + 3, y1 - 2, 5): v.cyl(x, z, q + 1, y, y, up.trim, q)
        pitch = r.i(17, 19) if kind == "twin" else r.i(14, 17)
        ph = r.f()
        for k in range(1 + (kind == "twin")):
            helix(v, x, z, q - 3, q, y0, y1, pitch, wall if not k else st.wall, up.slab, "round", ph + k * .5, 5, 2, up.fence)
        for k in range(1 + (kind == "twin")): landing(v, x, z, q - 3, q + 1.6, y0, y1, pitch, ph + k * .5, up.floor)
    elif kind == "core":
        _line(v, x, z, q, y0, y1, ceil, wall)
        v.cyl(x, z, 3, y0 - 1, y1 + 5, wall); v.cyl(x, z, 4, y1 + 5, y1 + 5, up.trim); v.cyl(x, z, 2, y1 + 6, y1 + 6, up.trim)
        for y in range(y0 + 5, y1 + 4, 5): v.cyl(x, z, 3, y, y, up.trim, 2)
        pitch, ph = r.i(9, 11), r.f()
        helix(v, x, z, 4, 6, y0, y1, pitch, wall, up.slab, "round", ph, 4, 2)
        landing(v, x, z, 4, 6, y0, y1, pitch, ph, up.floor, .13)
        a = ((leg / pitch) % 1.0 - ph + .05) * 2 * math.pi                    # a bridge from the top step to the rim
        for k in range(8, 2 * q + 4):
            for o in (-1, -.5, 0, .5, 1):
                i, j = x + round(math.cos(a) * k / 2 - math.sin(a) * o), z + round(math.sin(a) * k / 2 + math.cos(a) * o)
                if math.hypot(i - x, j - z) > 3.4: v.set(i, y1 - 1, j, up.floor); v.box(i, y1, j, i, y1 + 3, j, AIR)
    elif kind == "spiral":
        _line(v, x, z, 3, y0, y1, ceil, wall)
        v.cyl(x, z, 0, y0, y1 + 1, up.pillar)
        pitch, ph = r.i(6, 7), r.f()
        helix(v, x, z, 1, 3, y0, y1, pitch, wall, up.slab, "round", ph, 4, 1)
        landing(v, x, z, 1, 3, y0, y1, pitch, ph, up.floor, .16)
    elif kind == "square":
        _line(v, x, z, q, y0, y1, ceil, wall, True)
        e, n = q - 1, 2 * q - 5                                              # corner landings three wide, steps between
        run = [((-e, -e), (1, 0)), ((e, -e), (0, 1)), ((e, e), (-1, 0)), ((-e, e), (0, -1))]
        legs, fall, k = [], leg, 0
        while fall > 0:
            (sx, sz), d = run[k % 4]
            legs.append((sx - d[0], sz - d[1], d, 3, False)); legs.append((sx + 2 * d[0], sz + 2 * d[1], d, n, True))
            fall -= n; k += 1
        _flights(v, up, wall, x, z, y0, y1, legs, 1)
        # Close off the drop at the open sides of the hole and step off at the first corner.
        for (sx, sz), d in run[:k + 1]: pass
        v.box(x - q, y1 - 1, z - q, x - q + 2, y1 - 1, z - q + 2, up.floor); v.box(x - q, y1, z - q, x - q + 2, y1 + 3, z - q + 2, AIR)
    elif kind == "grand":
        _line(v, x, z, q, y0, y1, ceil, wall, True)
        a = (leg + 1) // 2                                                   # down one side, across a landing and back
        for o in range(a):
            y, j = y1 - 1 - o, z - q + 1 + o
            v.box(x - q, y0 - 1, j, x - 2, y - 1, j, wall); v.box(x - q, y, j, x - 2, y, j, f"{up.stair}_stairs[facing=north]")
        ym, zl = y1 - a, z - q + 1 + a
        v.box(x - q, y0 - 1, zl, x + q, ym - 1, z + q, wall); v.box(x - q, ym - 1, zl, x + q, ym - 1, z + q, up.floor)
        v.box(x - q, y1 - 1, z - q, x - 2, y1 - 1, z - q, up.floor)
        for o in range(leg - a):
            y, j = ym - 1 - o, zl - 1 - o
            v.box(x + 2, y0 - 1, j, x + q, y - 1, j, wall); v.box(x + 2, y, j, x + q, y, j, f"{up.stair}_stairs[facing=south]")
        for i in (x - 1, x + 1):
            for o in range(a): v.box(i, y0, z - q + 1 + o, i, (y1 - o) if i < x else max(y0, ym - (zl - (z - q + 1 + o)) + 1), z - q + 1 + o, up.trim)
        for i in (x - q + 1, x + q - 1): v.box(i, ym, z + q, i, ym + 2, z + q, up.pillar); v.set(i, ym + 3, z + q, up.light)
    elif kind == "stepwell":
        # Ledges two wide with triangles of steps against every face, after the wells of Rajasthan.
        h, half = 4, 5
        v.box(x - half - 1, y0 - 1, z - half - 1, x + half + 1, y0 - 1, z + half + 1, up.floor)
        v.box(x - q - 1, y0, z - q - 1, x + q + 1, y1 - 1, z + q + 1, wall)
        v.box(x - half, y0, z - half, x + half, y1 + 3, z + half, AIR)
        y, w = y0, half
        while y < y1:
            t = min(h, y1 - y)
            for s in range(-w, w + 1):                                       # steps up the face at |x| or |z| = w
                k = max(0, t - abs((s + w) % (2 * t + 1) - t)) if w - abs(s) > 1 or True else 0
                for i, j, f in ((s, -w, "e"), (s, w, "e"), (-w, s, "s"), (w, s, "s")):
                    if not k or abs(s) == w: continue
                    rising = (s + w) % (2 * t + 1) <= t
                    face = ("east" if rising else "west") if f == "e" else ("south" if rising else "north")
                    v.box(x + i, y, z + j, x + i, y + k - 1, z + j, wall)
                    if k < t: v.set(x + i, y + k - 1, z + j, f"{up.stair}_stairs[facing={face}]")
            y += t; w += 2
            if y < y1:
                v.box(x - w, y, z - w, x + w, y1 + 3, z + w, AIR)
                v.box(x - w, y - 1, z - w, x + w, y - 1, z + w, up.floor, only=lambda a: ~is_air[a])
        v.box(x - 2, y0 - 1, z - 2, x + 2, y0 - 1, z + 2, "water"); v.box(x - 3, y0 - 2, z - 3, x + 3, y0 - 2, z + 3, up.trim)
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):                    # ways out at the bottom, under the ledges
            for k in range(half - 1, q + 3):
                for o in (-1, 0, 1): v.box(x + dx * k + dz * o, y0, z + dz * k + dx * o, x + dx * k + dz * o, y0 + 2, z + dz * k + dx * o, AIR)
    elif kind == "timber":
        _line(v, x, z, q, y0, y1, ceil, wall, True)
        w = up.wood
        for i in (-q, q):
            for j in (-q, q): v.box(x + i, y0, z + j, x + i, y1 + 1, z + j, f"stripped_{w}_log[axis=y]")
        n = max(1, round(leg / 5)); ys = [y0 + round(leg * k / n) for k in range(n + 1)]
        for k in range(n):
            s = 1 if k % 2 else -1                                           # ladders at alternate ends
            for y in range(ys[k], ys[k + 1]): v.set(x + s * q, y, z, f"ladder[facing={'west' if s > 0 else 'east'}]"); v.set(x + s * (q + 1), y, z, f"stripped_{w}_log[axis=y]")
        for k in range(1, n + 1):
            y, s = ys[k] - 1, 1 if (k - 1) % 2 else -1
            if k < n:
                v.box(x - q, y, z - 2, x + q, y, z + 2, f"{w}_planks")
                v.box(x - q + 2, y, z + 2, x + q - 2, y, z + 2, AIR) if r.ch(.5) else None
                v.set(x + s * q, y, z, f"ladder[facing={'west' if s > 0 else 'east'}]")
                v.set(x - s * (q - 1), y + 1, z + 1, "lantern") if r.ch(.5) else None
        v.box(x - q, y1 - 1, z - q, x + q, y1 - 1, z - 3, f"{w}_planks")
        s = 1 if (n - 1) % 2 else -1
        v.set(x + s * (q + 1), y1 - 1, z, up.floor); v.box(x + s * (q + 1), y1, z, x + s * (q + 1), y1 + 2, z, AIR)
    elif kind == "plunge":
        _line(v, x, z, q, y0, y1, ceil, wall)
        v.cyl(x, z, q + 1, y0 - 6, y0 - 1, st.wall); v.cyl(x, z, q, y0 - 5, y0 - 1, "water"); v.cyl(x, z, q + 1, y0 - 1, y0 - 1, st.trim, q)
        for y in range(y0 - 5, y1): v.set(x + q, y, z, f"ladder[facing=west{',waterlogged=true' if y < y0 else ''}]"); v.set(x + q + 1, y, z, up.trim if y % 4 == 0 else up.pillar)
        for y in range(y0, y1 - 3): v.set(x - q, y, z, "water") if y == y1 - 4 else None
        v.box(x + q + 1, y1, z, x + q + 1, y1 + 2, z, AIR)
    return q
