"""A city that came through from the other side: built of the Nether, round a portal that still works.

Piglins and wither skeletons kill each other on sight, so every such city belongs to one or the other (site.power).
"""
import math
import numpy as np
from scipy import ndimage as ndi
from ..blocks import AIR, B, STATES, is_air, is_fluid, is_leaf, is_log, is_plant
from ..styles import Style
from ..voxel import Mix, Vox, noise
from ..world import Canvas
from .city import catacombs, lay_city, level_ground
from .decay import weather
from .parts import full

# The piglins love gold and red, and cannot abide soul fire. The dead keep to black stone and blue light.
RED = lambda: Style("nether_bricks*6 cracked_nether_bricks*2 red_nether_bricks*2 netherrack*.6", "chiseled_nether_bricks", "polished_basalt", "gilded_blackstone",
                    "polished_blackstone_bricks*2 nether_bricks*3 red_nether_bricks", "netherrack*3 blackstone*3 nether_bricks*2 gravel*.6 magma_block*.12", "red_nether_brick", "nether_brick", "nether_brick",
                    "nether_brick_wall", "crimson", "lantern", "red_stained_glass_pane", "netherrack*3 nether_bricks*2 blackstone*2", dark=True, vines=0, moss=0)
GOLD = lambda: Style("polished_blackstone_bricks*6 cracked_polished_blackstone_bricks*2 blackstone*2 gilded_blackstone*.6", "chiseled_polished_blackstone", "polished_basalt", "gold_block",
                     "polished_blackstone*2 polished_blackstone_bricks*2 basalt", "blackstone*3 netherrack*2 basalt gravel*.5", "crimson", "polished_blackstone_brick", "polished_blackstone",
                     "polished_blackstone_brick_wall", "crimson", "lantern", "orange_stained_glass_pane", "blackstone*3 netherrack*2 basalt", dark=True, vines=0, moss=0)
ASH = lambda: Style("blackstone*3 polished_blackstone_bricks*4 basalt*2 smooth_basalt", "chiseled_polished_blackstone", "polished_basalt", "crying_obsidian",
                    "smooth_basalt*2 polished_blackstone*2 polished_blackstone_bricks", "soul_soil*2 blackstone*3 basalt*2 gravel", "warped", "blackstone", "blackstone", "blackstone_wall", "warped",
                    "soul_lantern", "cyan_stained_glass_pane", "blackstone*3 soul_soil basalt*2", dark=True, vines=0, moss=0)
FORT = lambda: Style("nether_bricks*7 cracked_nether_bricks*2 chiseled_nether_bricks*.4", "chiseled_nether_bricks", "polished_basalt", "crying_obsidian", "nether_bricks*3 polished_blackstone",
                     "soul_soil*2 nether_bricks*2 blackstone*2 gravel*.5", "nether_brick", "nether_brick", "nether_brick", "nether_brick_wall", "warped", "soul_lantern", "gray_stained_glass_pane",
                     "nether_bricks*3 soul_soil blackstone", dark=True, vines=0, moss=0)
LOOKS = {"piglin": (RED, GOLD), "wither": (ASH, FORT)}
EDGE = 30                                       # how far beyond the wall the ground has turned


def fungus(c, x, y, z, warped=False, h=None):
    """A huge fungus, a tree of the far side."""
    r = c.rng
    h = h or r.i(6, 12)
    stem, cap = ("warped_stem", "warped_wart_block") if warped else ("crimson_stem", "nether_wart_block")
    c.box(x, y - 1, z, x, y - 1, z, "warped_nylium" if warped else "crimson_nylium")
    q = 2 + (h > 8)
    for k in range(4):
        e = q - max(0, k - 1)
        for i in range(-e, e + 1):
            for j in range(-e, e + 1):
                if abs(i) == e and abs(j) == e and e or k == 0 and max(abs(i), abs(j)) < e: continue
                if c.air(x + i, y + h - 3 + k, z + j) and not (k == 0 and r.ch(.35)): c.set(x + i, y + h - 3 + k, z + j, "shroomlight" if r.ch(.07) else cap)
    c.box(x, y, z, x, y + h - 1, z, stem)


