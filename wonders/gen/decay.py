"""What time does to a place nobody mends: crumbled walls, holed roofs, fallen towers with their rubble where it landed, and green growing over it.

weather() runs once a site has been built in its canvas. How far it goes follows ctx.rng.wear: nothing where people see to repairs,
a shabby look where raiders squat, and a ruin where nobody has been for an age. hollow() does the same for everything below the
ground, and breach() brings down the face of a cliff with rooms behind it.
"""
import math
import numpy as np
from scipy import ndimage as ndi
from ..blocks import AIR, B, STATES, Table, is_air, is_fluid, is_full, is_leaf, is_log, is_plant
from ..voxel import Mix, noise, overgrow
from .parts import tree

LOOSE = Mix("cobblestone*4 mossy_cobblestone*3 gravel*2 andesite cracked_stone_bricks*2 mossy_stone_bricks*2")
LOOSE_DRY = Mix("cobblestone*3 gravel*2 sandstone*2 smooth_sandstone cut_sandstone cracked_stone_bricks")
LOOSE_HELL = Mix("netherrack*4 blackstone*3 basalt gravel cracked_nether_bricks*2")
ROCKS = [f"{n}[facing={f},half=bottom]" for n in ("cobblestone_stairs", "stone_brick_stairs", "mossy_cobblestone_stairs") for f in ("north", "south", "east", "west")]
DRY = ("desert", "badlands", "savanna", "beach")
AGED = {"stone_bricks": ("mossy_stone_bricks", "cracked_stone_bricks"), "cobblestone": ("mossy_cobblestone", "mossy_cobblestone"), "deepslate_bricks": ("cracked_deepslate_bricks",) * 2,
        "deepslate_tiles": ("cracked_deepslate_tiles",) * 2, "polished_blackstone_bricks": ("cracked_polished_blackstone_bricks",) * 2, "nether_bricks": ("cracked_nether_bricks",) * 2}
_keep = Table(lambda i: STATES[i][0].endswith(("obsidian", "nether_portal", "chest", "_door", "ladder", "lectern", "spawner", "_trapdoor")))
_loot = Table(lambda i: STATES[i][0].endswith(("chest", "barrel", "lectern", "spawner")))
_way = Table(lambda i: STATES[i][0].endswith(("_stairs", "ladder")))


