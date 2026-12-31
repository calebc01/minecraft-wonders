"""What people put up along a road: arches over it, and figures, shrines, stones and tombs beside it."""
import math
import numpy as np
from ..blocks import AIR, is_air
from ..voxel import Vox, overgrow
from ..world import Canvas
from .parts import candles, full, roof_spire
from .pieces import FLOWERS, figure

ARCHES = ("round", "pointed", "gate", "trilithon", "pylons", "roofed", "twin")


def arch_block(kind, st, o, h, along):
    """What an arch has at *o* blocks from the middle of the road, *h* above it. None is open air."""
    if kind == "round":
        if o < 3.4 and h < 5 + math.sqrt(max(0, 12 - o * o)): return None
        if h > 10 or o > 5.6: return st.trim if h == 11 and o < 6.2 and o > 4.4 else None
        return st.trim if h == 10 or o < 4.3 and abs(along) < .6 else st.wall
    if kind == "pointed":
        if o < 3.4 and h < 4 + (3.6 - o) * 1.35: return None
        if h > 6 + (5.8 - o) * 1.35: return None
        return st.trim if h > 4.6 + (5.8 - o) * 1.35 or h == 4 and o > 3.3 else st.wall
    if kind == "gate":
        if abs(along) > (1.3 if h == 9 else .7): return None
        if 3.4 <= o < 4.5 and h < 8: return st.pillar if h else st.trim
        if h == 6 and o < 5.4: return full(st.stair)
        if h == 8 and o < 6.3: return st.trim
        if h == 9: return full(st.roof) if abs(along) < .7 else st.roof + "_slab"
        return st.fence if h == 7 and 1.5 < o < 2.6 else None
    if kind == "trilithon":
        return st.wall if 3.4 <= o < 5.4 and h < 7 or h in (7, 8) and o < 6 else None
    if kind == "pylons":
        if not 3.4 <= o < 5.9: return None
        top = 9 - (abs(o - 4.6) > .8) - (abs(along) > .8)
        return "lantern" if h == top + 1 and abs(o - 4.6) < .5 and abs(along) < .5 else (st.trim if h in (0, top) else st.wall) if h <= top else None
    if kind == "roofed":                                                 # a little house astride the road
        if o < 3.4 and h < 5: return None
        if h <= 5: return (st.pillar if o < 4.4 else None) if h < 5 else st.wood + "_planks" if o < 4.6 else None
        return full(st.roof) if h <= 9 and o < 5.8 - (h - 6) * 1.4 else None
    if o < 3.4 and h < 4 + math.sqrt(max(0, 12 - o * o)): return None      # twin: an arch with an arcade above it
    if h in (9, 10) and o < 4.4 and int(o + .5) % 2 == 0: return None
    return (st.trim if h in (8, 11) else st.wall) if h < 12 and o < 5.6 else None


