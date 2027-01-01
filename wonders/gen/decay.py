"""What time does to a place nobody mends: crumbled walls, holed roofs, fallen towers with their rubble where it landed, and green growing over it.

weather() runs once a site has been built in its canvas. How far it goes follows ctx.rng.wear: nothing where people see to repairs,
a shabby look where raiders squat, and a ruin where nobody has been for an age.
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