def gate(ctx, st, room):
    """The portal in its court: a great ring of obsidian upon a dais, with a pillared apse behind it where the stair to the depths begins."""
    r = ctx.rng
    hw, rn, L = 12, 9, max(18, min(room, 24))
    v = Vox(r, -hw - 4, -7, -rn - 4, hw + 4, 30, L + 5)
    v.box(-hw, -7, -rn, hw, -1, L + 1, st.wall); v.box(-hw, -1, -rn, hw, -1, L + 1, st.floor); v.box(-hw, 0, -rn, hw, 26, L + 1, AIR)
    for z in range(-rn, L, 5):                                                # a broken ring of columns
        for x in (-hw, hw):
            h = 11 if r.ch(.75) else r.i(3, 8)
            v.box(x, 0, z, x, h, z, st.pillar); v.set(x, 0, z, st.trim); v.set(x, h, z, st.trim)
            if h == 11 and z + 5 < L and r.ch(.7): v.box(x, 12, z, x, 12, z + 5, full(st.slab))
    for x in range(-hw + 3, hw, 3):
        if abs(x) > 1: v.box(x, 0, -rn, x, 11, -rn, st.pillar); v.set(x, 11, -rn, st.trim)
    v.box(-hw, 12, -rn, hw, 12, -rn, st.trim)
    zp = L - 7
    for k in range(3):
        v.box(-9 + k, k, zp - 5 + k, 9 - k, k, zp + 5 - k, st.wall)
        for z, f in ((zp - 5 + k, "south"), (zp + 5 - k, "north")): v.box(-9 + k, k, z, 9 - k, k, z, f"{st.stair}_stairs[facing={f}]")
    v.box(-7, 2, zp - 2, 7, 2, zp + 2, st.floor)
    for s in (-1, 1):                                                         # pylons that lean over it like horns
        for k in range(23):
            e = 7 + (k < 4) - max(0, k - 14) // 3
            v.box(s * (e - 1), 3 + k, zp - 1, s * (e + (k < 17)), 3 + k, zp + 1, st.trim if k % 6 == 5 else st.wall) if k < 21 else v.set(s * e, 3 + k, zp, st.accent)

    v.box(-6, 17, zp - 1, 6, 19, zp + 1, Mix("obsidian*3 crying_obsidian*2 blackstone")); v.box(-2, 20, zp, 2, 20, zp, "crying_obsidian")
    v.box(-5, 2, zp, 5, 16, zp, "obsidian"); v.box(-4, 3, zp, 4, 15, zp, "nether_portal[axis=x]")
    for z in range(zp - 1, zp + 2, 2): v.box(-4, 3, z, 4, 15, z, AIR)
    for z, f in ((zp - 2, "north"), (zp + 2, "south")):                       # nothing that lives here can work a gate, so nothing wanders home by accident
        v.box(-7, 3, z, 7, 3, z, "nether_brick_fence")
        for x in (-1, 0, 1): v.set(x, 3, z, f"{st.wood}_fence_gate[facing={f}]")
    ctx.hoard(v, 0, 0, -rn + 2, "south")
    for s in (-1, 1): ctx.chest(v, s * (hw - 2), 0, -rn + 2, "south", "rich", .8)
    ctx.lectern(v, 9, 0, L, "south")
    ctx.spawner(v, -10, 0, zp, "nether"); ctx.spawner(v, 10, 0, zp - 5, "nether")
    ctx.site.portal = (0, 3, zp)
    return v, hw + 1, L, rn, 0