def aside(ctx, st, kind):
    """Something small beside the road, facing south, on a 5 x 5 plot."""
    r = ctx.rng
    v = Vox(r, -2, -4, -2, 2, 14, 2)
    if kind == "figure":
        v.box(-1, -4, -1, 1, 0, 1, st.wall); v.box(-1, 1, -1, 1, 1, 1, st.trim)
        figure(v, 0, 2, 0, st.pillar, r.pick(["polished_andesite", "smooth_stone", "polished_diorite"]), st.trim, r.i(0, 3))
    elif kind == "stone":
        v.box(-1, -4, -1, 1, 0, 1, st.wall); h = r.i(3, 6); v.box(0, 1, 0, 0, h, 0, st.pillar); v.set(0, h, 0, st.trim); v.set(0, h + 1, 0, st.slab + "_slab")
    elif kind == "shrine":
        v.box(-1, -4, -1, 1, 0, 1, st.wall); v.box(-1, 1, -1, 1, 3, 0, st.wall); v.box(0, 1, 0, 0, 2, 0, AIR); roof_spire(v, -1, -1, 1, 0, 3, st, 1)
        candles(v, 0, 1, 0); v.set(-1, 1, 1, "flower_pot"); v.set(1, 1, 1, "potted_poppy")
    elif kind == "column":
        v.box(-1, -4, -1, 1, 0, 1, st.trim); h = r.i(5, 7); v.box(0, 1, 0, 0, h, 0, st.pillar); v.box(-1, h + 1, -1, 1, h + 1, 1, full(st.slab))
    elif kind == "bench":
        v.box(-2, -4, -1, 2, -1, 1, st.wall); v.box(-1, 0, 0, 1, 0, 0, f"{st.stair}_stairs[facing=north]"); v.set(-2, 0, 0, st.trim); v.set(2, 0, 0, st.trim); v.set(2, 1, 0, "lantern")
    elif kind == "tomb":
        v.box(-1, -4, -2, 1, 0, 2, st.wall); v.box(0, 1, -1, 0, 1, 1, st.trim); v.box(0, 2, -1, 0, 2, 1, st.slab + "_slab"); v.set(0, 2, -1, st.fence)
        for x in (-1, 1): v.set(x, 1, 1, "lantern" if r.ch(.5) else "candle[candles=2]")
    elif kind == "well":
        v.box(-1, -4, -1, 1, -1, 1, st.wall); v.shell(-1, 0, -1, 1, 0, 1, st.wall); v.box(0, -3, 0, 0, -1, 0, "water"); v.set(0, 0, 0, AIR)
        for s in (-1, 1): v.box(s, 1, 0, s, 2, 0, st.wood + "_fence")
        v.box(-1, 3, -1, 1, 3, 1, st.wood + "_slab")
    elif kind == "cart":                                                 # it lost a wheel, and nobody came back for it
        w = st.wood
        v.box(-1, 1, -1, 1, 1, 1, w + "_slab[type=bottom]"); v.box(-1, 0, 0, 1, 0, 0, w + "_log[axis=x]")
        for x, z in ((-2, 0), (2, 0)):
            if x < 0 or r.ch(.5): v.set(x, 0, z, w + "_trapdoor[facing=%s,open=true]" % ("east" if x > 0 else "west"))
        v.set(0, 1, 2, w + "_fence"); v.set(0, 0, 2, w + "_fence"); v.set(0, 1, -1, "hay_block"); v.set(-1, 1, -1, "barrel[facing=up]" if r.ch(.5) else "hay_block")
    elif kind == "grave":
        for x in r.shuffled((-2, 0, 2))[:r.i(1, 3)]:
            v.set(x, 0, -1, r.pick(["mossy_cobblestone_wall", "cobblestone_wall", st.fence, "stone_bricks"])); v.box(x, -1, 0, x, -1, 1, "coarse_dirt")
            if r.ch(.5): v.set(x, -1, 0, "podzol"); v.set(x, 0, 0, r.pick(FLOWERS))
    overgrow(v, r, st.vines, st.moss)
    return v


SIDE = {"figure": 2, "stone": 2, "shrine": 1.6, "column": 1.2, "bench": 1, "tomb": 1, "well": .5, "cart": .7, "grave": 1}