def weather(c, ctx, base, area):
    """*base*: y of the ground per column of the canvas; *area*: the columns that belong to the site."""
    r = ctx.rng
    power = float(np.clip((r.wear - .1) / .9, 0, 1.2))
    if r.wear < .5: return {}
    base = np.asarray(base, int)
    lo, hi = max(c.o[1] + 2, int(base[area].min()) - 2), min(c.hi[1] - 1, int(base[area].max()) + 135)
    i, j = np.nonzero(area)
    i0, i1, j0, j1 = i.min(), i.max() + 1, j.min(), j.max() + 1
    a = c.arr[i0:i1, lo - c.o[1]:hi - c.o[1] + 1, j0:j1]
    o = (c.orig if hasattr(c, "orig") else c.was)[i0:i1, lo - c.o[1]:hi - c.o[1] + 1, j0:j1]
    base, area = base[i0:i1, j0:j1], area[i0:i1, j0:j1]
    hell = ctx.site.kind == "nether"
    dry = hell or any(k in ctx.site.biome for k in DRY)
    H = np.arange(lo, hi + 1)[None, :, None] - base[:, None, :]                    # height above the ground, 1 being the first course
    green = is_leaf[a] | is_log[a] | is_plant[a]
    made = (a != o) & ~is_air[a] & ~is_fluid[a] & ~green & (H > 0) & area[:, None, :]
    if not made.any(): return {}
    before = a.copy()
    tall = np.where(made, H, 0).max(axis=1)
    info = dict(fallen=0)

    # Towers that have come down: cut through at a slant, with most of what stood above spread out along the way they fell.
    lab, n = ndi.label(tall > 21); tl = lab
    sizes = [(int((lab == k).sum()), int(tall[lab == k].max()), k) for k in range(1, n + 1)]
    sizes = [s for s in sizes if s[0] >= 30]
    # The keep or the cathedral stands, and so does the tallest: their treasure is up there.
    grandest = {max(sizes, key=f)[2] for f in (lambda s: s[1] * s[0] ** .5, lambda s: s[1])} if sizes else ()
    pile = np.zeros(base.shape, np.float32)
    X, Z = np.ogrid[:base.shape[0], :base.shape[1]]
    for area_, top, k in r.shuffled(sizes):
        if power < .6 and info["fallen"]: break
        if k in grandest or area_ > 900 or not r.ch(.15 if power < .6 else .5): continue
        me = lab == k
        x, z = (float(np.mean(q)) for q in np.nonzero(me))
        t = r.f(0, 2 * math.pi); ux, uz = math.cos(t), math.sin(t)
        rad = math.sqrt(area_ / math.pi)
        cut = top * r.f(.3, .6)
        plane = cut - ((X - x) * ux + (Z - z) * uz) * r.f(.5, 1.0) + noise(r, base.shape, 4, 2) * 3.5
        gone = made & me[:, None, :] & (H > np.maximum(5, plane)[:, None, :])
        a[gone] = AIR
        along, side = (X - x) * ux + (Z - z) * uz, np.abs(-(X - x) * uz + (Z - z) * ux)
        reach = rad + (top - cut) * .75
        ok = (along > rad * .5) & (along < reach) & (side < rad * 1.05)
        pile += ok * np.clip(1 - side / (rad * 1.1), 0, 1) ** .6 * np.clip(1.25 - along / reach, .25, 1) * min(5, 2 + (top - cut) / 9)
        info["fallen"] += 1

    made &= a != AIR
    # Roofs: whatever is thin, high up and open below gives way in patches.
    for again in range(2):
        solid = ~is_air[a]
        run = np.where(made, H, 0)
        up = run.max(axis=1)
        top = np.argmax(run, axis=1)
        n = noise(r, base.shape, 6, 2)
        hole = (up > 4) & (n > (.62 - .42 * min(1, power) + .22 * again))
        for x, z in np.argwhere(hole).tolist():
            y = int(top[x, z]); k = 0
            while k < 5 and y - k > 0 and solid[x, y - k, z]: k += 1
            if k < 5: a[x, y - k + 1:y + 1, z] = AIR
        made &= a != AIR

    # Walls: ragged along the top, and stove in here and there.
    up = np.where(made, H, 0).max(axis=1)
    n = noise(r, base.shape, 7, 3)
    eat = np.clip((n - .28 + .3 * min(1, power)) * 26 * power, 0, np.maximum(0, up - 2) * (.25 + .4 * power))
    a[made & (H > (up - eat)[:, None, :]) & (eat >= 1)[:, None, :]] = AIR
    n = noise(r, a.shape, 7, 2)
    a[made & (H > 1) & (n > .74 - .3 * min(1, power))] = AIR

    if getattr(ctx.site, "aged", False):                # long gone: little stands above a storey or two, and the greatest of them not much better
        n = 4 + np.clip((noise(r, base.shape, 12, 2) + .28) * 22, -2, 40)
        best = np.isin(tl, list(grandest)) if len(grandest) else np.zeros(base.shape, bool)
        n = np.where(ndi.binary_dilation(best, iterations=3), n * 1.3 + 9, n)
        a[made & (H > n[:, None, :])] = AIR

    # Never the ground under a chest, a door or a flight of stairs that still stands low down.
    hold = _keep[before] & (H <= 14) & (before != o)
    hold = ndi.binary_dilation(hold, np.ones((3, 3, 3), bool)) & (H <= 14)
    way = ndi.binary_dilation(_way[before] & (H <= 12) & (before != o), np.ones((3, 5, 3), bool)) & (H <= 12)
    back = (hold | way) & (a == AIR) & (before != AIR)
    a[back] = before[back]

    # Whatever is no longer held up comes down.
    solid = ~is_air[a] & ~is_fluid[a]
    lab, m = ndi.label(solid)
    held = np.zeros(m + 1, bool)
    held[np.unique(lab[(H <= 0) & solid])] = True
    held[np.unique(lab[solid & (a == o)])] = True
    drop = solid & ~held[lab]
    a[drop] = AIR

    # It lies where it fell, in heaps that can be climbed.
    fell = (before != AIR) & ~is_air[before] & (a == AIR) & is_full[before] & (H > 0)
    what = before[fell]
    heap = ndi.gaussian_filter(fell.sum(axis=1).astype(np.float32), 1.8) * .3 + pile + noise(r, base.shape, 4, 2) * .9 * min(1, power)
    ix = np.clip(base - lo, 0, a.shape[1] - 9)
    at = lambda k: a[X, ix + k, Z]
    sky = ~(~is_air[a] & ~is_leaf[a] & (H > 1)).any(axis=1)
    bed = is_full[at(0)] & ~is_leaf[at(0)] & (is_air[at(1)] | is_plant[at(1)]) & is_air[at(2)] & area
    clear = ndi.binary_dilation((_keep[a] & (H > 0) & (H < 5)).any(axis=1) | (~is_full[at(0)] & area), np.ones((5, 5), bool))
    free = bed & ~clear
    heap = np.where(free, np.clip(heap, 0, 6) * np.where(sky, 1, .45), 0)
    # No step higher than one block between neighbours that can be walked over.
    for _ in range(8):
        near = np.where(bed, heap, 99)
        heap = np.where(free, np.minimum(heap, ndi.minimum_filter(near, footprint=ndi.generate_binary_structure(2, 1), mode="nearest") + 1), 0)
    tops = np.floor(heap).astype(int)
    loose = LOOSE_HELL if hell else LOOSE_DRY if dry else LOOSE
    for x, z in np.argwhere(tops > 0).tolist():
        for k in range(1, tops[x, z] + 1):
            y = ix[x, z] + k
            if not (is_air[a[x, y, z]] or is_plant[a[x, y, z]]): break
            a[x, y, z] = int(what[r.i(0, len(what) - 1)]) if len(what) and r.ch(.6) else loose.one(r)
        else:
            y += 1
            if not is_air[a[x, y, z]]: continue
            u = r.f()
            if hell: a[x, y, z] = B("blackstone_slab") if u < .15 else AIR
            elif u < .13: a[x, y, z] = B(r.pick(ROCKS))
            elif u < .2: a[x, y, z] = B("cobblestone_slab")
            elif not dry and u < .42 * power + .1:
                a[x, y - 1, z] = B("moss_block")
                a[x, y, z] = B(r.pick(["moss_carpet", "short_grass", "short_grass", "fern", "azalea"]))
    info["debris"] = int(tops.sum())

    # Old stone: moss low down, cracks above.
    n = noise(r, a.shape, 6, 2)
    mine = (a != o) & (H > -1) & area[:, None, :]
    for name, (moss, crack) in AGED.items():
        m = mine & (a == B(name)) & (n > .35 - .45 * min(1, power))
        low = m & (H < 9) if not dry else np.zeros_like(m)
        a[low] = B(moss); a[m & ~low] = B(crack)
    if not dry:
        open_top = mine & is_full[a] & ~green
        lid = np.zeros_like(open_top); lid[:, 1:] = open_top[:, :-1] & (a[:, 1:] == AIR)
        n = noise(r, a.shape, 7, 2)
        grown = lid & (H > 1) & (n > .5 - .2 * power) & (r.g.random(a.shape) < .5 * power)
        grown &= ~ndi.binary_dilation(_way[a] | _keep[a], np.ones((3, 3, 3), bool))
        pick = r.g.random(a.shape)
        a[grown & (pick < .55)] = B("moss_carpet")
        bush = grown & (pick > .8) & (H > 4)
        a[bush] = B("oak_leaves[persistent=true]")
        box = (c.o[0] + int(i0), max(lo, int(base[area].min())), c.o[2] + int(j0), c.o[0] + int(i1) - 1, min(hi, int(base[area].min()) + 60), c.o[2] + int(j1) - 1)
        overgrow(c, r, .06 * power, .1 * power, box)
        # Trees take root in the open, some of them in what used to be rooms.
        spots = np.argwhere(free & sky & (tops < 2) & (ndi.minimum_filter(sky.astype(int), 5) > 0))
        for q in r.shuffled(range(len(spots)))[:int(len(spots) * .004 * power)]:
            x, z = spots[q].tolist(); y = int(ix[x, z] + tops[x, z])
            a[x, y, z] = B("rooted_dirt"); tree(c, c.o[0] + int(i0) + x, lo + y + 1, c.o[2] + int(j0) + z, r.pick(["oak", "oak", "birch", "spruce"]))
    for k in [k for k in c.be if c.get(*k) == AIR]: del c.be[k]
    return info


