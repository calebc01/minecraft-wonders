"""Old roads between great places: gently graded, cut into hillsides, carried over gaps, and long out of repair."""
import math
import os
import textwrap
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from ..blocks import AIR, STATES, is_air, is_fluid, is_ground
from ..styles import surface_style, STONE
from ..voxel import Mix
from ..world import Canvas
from .. import lore, nbt
from . import approach, wayside

WILD = Mix("grass_block*5 coarse_dirt*2 podzol moss_block*.8")
GRADE = .22                                # steepest climb, blocks per block
HALF, EDGE = 2.45, 3.45                    # half width of the paving, and of the road with its walls
SPAN = 11
SIGNS = {f"{w}_wall_sign" for w in "oak spruce birch jungle acacia dark_oak mangrove cherry pale_oak".split()}
WOODS = ("forest", "jungle", "taiga", "grove", "swamp", "cherry", "pale")


def runs(mask, least):
    """Label runs of True, dropping those shorter than *least*."""
    lab, n = ndi.label(mask)
    for k in range(1, n + 1):
        if (lab == k).sum() < least: lab[lab == k] = 0
    return ndi.label(lab > 0)[0]


def wander(r, n, soft):
    """A smooth random line between 0 and 1."""
    v = ndi.gaussian_filter1d(r.g.normal(size=n + 80), soft)[40:-40]
    return (v - v.min()) / max(1e-6, np.ptp(v))


CARE = {"villagers": 1.0, "illagers": .5}                             # how well each keeps a road; ruins keep nothing