def line(world, ctx, st, road, P, T, L, plain, care, way):
    """Dress one road. *plain*: where it runs on open ground, no bridge or tunnel. Returns counts."""
    r, N = ctx.rng, len(P)
    likes = r.shuffled(ARCHES)[:2]                                         # each road was the work of a few hands
    sides = r.shuffled(SIDE)[:5]
    out, changed = dict(arches=0, wayside=0, arches_at=[]), 0
    todo, i = [], r.i(26, 70)
    next_arch = i + r.i(0, 60)
    while i < N - 20:
        if i >= next_arch: todo.append((i, "arch")); next_arch = i + r.i(90, 190)
        else: todo.append((i, "side"))
        i += r.i(22, 48)
    for end, s in ((0, road["a"]), (1, road["b"])):                        # the last stretch before a gate is lined on both sides
        if s is None or s.kind not in ("city", "ruins", "castle", "carved", "pyramid") or not r.ch(.6): continue
        k = r.pick(["column", "column", "figure", "stone"])
        m = road["stub"][end] + 8
        for j in range(m, min(m + 56, N // 2), 8): todo += [(N - 1 - j if end else j, (k, side)) for side in (-1, 1)]
    tries, done = [(i + d, what, n) for n, (i, what) in enumerate(todo) for d in ((0,) if isinstance(what, tuple) else (0, 4, 8, 12, 16, 20))], set()
    for i, what, n in tries:                                                # if a spot will not do, the next few along might
        if n in done or i < 6 or i > N - 7 or not plain[i - 4:i + 5].all() or np.ptp(L[i - 4:i + 5]) > 1.6: continue
        x, z, y = float(P[i, 0]), float(P[i, 1]), math.floor(L[i] + .02)
        tx, tz = T[i]
        r.wear = .1 if care[i] > .6 else .55 if care[i] > .3 else 1.0
        try: c = Canvas(world, r, int(x) - 11, int(z) - 11, int(x) + 11, int(z) + 11)
        except Exception: continue
        g = c.ground()
        at = lambda a, b: int(g[int(a) - c.o[0], int(b) - c.o[2]])
        if what == "arch":
            if any(abs(at(round(x - tz * o), round(z + tx * o)) - y) > 3 for o in (-5, -4, 4, 5)): continue
            kind = r.pick(likes)
            gone = r.wear > .5 and r.ch(.5 * r.wear)                        # the span has come down
            lost = r.f(0, .16) * (r.wear - .1)
            for a in range(int(x) - 8, int(x) + 9):
                for b in range(int(z) - 8, int(z) + 9):
                    along, o = (a - x) * tx + (b - z) * tz, abs((b - z) * tx - (a - x) * tz)
                    if abs(along) > 1.35 or o > 6.4: continue
                    if o >= 3.4 and arch_block(kind, st, o, 0, along) is not None: c.box(a, min(at(a, b), y) - 2, b, a, y, b, st.wall)
                    fell = 0
                    for h in range(13):
                        m = arch_block(kind, st, o, h, along)
                        if m is None:
                            if o < 3.4 and h < 4 and not c.air(a, y + 1 + h, b) and h > 1: c.set(a, y + 1 + h, b, AIR)
                            continue
                        if gone and (o < 3.2 or h > 8 - (o - 3.4)) or h > 2 and r.ch(lost): fell += 1; continue
                        c.set(a, y + 1 + h, b, m)
                    if fell and gone and 1.3 < o < 5 and r.ch(.5) and c.air(a, y + 1, b): c.set(a, y + 1, b, st.rubble if r.ch(.6) else st.slab + "_slab")
            settle(c, int(x), y, int(z))
            overgrow(c, r, st.vines * 1.5, st.moss, (int(x) - 7, y + 3, int(z) - 7, int(x) + 7, y + 13, int(z) + 7))
            out["arches"] += 1; out["arches_at"].append([int(x), y, int(z)]); done.add(n)
        else:
            kind, side = what if isinstance(what, tuple) else (r.pick(sides), r.pick([-1, 1]))
            a, b = int(round(x - tz * 7 * side)), int(round(z + tx * 7 * side))
            q = g[a - 2 - c.o[0]:a + 3 - c.o[0], b - 2 - c.o[2]:b + 3 - c.o[2]]
            if q.shape != (5, 5) or np.ptp(q) > 2 or abs(int(np.median(q)) - y) > 3 or way.query((a, b))[0] < 5.6: continue
            G = int(np.median(q)) + 1
            if not all(c.air(a + dx, G + 1, b + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)) or c.get(a, G, b) and not c.air(a, G, b): continue
            fx, fz = tz * side, -tx * side                                   # looking back at the road
            rot = (3 if fx > 0 else 1) if abs(fx) > abs(fz) else (0 if fz > 0 else 2)
            v = aside(ctx, st, kind)
            if r.wear > .5 and kind in ("figure", "stone", "column", "shrine") and r.ch(.4 * r.wear):   # snapped off
                cut = r.i(2, 5); v.box(-2, cut, -2, 2, 14, 2, 0); v.be = {k: e for k, e in v.be.items() if k[1] < cut}
                if r.ch(.7): c.set(a + 2, at(a + 2, b) + 1, b, st.pillar)
            c.stamp(v, a - 2, G, b - 2, rot)
            out["wayside"] += 1; done.add(n)
        changed += c.commit()
    return changed, out


def settle(c, x, y, z):
    """Drop whatever part of an arch no longer touches the rest."""
    from scipy import ndimage as ndi
    q = c.view(x - 8, y - 1, z - 8, x + 8, y + 15, z + 8)
    a = q[0]
    lab, n = ndi.label(~is_air[a])
    held = np.zeros(n + 1, bool); held[np.unique(lab[:, :2])] = True; held[0] = True
    was = c.orig[tuple(slice(int(k.min()) - o, int(k.max()) - o + 1) for k, o in zip(q[1:], c.o))]
    a[~held[lab] & (a != was)] = AIR