def taint(c, ctx, T, top, R, warped):
    """The ground has turned to the stuff of the other side, and so has whatever was growing in it."""
    r, s = ctx.rng, ctx.site
    X, Z = np.ogrid[c.o[0]:c.hi[0] + 1, c.o[2]:c.hi[2] + 1]
    D = np.hypot(X - s.x, Z - s.z)
    even = lambda n: np.argsort(np.argsort(n, axis=None)).reshape(n.shape) / n.size      # spread evenly over 0..1
    far = D < R + 8 + (EDGE - 9) * even(noise(r, D.shape, 14, 3))
    i, j = np.nonzero(far)
    t = T[i, j] - c.o[1]
    earth = np.array([n in ("grass_block", "dirt", "coarse_dirt", "podzol", "sand", "red_sand", "sandstone", "red_sandstone", "stone", "gravel", "terracotta", "mycelium", "moss_block", "snow_block", "mud",
                            "rooted_dirt", "andesite", "granite", "diorite") or n.endswith("_terracotta") for n, _ in STATES])
    built = c.arr[i, t, j]
    ok = np.where(built < len(earth), earth[np.minimum(built, len(earth) - 1)], False)
    n, n2 = even(noise(r, D.shape, 11, 2))[i, j], even(noise(r, D.shape, 6, 2))[i, j]
    ny = "warped_nylium" if warped else "crimson_nylium"
    kinds = [(n > .56, Mix(f"{ny}*8 netherrack")), ((n <= .56) & (n > .3), Mix("netherrack*8 blackstone gravel*.4")), ((n <= .3) & (n2 > .5), Mix("soul_soil*3 soul_sand*2")), ((n <= .3) & (n2 <= .5), Mix("basalt*2 blackstone*3 magma_block*1.2"))]
    for m, mix in kinds:
        m = m & ok
        c.arr[i[m], t[m], j[m]] = mix.sample(r, int(m.sum()))
    for k in range(-3, 5):                                                    # no bare earth left in the yards either
        if k == 0: continue
        b = c.arr[i, t - k, j]
        m = (ok | (D[i, j] < R + 4)) & np.where(b < len(earth), earth[np.minimum(b, len(earth) - 1)], False)
        c.arr[i[m], t[m] - k, j[m]] = B("netherrack")
    up = c.arr[i, t + 1, j]
    bare = ok & (is_air[up] | is_plant[up])
    u = r.g.random(len(i))
    c.arr[i[bare], t[bare] + 1, j[bare]] = AIR
    m = bare & (n > .56)
    pre = "warped" if warped else "crimson"
    for lo, hi, what in ((0, .3, f"{pre}_roots"), (.3, .36, f"{pre}_fungus"), (.36, .38, "crimson_fungus" if not warped else "nether_sprouts")):
        q = m & (u >= lo) & (u < hi); c.arr[i[q], t[q] + 1, j[q]] = B(what)
    if s.power == "wither":                                                   # soul fire never spreads
        q = bare & (n <= .3) & (n2 > .5) & (u < .03) & (D[i, j] < R); c.arr[i[q], t[q] + 1, j[q]] = B("soul_fire"); c.arr[i[q], t[q], j[q]] = B("soul_soil")
    # Trees that were caught in it.
    a = c.arr
    w = far[:, None, :] & (a == c.orig)
    a[w & is_leaf[a]] = B("warped_wart_block" if warped else "nether_wart_block")
    a[w & is_log[a]] = B(f"{pre}_stem")
    # What has sprung up since, outside the wall.
    spots = np.nonzero(bare & (D[i, j] > R + 4))[0]
    for q in r.shuffled(spots.tolist())[:int(len(spots) * .006)]:
        x, z, y = int(i[q]) + c.o[0], int(j[q]) + c.o[2], int(t[q]) + c.o[1] + 1
        if r.ch(.7): fungus(c, x, y, z, warped)
        else:
            h = r.i(4, 14)
            c.cone(x, z, r.f(1.2, 2.8), y - 1, h, Mix("basalt*3 blackstone*2 magma_block*.3"))