def unhang(c, ctx, G):
    """The last look round a ruin: masonry that touches nothing any more, not even through leaves, does not stay up in the air."""
    if ctx.rng.wear < .8: return 0
    o = c.orig if hasattr(c, "orig") else c.was
    y0 = max(0, G - 12 - c.o[1]); a, o = c.arr[:, y0:], o[:, y0:]
    solid = ~is_air[a] & ~is_fluid[a] & ~is_leaf[a] & ~is_plant[a]
    lab, n = ndi.label(solid)
    stays = np.zeros(n + 1, bool); stays[0] = True
    for edge in (lab[:, 0], lab[0], lab[-1], lab[:, :, 0], lab[:, :, -1]): stays[np.unique(edge)] = True      # the ground, or something that runs on out of sight
    stays[np.unique(lab[(a == o) & solid])] = True                                                       # part of the land
    stays[np.unique(lab[_loot[a] & solid])] = True
    gone = ~stays[lab]
    a[gone] = AIR
    return int(gone.sum())


_firm = Table(lambda i: STATES[i][0].endswith(("obsidian", "nether_portal", "chest", "barrel", "_door", "ladder", "lectern", "spawner", "_stairs", "_slab", "_rail", "rail", "tripwire", "pressure_plate")))
_lamp = Table(lambda i: STATES[i][0].endswith(("torch", "lantern", "candle", "candles")) and STATES[i][0] != "sea_lantern")
_glow = Table(lambda i: STATES[i][0] in ("shroomlight", "ochre_froglight"))
_bed = Table(lambda i: STATES[i][0].endswith("_bed"))
_fire = Table(lambda i: STATES[i][0] == "campfire")