def levels(world, P, stub, gates, sites=(None, None)):
    """Final road level at every step: the surveyed one, tied into what was really built at each end.

    Also says how many steps to leave out at each end. Near a place the road runs over whatever ground the builders left. Where that
    ground jumps away from it, or goes under water, the road stops, and approach.finish carries it on from there.
    """
    n, L, leave = len(P), P[:, 2].copy(), [0, 0]
    for end in sorted((0, 1), key=lambda e: not gates[e]):
        L = L[::-1] if end else L
        Q = P[::-1] if end else P
        if gates[end]:
            L[0] = gates[end][2]
            for i in range(1, n):                                  # ease away from the gate at a walkable slope
                L[i] = np.clip(L[i], L[i - 1] - GRADE, L[i - 1] + GRADE)
        elif stub[end]:
            k = min(stub[end] + 3, n // 3)
            x, z = Q[:k + 1, 0], Q[:k + 1, 1]
            c = Canvas(world, None, int(x.min()) - 2, int(z.min()) - 2, int(x.max()) + 2, int(z.max()) + 2)
            g, wet = c.ground(), is_fluid[c.arr]
            i4, j4 = x.astype(int) - c.o[0], z.astype(int) - c.o[2]
            G = ndi.median_filter(g[i4, j4].astype(float), 5, mode="nearest")
            for i in range(k, -1, -1):
                a, b = i4[i], j4[i]
                L[i] = np.clip(G[i], L[i + 1] - GRADE, L[i + 1] + GRADE) if i < n - 1 else G[i]
                rim = g[a - 1:a + 2, b - 1:b + 2]
                if np.abs(rim - math.floor(L[i] + .02)).max() > 2 or wet[a, int(g[a, b]) + 1 - c.o[1]:, b].any():
                    leave[end] = i + 1; L[:i + 1] = L[i + 1] if i < n - 1 else L[i]
                    break
            way_in = getattr(sites[end], "entrance", None)
            if way_in and leave[end]:                              # leave for the gate where the climb is easiest, and not from the bottom of a gorge
                m = np.arange(leave[end], min(leave[end] + 70, n // 3))
                if len(m):
                    cost = np.hypot(Q[m, 0] - way_in[0], Q[m, 1] - way_in[2]) + 2 * np.abs(L[m] - way_in[1] + 1)
                    if cost[0] - cost.min() > 15: leave[end] = int(m[np.argmin(cost)])
        L = L[::-1] if end else L
    return L, leave


def build(world, ctx, road):
    r = ctx.rng
    P, biome, stub = road["path"], road["biome"], list(road["stub"])
    gates = [getattr(s, "gate", None) for s in (road["a"], road["b"])]
    for end, gt in enumerate(gates):                                # run on to the very gate of a castle or tower
        if not gt: continue
        q = P[-1 if end else 0]
        m = int(math.dist(gt[:2], q[:2]))
        t = np.linspace(0, 1, m + 1)[:-1, None]
        add = np.array(gt, float) * (1 - t) + q * t
        P = np.vstack([P, add[::-1]] if end else [add, P])
        stub[end] = 0
    st = surface_style(r, biome(int(P[len(P) // 2, 0]), int(P[len(P) // 2, 1]))) if r.ch(.5) else STONE()
    N = len(P)
    L, leave = levels(world, P, stub, gates, (road["a"], road["b"]))
    real = (np.arange(N) >= leave[0]) & (np.arange(N) < N - leave[1])
    T = np.gradient(P[:, :2], axis=0)
    T /= np.maximum(1e-6, np.hypot(T[:, 0], T[:, 1]))[:, None]
    i4, j4 = P[:, 0] / 4 - world.c0[0] * 4 - .5, P[:, 1] / 4 - world.c0[1] * 4 - .5
    land = ndi.map_coordinates(world.h4.astype(float), [i4, j4], order=1, mode="nearest")
    water = world.w4[np.clip(np.round(i4).astype(int), 0, world.w4.shape[0] - 1), np.clip(np.round(j4).astype(int), 0, world.w4.shape[1] - 1)]
    inner = np.ones(N, bool); inner[:stub[0] + 3] = False; inner[N - stub[1] - 3:] = False
    water = ndi.binary_dilation(water, iterations=3) & inner
    high = ndi.binary_closing(np.pad((L - land > 6) & inner, 12), iterations=5)[12:-12]
    lab = runs(water | high, 6)
    tun = runs((land - L > 9) & inner & (lab == 0), 9)
    lost = wander(r, N, 14) * .75
    woods = np.array([any(k in biome(int(x), int(z)) for k in WOODS) for x, z in P[::8, :2]])
    lost = ndi.gaussian_filter1d(lost + np.repeat(woods, 8)[:N] * .33, 6)      # 1 and above: nature has it back
    bite = [wander(r, N, 5) for _ in range(2)]                     # where the walls on each side have given way
    # Whoever lives at an end keeps up the road near it. Villagers mend everything; illagers do the least they can.
    keep = [upkeep(s) for s in (road["a"], road["b"] or road["a"])]
    care = np.interp(np.linspace(0, 1, N), [0, .3, .7, 1], [keep[0], keep[0], keep[1], keep[1]])
    new = bool(os.environ.get("WONDERS_UNWORN"))                     # for tools/joined.py: the road as it was first laid, so that any gap is a mistake
    if new: care, lost, bite = np.ones(N), np.full(N, -1.), [np.full(N, -1.)] * 2
    road["care"] = care, P[:, :2]
    forks = np.array([(f["x"], f["z"]) for f in road.get("forks", [])]).reshape(-1, 2)
    fork = np.full(N, 1e9) if not len(forks) else np.hypot(P[:, None, 0] - forks[:, 0], P[:, None, 1] - forks[:, 1]).min(1)      # blocks to the nearest parting of the ways
    lost, bite = lost * (1 - .9 * care), [b * (1 - .5 * care) for b in bite]
    fallen, bridges = {}, []
    for k in range(1, lab.max() + 1):
        q = np.nonzero(lab == k)[0]
        bays, wet = max(1, len(q) // SPAN), bool(water[q].any())
        m = q[len(q) // 2]
        bridges.append(dict(x=int(P[m, 0]), y=int(L[m]), z=int(P[m, 1]), length=int(len(q)), height=int((L[q] - land[q]).max()), water=wet))
        for b in range(bays):
            if new: continue
            kept = care[q[min(len(q) - 1, b * SPAN + SPAN // 2)]]
            if r.ch(1.5 * kept): continue                             # a bridge in use is a bridge in repair
            if wet and bays > 1 and r.ch(.3): fallen[k, b] = (r.f(.5, 1), 0)
            elif not wet and r.ch(.3): fallen[k, b] = (r.f(.5, .9), 0 if r.ch(.25) else r.pick([-1, 1]))    # high up, mostly only one side has gone
        if wet and len(q) > 8 and not any(f[0] == k for f in fallen) and care[m] < .5 and not new: fallen[k, r.i(0, bays - 1)] = (r.f(.3, .6), 0)
    first = {k: int(np.argmax(lab == k)) for k in range(1, lab.max() + 1)}
    size = np.bincount(lab)
    way = cKDTree(P[:, :2])
    changed = camps = 0
    stats = dict(cut=0, bank=0, wall=0)
    for s0 in range(0, N, 64):
        s1 = min(N, s0 + 64)
        x0, z0 = P[s0:s1, :2].min(0).astype(int) - 13
        x1, z1 = P[s0:s1, :2].max(0).astype(int) + 13
        try: c = Canvas(world, r, x0, z0, x1, z1)
        except Exception: continue                                    # the path brushes land that does not exist yet
        g = c.ground()
        ox, oz = c.o[0], c.o[2]
        # Every column belongs to the nearest point of the whole road, so neighbouring bends never cut into each other.
        X, Z = np.meshgrid(np.arange(g.shape[0]) + ox, np.arange(g.shape[1]) + oz, indexing="ij")
        D, I = way.query(np.stack([X, Z], -1).reshape(-1, 2), distance_upper_bound=9.5)
        D, I = D.reshape(g.shape), I.reshape(g.shape)
        own = (I >= s0) & (I < s1)
        J = np.minimum(I, N - 1)
        rx, rz = X - P[J, 0], Z - P[J, 1]
        S = np.where(T[J, 0] * rz - T[J, 1] * rx >= 0, 1, -1)
        along = rx * T[J, 0] + rz * T[J, 1]
        own &= ~((J == 0) & (along < -.6)) & ~((J == N - 1) & (along > .6))
        own &= real[J]
        lv = np.floor(L + .02).astype(int)[J]
        works = np.abs(g - lv) > 1
        c.clear_plants(own & (((D < HALF + .3) & (lost[J] < .72)) | ((D < EDGE + .6) & (works | (lab[J] > 0)))) & (tun[J] == 0), g)
        depth = {}                                                    # how far the ground lies below each edge of the road
        for i in range(s0, s1):
            for s in (-1, 1):
                x, z = int(round(P[i, 0] - T[i, 1] * 3 * s)), int(round(P[i, 1] + T[i, 0] * 3 * s))
                depth[i, s] = math.floor(L[i] + .02) - int(g[x - ox, z - oz])
        for a, b in np.argwhere(own):
            x, z, i, o, s = int(a) + ox, int(b) + oz, int(I[a, b]), float(D[a, b]), int(S[a, b])
            y, half, G = int(lv[a, b]), L[i] - math.floor(L[i] + .02) >= .5, int(g[a, b])
            if not inner[i] and not (gates[0] and i < N // 2) and not (gates[1] and i > N // 2):
                if o < HALF and abs(G - y) < 3: pave(c, r, st, x, z, o, y, lost[i], G, False, care[i])
            elif tun[i]: tunnel(c, r, st, x, z, o, y, G, i, tun)
            elif lab[i] and G < y - 1:
                if o < EDGE: deck(c, ctx, st, x, z, o, s, y, i - first[lab[i]], int(size[lab[i]]), fallen, lab[i], G, half, care[i])
            elif o < HALF: pave(c, r, st, x, z, o, y, lost[i], G, half, care[i])
            else: verge(c, r, st, x, z, o, y, i, G, depth[i, s], bite[s > 0][i], stats, fork[i] < 8)
        for i in range(s0, s1):
            if lab[i] or tun[i] or not inner[i] or fork[i] < 14: continue
            side = 1 if (i // 34) % 2 else -1
            x, z = int(round(P[i, 0] - T[i, 1] * 5 * side)), int(round(P[i, 1] + T[i, 0] * 5 * side))
            if not c.inside(x + 3, 0, z + 3) or not c.inside(x - 3, 0, z - 3) or not own[x - ox, z - oz]: continue
            y = int(g[x - ox, z - oz]) + 1
            if abs(y - 1 - L[i]) > 1.5 or not c.air(x, y, z) or c.air(x, y - 1, z): continue
            if i % 34 == 17: waymark(c, ctx, st, x, y, z, care[i])
            elif i % 230 == 120: camps += camp(c, ctx, st, x, y, z, g, care[i] > .6)
            elif lost[i] > .8 and r.ch(.05): thicket(c, r, int(P[i, 0]), int(P[i, 1]), int(L[i]) + 1, g, biome(x, z))
        changed += c.commit()
    n, dressed = wayside.line(world, ctx, st, road, P, T, L, inner & (lab == 0) & (tun == 0) & (fork > 12), care, way)
    changed += n
    if road["b"] is None: changed += trailhead(world, ctx, st, P[-1], T[-1])
    if isinstance(road["a"].__dict__.get("lane_of"), dict): changed += signpost(world, ctx, st, road, care[0])
    n, ways_in = approach.finish(world, ctx, st, road, P, L, gates, care, leave)
    road["path"] = np.column_stack([P[:, :2], L])[real]                       # as built
    return changed + n, dict(arrivals=ways_in, length=N, climb=int(np.ptp(L)), bridges=bridges, tunnels=int(tun.max()), shelters=camps, **dressed)


def soft(c, x, y, z):
    i = c.get(x, y, z)
    return bool(is_ground[i]) or bool(is_air[i]) or bool(is_fluid[i])


def turf(c, x, g, z):
    """What fresh earth here should be topped with."""
    was = STATES[int(c.orig[x - c.o[0], g - c.o[1], z - c.o[2]])][0]
    if was in ("grass_block", "podzol", "dirt", "coarse_dirt", "moss_block"): return WILD
    return was if was in ("sand", "red_sand", "snow_block", "terracotta", "stone", "calcite", "gravel") else "coarse_dirt"


def pave(c, r, st, x, z, o, y, lost, g, half, care):
    """One column of the roadway: bring the ground to its level, then lay what is left of the paving."""
    r.wear = .1 if care > .6 else 1.0                              # sound stone where someone sees to it
    for k in range(g + 1, y):
        if soft(c, x, k, z): c.set(x, k, z, "dirt" if y - g < 5 else st.wall)
    for k in (y - 1, y - 2):                                         # never pave over a hollow
        if c.air(x, k, z) or is_fluid[c.get(x, k, z)]: c.set(x, k, z, st.wall)
    for k in range(y + 1, max(g, y + 3) + 1):
        if soft(c, x, k, z): c.set(x, k, z, AIR)
    if not soft(c, x, y, z): return
    p = 1.05 - lost - (.3 * (1 - care) if o > 1.6 else 0)                        # chance that a paving stone is still there
    if r.ch(p):
        c.set(x, y, z, st.road)
        if half or r.ch(.02 * (1 - care)): c.set(x, y + 1, z, st.slab + "_slab")
        elif r.ch((.03 + .1 * lost) * (1 - care)) and st.moss: c.set(x, y + 1, z, "moss_carpet")
    elif g != y or r.ch(.35):
        c.set(x, y, z, turf(c, x, g, z))
        if STATES[c.get(x, y, z)][0] in ("grass_block", "podzol", "moss_block") and r.ch(.3 + .4 * lost):
            c.set(x, y + 1, z, r.wpick({"short_grass": 6, "fern": 3, "azure_bluet": .5, "oxeye_daisy": .5}))


def verge(c, r, st, x, z, o, y, i, g, drop, bite, stats, fork=False):
    """Beside the paving: retaining walls above and below, or an earth bank where the lift is small."""
    ruined = bite > .74 or fork
    if o < EDGE:
        if fork and y < g < y + 6:                                   # another road leaves here: no wall, just the bank trodden down
            for k in range(y + 1, g + 1):
                if soft(c, x, k, z): c.set(x, k, z, AIR)
            if soft(c, x, y, z): c.set(x, y, z, turf(c, x, g, z))
            return
        if g >= y + 3:                                               # cut into the hill, and held back
            stats["cut"] += 1
            top = min(g, y + 14)
            if ruined:                                               # the slope has come down over the road's edge
                if r.ch(.6): c.box(x, y + 1, z, x, min(top, y + r.i(1, 2)), z, st.rubble)
                return
            for k in range(y - 1, top + 1):
                if soft(c, x, k, z): c.set(x, k, z, st.trim if i % 9 == 0 and k == top else st.wall)
        elif y - g > 3:                                              # built out over the slope
            stats["wall"] += 1
            for k in range(g - 2, y + 1):
                if soft(c, x, k, z): c.set(x, k, z, full_stair(st) if k == y else st.wall)
            if not ruined: c.set(x, y + 1, z, st.trim if i % 9 == 0 else st.fence)
            if i % 36 == 0 and not ruined: c.set(x, y + 2, z, "lantern")
        elif g < y:
            stats["bank"] += 1
            for k in range(g + 1, y): c.set(x, k, z, "dirt")
            c.set(x, y, z, turf(c, x, g, z))
        elif g == y and r.ch(.3): c.set(x, y, z, st.trim)
    elif drop > 3:
        if o < EDGE + 1 and i % 9 < 2 and y - g > 4:                  # buttresses
            for k in range(g - 2, y - 1):
                if soft(c, x, k, z): c.set(x, k, z, st.wall)
    elif g < (top := y - math.ceil((o - EDGE) / 1.6)) and drop > 0 and y - g < 7:
        for k in range(g + 1, top): c.set(x, k, z, "dirt")
        c.set(x, top, z, turf(c, x, g, z))


def tunnel(c, r, st, x, z, o, y, g, i, tun):
    """A lined passage, with a dressed arch at each mouth."""
    mouth = tun[max(0, i - 2)] != tun[i] or tun[min(len(tun) - 1, i + 2)] != tun[i]
    if o >= (6 if mouth else EDGE + .5): return
    top = y + (6 if o < 1.3 else 5)
    if o < HALF:
        for k in range(y + 1, top):
            if soft(c, x, k, z): c.set(x, k, z, AIR)
        for k in (y - 1, y): c.set(x, k, z, st.wall if k < y else st.road)
        lo = top
    else: lo = y - 1
    for k in range(lo, min(g, y + 9 if mouth else y + 7) + 1):
        if soft(c, x, k, z): c.set(x, k, z, st.trim if mouth and k == y + 9 else st.wall)
    if o < .6 and i % 13 == 0: c.set(x, top - 1, z, r.pick(["lantern[hanging=true]", "cobweb", "iron_chain[axis=y]"]))


def deck(c, ctx, st, x, z, o, s, y, q, n, fallen, k, bed, half, care):
    """One column of a bridge or viaduct: paving, parapet, the arch below, and a pier at the end of each bay."""
    r = ctx.rng
    r.wear = .1 if care > .6 else 1.0
    bay, u = min(q // SPAN, max(0, n // SPAN - 1)), q % SPAN
    pier = u in (0, 1) or q >= n - 2
    if pier: c.box(x, bed - 2, z, x, y - 1, z, st.wall)
    t = (u - (SPAN + 1) / 2) / (SPAN / 2)
    gone, side = fallen.get((k, bay), (0, 0))
    if gone and not pier and abs(t) < gone * (1 + .25 * math.sin(x * 2.1 + z * 3.3)) and (not side or (s == side and o > .8)):
        if r.ch(.35) and bed < y - 3: c.set(x, bed + 1, z, st.rubble)       # it lies on the bottom
        return
    c.box(x, y + 1, z, x, y + 4, z, AIR, only=lambda a: ~is_fluid[a])
    if not pier: c.box(x, max(bed + 1, y - 1 - int(min(6, max(3.2, (y - bed) * .4)) * t * t)), z, x, y - 1, z, st.wall)
    edge = o >= HALF
    c.set(x, y, z, st.road if not edge else st.trim if u == 0 else full_stair(st))
    if edge:
        if r.ch(.78 + .3 * care): c.set(x, y + 1, z, st.fence if u else st.trim)
        if u == 0 and r.ch(.3 + .6 * care): c.set(x, y + 1, z, st.trim); c.set(x, y + 2, z, "lantern")
    elif half and r.ch(.9): c.set(x, y + 1, z, st.slab + "_slab")


def full_stair(st):
    from .parts import full
    return full(st.stair)


def upkeep(s):
    """How well the road is kept at one end: as well as whoever lives there keeps it, or as well as the road it leaves."""
    if s.kind == "fork":
        care, P = s.lane_of["care"]
        return float(care[np.argmin(np.hypot(P[:, 0] - s.x, P[:, 1] - s.z))])
    s = getattr(s, "leads", s)
    return CARE.get("villagers" if getattr(s, "mystery", False) else getattr(s, "folk", None), 0)


NO_NAME = ["Not this way", "Turn back", "Nobody believes me", "Go and see", "It is still there", "You will not like it", "Bring a friend", "I only went once", "Worth the walk",
           "Do not tell them", "We don't know either", "Look twice", "Keep your hat on", "Mother said no", "It was not here before", "Ask no one"]


def signpost(world, ctx, st, lane, care):
    """A post where two roads part, with a board for each place they go, as far as the boards have lasted."""
    r, q, to = ctx.rng, lane["a"].lane_of, lane["b"]
    f = next(f for f in q["forks"] if f["to"] is to)
    (tx, tz), side = f["t"], f["side"]
    try: c = Canvas(world, r, int(f["x"]) - 17, int(f["z"]) - 17, int(f["x"]) + 17, int(f["z"]) + 17)
    except Exception: return 0
    g = c.ground()
    for along, off in ((6, 6), (-6, 6), (0, -6), (7, 7), (-7, 7), (4, -6), (-4, -6), (8, 6), (-8, 6), (6, 8), (-6, 8), (8, -6), (-8, -6), (0, -8), (5, -8), (-5, -8), (9, 9), (-9, 9)):       # in the corner of the fork, or across from it
        x, z = round(f["x"] + tx * along - tz * off * side), round(f["z"] + tz * along + tx * off * side)
        y = int(g[x - c.o[0], z - c.o[2]]) + 1
        if c.air(x, y - 1, z) or is_fluid[c.get(x, y - 1, z)] or not all(c.air(x + a, y + k, z + b) or soft(c, x + a, y + k, z + b) and not c.air(x + a, y - 1, z + b) for k in range(1, 4) for a in (-1, 0, 1) for b in (-1, 0, 1)): continue
        break
    else: return 0
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for k in range(5):
                if not c.air(x + a, y + k, z + b) and (k or not a and not b): c.set(x + a, y + k, z + b, AIR)
    wood = st.wood if f"{st.wood}_wall_sign" in SIGNS else "oak"
    places = [(s, s) for s in (getattr(to, "leads", to), q["a"], q["b"]) if s is not None and s.kind != "fork"]
    c.box(x, y - 2, z, x, y, z, st.wall)
    c.box(x, y + 1, z, x, y + 3, z, f"stripped_{wood}_log")
    c.set(x, y + 4, z, "lantern" if r.ch(.25 + .75 * care) else f"{wood}_slab[type=bottom]")
    faces = sorted(((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north")), key=lambda d: (x + d[0] - f["x"]) ** 2 + (z + d[1] - f["z"]) ** 2)
    n = 0
    for k, (s, _) in enumerate(places[:3]):
        if k and r.ch(.35 * (1 - care)): continue                     # this board has dropped off
        dx, dz, way = faces[0]
        here = Spot(x, z)
        name = r.pick(NO_NAME) if s.kind == "marvel" else s.name[:1].upper() + s.name[1:]
        far = int(round(math.hypot(s.x - x, s.z - z), -1))
        rows = (textwrap.wrap(name, 15)[:3] + [lore.bearing(here, s), f"{far} paces"])[:4]
        rub = .16 * (1 - care)
        rows = ["".join("." if ch.isalpha() and r.ch(rub) else ch for ch in t) for t in rows]
        rows = [""] * (len(rows) < 4 and len(rows) < 3) + rows
        rows += [""] * (4 - len(rows))
        rows = nbt.lst(nbt.COMPOUND, [ctx.text(t)[1] for t in rows]) if ctx.dv >= 4325 else nbt.lst(nbt.STRING, [ctx.text(t)[1] for t in rows])
        c.set(x + dx, y + 3 - k, z + dz, f"{wood}_wall_sign[facing={way}]", dict(front_text=nbt.c(messages=rows, color=nbt.s("black"), has_glowing_text=nbt.b(False)), is_waxed=nbt.b(True)))
        n += 1
    return c.commit()


class Spot:
    def __init__(self, x, z): self.x, self.z = x, z


def trailhead(world, ctx, st, p, t):
    """Two lit pillars where a mountain road begins."""
    x, z = int(p[0]), int(p[1])
    try: c = Canvas(world, ctx.rng, x - 8, z - 8, x + 8, z + 8)
    except Exception: return 0                                        # too near the edge of the generated land
    g = c.ground()
    for s in (-1, 1):
        a, b = round(p[0] - t[1] * 4 * s), round(p[1] + t[0] * 4 * s)
        y = int(g[a - c.o[0], b - c.o[2]])
        c.box(a, y - 2, b, a, y + ctx.rng.i(3, 5), b, st.wall); c.set(a, y + 6, b, st.trim); c.box(a, y + 3, b, a, y + 5, b, st.trim)
        c.set(a, y + 7, b, "lantern")
    return c.commit()


def waymark(c, ctx, st, x, y, z, care):
    r = ctx.rng
    h = 3 if r.ch(care) else r.wpick({0: 1, 1: 2, 3: 3})
    c.set(x, y, z, st.trim)
    if h: c.box(x, y + 1, z, x, y + h, z, st.fence)
    if h == 3 and r.ch(.3 + .7 * care): c.set(x, y + 4, z, "lantern")


def camp(c, ctx, st, x, y, z, g, used=False):
    """The corner of a wayside shelter, with whatever the last traveller left."""
    r = ctx.rng
    for a in range(-2, 3):
        for b in range(-2, 3):
            k = int(g[x + a - c.o[0], z + b - c.o[2]]) + 1
            if abs(k - y) > 2: continue
            if a == -2 or b == -2: c.box(x + a, k - 2, z + b, x + a, k + max(0, 3 - max(a, b) + r.i(-2, 0)), z + b, st.wall)
            elif r.ch(.6): c.set(x + a, k - 1, z + b, st.floor)
    k = lambda a, b: int(g[x + a - c.o[0], z + b - c.o[2]]) + 1
    c.set(x + 1, k(1, 1), z + 1, f"campfire[lit={str(used).lower()}]")
    c.set(x - 1, k(-1, 0), z, "barrel[facing=up]")
    return int(ctx.chest(c, x - 1, k(-1, -1), z - 1, "south", "common", .85))


def thicket(c, r, x, z, y, g, biome):
    """Bushes and fallen trunks where nobody has swept for a hundred years."""
    leaf = "jungle" if "jungle" in biome else "spruce" if "taiga" in biome or "grove" in biome else "birch" if "birch" in biome else "oak"
    if r.ch(.3):
        dx, dz = r.pick([(1, 0), (0, 1)])
        for k in range(-2, r.i(2, 4)):
            a, b = x + dx * k, z + dz * k
            if c.inside(a, y, b) and c.air(a, y, b) and not c.air(a, y - 1, b): c.set(a, y, b, f"{leaf}_log[axis={'x' if dx else 'z'}]")
        return
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            if (abs(a) + abs(b) < 2 or r.ch(.3)) and r.ch(.8) and c.inside(x + a, y, z + b):
                if c.air(x + a, y, z + b) and not c.air(x + a, y - 1, z + b): c.set(x + a, y, z + b, f"{leaf}_leaves[persistent=true]")
    if c.inside(x, y, z) and not c.air(x, y - 1, z): c.set(x, y, z, f"{leaf}_log")