def diggings(c, ctx, level):
    """Rough tunnels from the lowest catacombs to the gold round about. The gold is gone; every other ore was left where it was."""
    r, s = ctx.rng, ctx.site
    a, orig, o = c.arr, c.orig, c.o
    known = len(STATES)
    tab = lambda f: np.array([f(n) for n, _ in STATES] + [False])
    gold = tab(lambda n: n in ("gold_ore", "deepslate_gold_ore", "raw_gold_block"))
    ore = tab(lambda n: n.endswith("_ore") and "gold" not in n or n in ("raw_iron_block", "raw_copper_block", "amethyst_block", "budding_amethyst", "ancient_debris", "bedrock", "obsidian"))
    at = lambda t, v: t[np.minimum(v, known)]
    seams, n = ndi.label(at(gold, orig) & (a == orig), np.ones((3, 3, 3), int))
    if not n: return None
    veins = [np.argwhere(seams[q] == k + 1) + [w.start for w in q] for k, q in enumerate(ndi.find_objects(seams))]
    mid = [v.mean(axis=0) for v in veins]
    made = a != orig
    lo, hi = np.array([5, 6, 5]), np.array(a.shape) - [6, 4, 6]
    # Where to break out from: any spot of the lowest catacombs that can be stood on.
    y = level - o[1]
    floor = np.argwhere(made[:, y] & (a[:, y] == AIR) & (a[:, y + 1] == AIR) & ~is_air[a[:, y - 1]] & ~is_fluid[a[:, y - 1]])
    if not len(floor): return None
    roots = [(int(i), y, int(k)) for i, k in floor[r.g.permutation(len(floor))[:250]]]
    own, length, taken, left, miners, lone = np.zeros(a.shape, bool), 0, 0, [], [], set()
    far = lambda p, q: math.hypot(p[0] - q[0], p[2] - q[2]) + 1.6 * abs(p[1] - q[1])
    want, limit = r.i(10, 16), 900

    def crosses(p, path):
        """Would a tunnel here cut the floor from under another, or be cut by it?"""
        if not path: return False
        q = np.abs(np.array(path) - p)
        return bool(((np.maximum(q[:, 0], q[:, 2]) <= 4) & (q[:, 1] >= 2) & (q[:, 1] <= 6)).any())

    def fits(p, fresh):
        """May the middle of a tunnel run here?"""
        if (np.array(p) < lo).any() or (np.array(p) > hi).any(): return False
        v = a[p[0], p[1]:p[1] + 3, p[2]]
        if at(ore, v).any() or at(ore, a[p[0], p[1] - 1, p[2]]) and STATES[a[p[0], p[1] - 1, p[2]]][0] == "bedrock": return False
        near = np.s_[p[0] - 1:p[0] + 2, p[1] - 1:p[1] + 4, p[2] - 1:p[2] + 2]
        return fresh or not (made[near] & ~own[near]).any()

    def carve(p, big=False):
        x, y_, z = p
        e = 2 if big else 1
        for i in range(-e - 1, e + 2):
            for k in range(-e - 1, e + 2):
                d = math.hypot(i, k)
                for h in range(-1, 5):
                    q = (x + i, y_ + h, z + k)
                    v = a[q]
                    if made[q] and not own[q] and not (abs(i) + abs(k) <= 1 and 0 <= h < 3): continue
                    if made[q] and not own[q] and STATES[v][0] in ("chest", "spawner", "lectern", "barrel", "ladder"): continue
                    if h == -1:
                        if d < e + .6 and (is_air[v] or is_fluid[v]) and not own[q]: a[q] = B("netherrack"); own[q] = True      # a causeway where a cave opens below
                    elif d < e + r.f(-.1, .55) and h < 2 + (d < 1) + (r.ch(.35)) + big:
                        if not at(ore, v): a[q] = AIR; own[q] = True
                    elif is_fluid[v]: a[q] = B("blackstone"); own[q] = True              # hold back water and lava
        for i in range(-3, 4):
            for k in range(-3, 4):
                for h in range(-1, 6):
                    q = (x + i, y_ + h, z + k)
                    if is_fluid[a[q]] and any(own[q[0] + b[0], q[1] + b[1], q[2] + b[2]] and a[q[0] + b[0], q[1] + b[1], q[2] + b[2]] == AIR for b in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0))):
                        a[q] = B("blackstone"); own[q] = True

    def drive(p, goal):
        """Feel a way from p to within reach of the goal, never steeper than a step at a time. None if it cannot be done."""
        trail, p, turn_, spin = [p], tuple(p), r.f(-.6, .6), r.pick([-1, 1])
        seen = {p}
        for step in range(260):
            dx, dy, dz = goal[0] - p[0], goal[1] - p[1], goal[2] - p[2]
            flat = math.hypot(dx, dz)
            if flat < 2.6 and -2.5 <= dy <= 3: return trail
            way = math.atan2(dz, dx)
            if abs(dy) > flat * .8: way += spin * 1.35                       # too steep: wind round on the way
            turn_ = .8 * turn_ + r.f(-.35, .35)
            up = int(dy > 1.5) - int(dy < -1)
            if abs(dy) < flat * .5 and r.ch(.5): up = 0
            for t in (0, .8, -.8, 1.6, -1.6, 2.4, -2.4, 3.14):
                w = way + turn_ + t
                i, k = (round(math.cos(w)), 0) if abs(math.cos(w)) > abs(math.sin(w)) else (0, round(math.sin(w)))
                q = next((q for q in ((p[0] + i, p[1] + u, p[2] + k) for u in dict.fromkeys((up, 0))) if q not in seen and fits(q, len(trail) < 9)
                          and not crosses(q, dug) and not crosses(q, trail[:-4])), None)
                if q: break
            else: return None
            seen.add(q); trail.append(q); p = q
        return None

    dug = []                                                                  # the middle of every tunnel so far
    web, todo, tries = list(roots), list(range(n)), 0
    while todo and len(left) < want and length < limit and tries < 40:
        tries += 1
        pool = web if len(web) <= 400 else [web[k] for k in r.g.permutation(len(web))[:400]]
        P, Q = np.array(pool, float), np.array([mid[k] for k in todo])
        D = np.hypot(P[:, None, 0] - Q[None, :, 0], P[:, None, 2] - Q[None, :, 2]) + 1.6 * np.abs(P[:, None, 1] - Q[None, :, 1])
        f, t = np.unravel_index(int(D.argmin()), D.shape)
        if D[f, t] > 90: break
        k = todo.pop(int(t))
        trail = drive(pool[int(f)], mid[k])
        if trail is None: continue
        for m, p in enumerate(trail): carve(p, m == len(trail) - 1)
        for q in veins[k].tolist(): a[tuple(q)] = AIR; own[tuple(q)] = True; taken += 1
        if not left: web = []                                                 # from now on, branch off the tunnels themselves
        web += trail; dug += trail; length += len(trail); left.append(trail[-1])
        for m in range(6, len(trail) - 2, r.i(9, 14)):                       # props and the odd light
            x, y_, z = trail[m]
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + i, y_, z + j)
                if own[q] and a[q] == AIR and a[q[0] + i, y_, q[2] + j] != AIR and a[q[0], y_ - 1, q[2]] != AIR and r.ch(.5):
                    if r.ch(.45): a[q] = B("lantern")
                    else:
                        for h in range(2):
                            if a[q[0], y_ + h, q[2]] == AIR: a[q[0], y_ + h, q[2]] = B("crimson_fence")
                    break
        # Whatever stood over the gold and would now fall is held up with rough stone.
        for q in veins[k].tolist():
            x, y_, z = q
            if y_ + 1 < a.shape[1] and STATES[a[x, y_ + 1, z]][0] in ("gravel", "sand", "red_sand"): a[x, y_ + 1, z] = B("netherrack"); own[x, y_ + 1, z] = True
    if not left: return None
    for x, y_, z in dug:                                                      # a sound floor all the way, however the steps fell
        for h in range(-1, 3):                                                # and no props left standing where another tunnel came through
            if a[x, y_ + h, z] in (B("crimson_fence"), B("lantern")): a[x, y_ + h, z] = AIR
        if is_air[a[x, y_ - 1, z]] or is_fluid[a[x, y_ - 1, z]]: a[x, y_ - 1, z] = B("netherrack")
    s.miners = [tuple(int(v + w) for v, w in zip(p, o)) for p in r.shuffled(left)[:4]]
    return dict(seams=len(left), gold=taken, tunnels=length, ends=[[int(v + w) for v, w in zip(p, o)] for p in left])