def _loose(r, dry):
    return (LOOSE_DRY if dry else LOOSE).one(r)


def breach(c, ctx, ground, rooms, n):
    """Bring down the outer wall of some of the *rooms* [(x, y, z, dx, dz)], each with its back to daylight on the side (dx, dz)."""
    r, a, o = ctx.rng, c.arr, c.o
    dry = any(k in ctx.site.biome for k in DRY)
    made = []
    for x, y, z, dx, dz in r.shuffled(rooms):
        if len(made) >= n: break
        t = next((t for t in range(3, 14) if all(c.air(x + dx * t, y + k, z + dz * t) for k in (1, 2, 3)) and y >= c.ground_at(x + dx * t, z + dz * t)), None)
        if t is None or any(abs(x - p) + abs(y - q) + abs(z - s) < 16 for p, q, s in made): continue
        R, H = r.f(3.6, 6), r.f(5, 8)
        cx, cz, m = x + dx * (t - 2), z + dz * (t - 2), 8
        i0, j0, k0 = cx - m - o[0], y - o[1], cz - m - o[2]
        if min(i0, k0) < 1 or i0 + 2 * m + 2 > a.shape[0] or k0 + 2 * m + 2 > a.shape[2]: continue
        q = a[i0:i0 + 2 * m + 1, j0 - 1:j0 + 11, k0:k0 + 2 * m + 1]
        if is_fluid[q].any(): continue
        X, Y, Z = np.ogrid[-m:m + 1, -1:11, -m:m + 1]
        out = ((X ** 2 + Z ** 2) / R ** 2 + (np.maximum(Y, 0) / H) ** 2 + noise(r, q.shape, 4, 2) * .5) < 1
        out &= (Y >= 0) & ~ndi.binary_dilation(_firm[q], np.ones((3, 3, 3), bool))
        out &= ~is_air[q]
        load = int(out.sum()) // 2
        q[out] = AIR
        # What came away lies on the slope below.
        spots = sorted(((math.hypot(u - dx * 6, w - dz * 6), cx + u, cz + w) for u in range(-9, 10) for w in range(-9, 10) if math.hypot(u - dx * 6, w - dz * 6) < 8), key=lambda s: s[0] + r.f(0, 3))
        for d, u, w in spots:
            if load <= 0: break
            if not c.inside(u, y, w) or (u - cx) * dx + (w - cz) * dz < 1: continue
            b = next((b for b in range(y + 2, y - 26, -1) if not c.air(u, b, w) and not is_plant[c.get(u, b, w)]), None)
            if b is None or not is_full[c.get(u, b, w)] or is_leaf[c.get(u, b, w)] or b > y - 1: continue
            for k in range(1, max(1, min(round(3.6 - d * .42 + r.f(-.6, .6)), y - b)) + 1): c.set(u, b + k, w, _loose(r, dry)); load -= 1
        made.append((x, y, z))
    return len(made)