def build(world, ctx, site):
    r, R, power = ctx.rng, site.R, site.power
    m = R + EDGE
    c = Canvas(world, r, site.x - m, site.z - m, site.x + m, site.z + m)
    warped = power == "wither"
    st = r.pick(LOOKS[power])()
    g, T, top = level_ground(c, site.x, site.z, R, 13)
    G = int(T[site.x - c.o[0], site.z - c.o[2]]) + 1
    ctx.secret = "hatch"
    out = lay_city(c, ctx, site.x, site.z, R, T, st)
    cat = catacombs(c, ctx, st, site.x, site.z, R, G, out["crypt"], out["lots"])
    D = np.hypot(*np.ogrid[c.o[0] - site.x:c.hi[0] - site.x + 1, c.o[2] - site.z:c.hi[2] - site.z + 1])
    out["info"].update(weather(c, ctx, np.where(D < R + 3, T, g), D < R + 8))
    taint(c, ctx, T, top, R, warped)
    if power == "piglin":
        dug = diggings(c, ctx, G - cat["depth"])
        if dug:
            out["info"]["diggings"] = dug
            x, z, y = out["crypt"][0], out["crypt"][1] + 2 - 7, out["crypt"][2]      # and this is where the gold went
            for k in range(min(4, 1 + dug["gold"] // 18)): c.set(x + (-5, 5, -6, 6)[k], y, z, "raw_gold_block")
    # Burning vents in the streets, where more of them keep coming through.
    vents = []
    for _ in range(150):
        a, q = r.f(0, 6.283), r.f(R * .3, R * .85)
        x, z = site.x + int(math.cos(a) * q), site.z + int(math.sin(a) * q)
        y = int(T[x - c.o[0], z - c.o[2]]) + 1
        if len(vents) == 5: break
        if any(math.hypot(x - p, z - o) < R * .5 for p, o in vents) or not all(c.air(x + i, y + k, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in range(3)): continue
        c.box(x - 1, y - 1, z - 1, x + 1, y - 1, z + 1, "magma_block"); ctx.spawner(c, x, y - 1, z, "nether"); vents.append((x, z))
    out["info"].pop("great", None)
    site.entrance = (site.x, G, site.z)
    site.ground, site.style = G, st
    px, pz, pg = out["crypt"][0], out["crypt"][1] + 2, out["crypt"][2]
    q = site.portal
    site.portal = (px + q[0], pg + q[1], pz + q[2])
    world.mobs.setdefault((site.portal[0] >> 4, site.portal[2] >> 4), [])      # so the game looks for the portal afresh
    return c.commit(), {**out["info"], "catacombs": cat, "power": power, "portal": list(site.portal)}