def hollow(c, ctx, ground, strength=1.0):
    """Ruin whatever was dug below *ground*: roofs fallen in, lamps gone out, beds rotted, roots, moss and webs over all of it, and things living there.

    A fall never shuts a passage. The roof has come down, so there is always room to climb over the heap it made.
    """
    r, site = ctx.rng, ctx.site
    if r.wear < .5: return {}
    if r.wear < .8: strength *= .35                                          # raiders live in the better half of it
    was = c.orig if hasattr(c, "orig") else c.was
    ground = np.asarray(ground, int)
    deep = lambda a, lo: np.arange(lo, lo + a.shape[1])[None, :, None] + c.o[1] < ground[:, None, :] - 1
    room = (c.arr != was) & is_air[c.arr] & deep(c.arr, 0)
    if room.sum() < 200: return {}
    hit = np.nonzero(room)
    lo = [max(1, int(h.min()) - 9) for h in hit]; hi = [min(n - 1, int(h.max()) + 14) for h, n in zip(hit, room.shape)]
    s = tuple(slice(p, q) for p, q in zip(lo, hi))
    a, o, room, gr = c.arr[s], was[s], room[s], ground[s[0], s[2]] - c.o[1] - lo[1]
    at = lambda x, y, z: (int(x) + lo[0] + c.o[0], int(y) + lo[1] + c.o[1], int(z) + lo[2] + c.o[2])
    dry = any(k in site.biome for k in DRY)
    safe = ndi.binary_dilation(_firm[a], np.ones((3, 5, 3), bool)) | ndi.binary_dilation(is_fluid[a], np.ones((5, 5, 5), bool))
    Y = np.arange(a.shape[1])[None, :, None]
    under = lambda m: np.concatenate([np.zeros_like(m[:, :1]), m[:, :-1]], axis=1)
    over = lambda m: np.concatenate([m[:, 1:], np.zeros_like(m[:, :1])], axis=1)
    info = dict(cave_ins=0, skylights=0)

    for m in (_bed[a] & room_near(room, 2), _lamp[a] & room_near(room, 1) & (r.g.random(a.shape) < .8 * strength)): a[m] = AIR
    a[_fire[a] & (a != o)] = B("campfire[lit=false]")
    m = _glow[a] & (a != o) & (r.g.random(a.shape) < .55 * strength); a[m] = B("cracked_stone_bricks")

    # Roofs that came down.
    stand = room & over(room) & under(is_full[a]) & ~safe
    spots = np.argwhere(stand)
    if not len(spots): return info
    want, done = int(np.clip(len(spots) / 260 * strength, 5 if strength > .5 else 1, 36)), []
    gate = getattr(site, "entrance", None)
    for q in r.g.permutation(len(spots))[:4000]:
        if len(done) >= want: break
        x, y, z = (int(v) for v in spots[q])
        if any(abs(x - u) + abs(z - w) < 13 and abs(y - v) < 9 for u, v, w in done): continue
        R = r.f(2.6, 5.2); m = 6
        if min(x, z) < m + 1 or x + m + 2 > a.shape[0] or z + m + 2 > a.shape[2]: continue
        h = next((k for k in range(2, 13) if y + k < a.shape[1] and not is_air[a[x, y + k, z]]), None)
        if h is None or y + h + 7 >= a.shape[1]: continue
        H = h + r.f(1.6, 4.4)
        b = np.s_[x - m:x + m + 1, y:y + 20, z - m:z + m + 1]
        sub, guard = a[b], safe[b]
        U, V, W = np.ogrid[-m:m + 1, 0:sub.shape[1], -m:m + 1]
        out = (U ** 2 + W ** 2) / R ** 2 + (V / H) ** 2 + noise(r, sub.shape, 4, 2) * .45 < 1
        # Close under the open ground, now and then, daylight comes in where the roof was.
        roof = gr[x - m:x + m + 1, z - m:z + m + 1]
        gap = int(roof[m, m]) - (y + h)
        sky = 0 < gap < 13 and r.ch(.5) and roof.max() + 8 < c.arr.shape[1] and is_air[c.arr[x + lo[0], int(roof[m, m]) + lo[1] + 1:int(roof[m, m]) + lo[1] + 14, z + lo[2]]].all()
        if sky and gate: sky = math.hypot(at(x, y, z)[0] - gate[0], at(x, y, z)[2] - gate[2]) > 14
        if sky and y + h + gap + 2 < a.shape[1]:
            hole = a[x - m:x + m + 1, y + 1:y + h + gap + 2, z - m:z + m + 1]
            cut = (U ** 2 + W ** 2 < (R * .62) ** 2 + noise(r, (2 * m + 1, 1, 2 * m + 1), 4) * 2) & ~safe[x - m:x + m + 1, y + 1:y + h + gap + 2, z - m:z + m + 1] & ~is_fluid[hole]
            if (is_fluid[hole] & cut).any(): sky = False
            else: hole[np.broadcast_to(cut, hole.shape)] = AIR; info["skylights"] += 1
        else: sky = False
        out = out & ~guard & ~is_fluid[sub] & (V + y < roof[:, None, :] - 1)
        rock = out & is_full[sub]
        what = sub[rock]
        sub[out] = AIR
        P = min(R * .75, r.f(1.4, 3.6))
        for u in range(-m, m + 1):
            for w in range(-m, m + 1):
                d = math.hypot(u, w)
                if d > R: continue
                f = next((k for k in (0, 1, -1) if is_air[a[x + u, y + k, z + w]] and is_full[a[x + u, y + k - 1, z + w]]), None)
                if f is None or safe[x + u, y + f, z + w]: continue
                clear = next((k for k in range(12) if not is_air[a[x + u, y + f + k, z + w]]), 12)
                top = min(int(P * (1 - d / (R + .4)) + r.f(.2, .7)) - f, clear - 3)
                for k in range(top): a[x + u, y + f + k, z + w] = int(what[r.i(0, len(what) - 1)]) if len(what) and r.ch(.45) else _loose(r, dry)
                if sky and top >= 0 and not dry and r.ch(.55):
                    a[x + u, y + f + max(top, 0) - 1, z + w] = B("moss_block" if r.ch(.6) else "grass_block")
                    a[x + u, y + f + max(top, 0), z + w] = B(r.pick(["short_grass", "fern", "moss_carpet", "short_grass", "azalea"]))
        done.append((x, y, z)); info["cave_ins"] += 1

    # Masonry dropped from the walls, and what is left of it old.
    room = is_air[a] & (a != o) & (Y < gr[:, None, :])
    n = noise(r, a.shape, 6, 2)
    edge = ndi.binary_dilation(room) & is_full[a] & (a != o) & ~safe
    floor_ = over(room | (is_plant[a])) & edge
    a[edge & ~floor_ & (n > .66 - .12 * strength)] = AIR
    worn = floor_ & (n > .3); pick = r.g.random(a.shape)
    a[worn & (pick < .3)] = B("gravel" if not dry else "sandstone"); a[worn & (pick > .78)] = B("cobblestone" if dry else "mossy_cobblestone")
    n = noise(r, a.shape, 6, 2)
    for name, (moss, crack) in AGED.items():
        m = edge & (a == B(name)) & (n > .05)
        a[m] = B(crack); a[m & (pick < .6) & (not dry)] = B(moss)

    # Growth: moss and mushrooms on the floors, roots and vines from above, webs in the corners.
    empty = is_air[a] & (Y < gr[:, None, :] + 1) & ndi.binary_dilation(room)
    floor_ = empty & under(is_full[a]) & ~ndi.binary_dilation(_firm[a], np.ones((3, 3, 3), bool))
    roof_ = empty & over(is_full[a])
    n, u = noise(r, a.shape, 8, 2), r.g.random(a.shape)
    side = sum((np.roll(is_full[a], d, ax)).astype(np.int8) for ax in (0, 2) for d in (1, -1))
    a[roof_ & (side >= 2) & (u < .16 * strength)] = B("cobweb")
    a[floor_ & (side >= 2) & (u > .975)] = B("cobweb")
    if not dry:
        lush = floor_ & (n > .38 - .12 * strength) & is_air[a]
        bed = np.zeros_like(lush); bed[:, :-1] = lush[:, 1:]
        a[bed & (u < .7) & (a != o)] = B("moss_block")
        grow = lush & under(a == B("moss_block"))
        for (p, q), what in (((.0, .3), "moss_carpet"), ((.3, .48), "short_grass"), ((.48, .56), "fern"), ((.56, .6), "azalea")): a[grow & (u >= p) & (u < q)] = B(what)
        a[lush & ~grow & (u > .93)] = B("brown_mushroom"); a[lush & ~grow & (u > .9) & (u <= .93)] = B("red_mushroom")
        damp = roof_ & (n < -.12) & is_air[a]
        a[damp & (u < .2)] = B("hanging_roots"); a[damp & (u > .975)] = B("cave_vines[berries=true]")
        x0, y0, z0 = at(0, 0, 0); x1, y1, z1 = at(*(q - 1 for q in a.shape))
        keep = a.copy(); overgrow(c, r, .035 * strength, 0, (x0, y0, z0, x1, y1, z1))
        wild = (a != keep) & ~(ndi.binary_dilation(room, iterations=2) & (Y < gr[:, None, :]))
        a[wild] = keep[wild]
        # Water gathers in the low places.
        wall = is_full[a]; lids = floor_ & is_air[a] & (n < -.3) & (u < .4)
        pool = np.zeros_like(lids); pool[:, :-1] = lids[:, 1:]
        pool &= under(wall) & ~safe
        pool[:, :, 1:-1] &= wall[:, :, :-2] & wall[:, :, 2:]; pool[1:-1] &= wall[:-2] & wall[2:]
        pool[[0, -1]] = False; pool[:, :, [0, -1]] = False
        a[pool] = B("water")

    # Something has moved in.
    stand = np.argwhere(is_air[a] & room & over(is_air[a]) & under(is_full[a]) & ~ndi.binary_dilation(_firm[a], np.ones((3, 5, 3), bool)))
    lairs, most = [], 0 if strength < .5 else int(np.clip(len(stand) / 900 * strength, 2, 8))
    for q in r.g.permutation(len(stand))[:1500]:
        if len(lairs) >= most: break
        x, y, z = (int(v) for v in stand[q])
        if not (2 < x < a.shape[0] - 3 and 2 < z < a.shape[2] - 3) or any(abs(x - p) + abs(z - w) < 22 and abs(y - v) < 12 for p, v, w in lairs): continue
        if sum(is_full[a[x + i, y, z + k]] for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1))) != 1: continue      # against a wall, never in the way
        ctx.spawner(c, *at(x, y, z), r.pick(["crypt", "hall", "hall", "mine"])); lairs.append((x, y, z))
        for _ in range(7):
            i, j, k = x + r.i(-2, 2), y + r.i(1, 3), z + r.i(-2, 2)
            if j < a.shape[1] and is_air[a[i, j, k]]: a[i, j, k] = B("cobweb")
    info["lairs"] = len(lairs)
    for k in [k for k in c.be if c.inside(*k) and is_air[c.get(*k)]]: del c.be[k]
    return info


def room_near(room, n):
    return ndi.binary_dilation(room, iterations=n)
