"""Things overhead."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..gen.local import YMIN
from ..voxel import Mix, helix, noise, overgrow
from .stage import Frame, curve, marvel, tree


def cottage(v, x, y, z, w="oak", roof="dark_oak", face="south"):
    """A small house on a floor at y - 1."""
    v.box(x - 3, y, z - 2, x + 3, y + 3, z + 2, f"{w}_planks"); v.box(x - 2, y, z - 1, x + 2, y + 3, z + 1, AIR)
    for i in (-3, 3):
        for k in (-2, 2): v.box(x + i, y, z + k, x + i, y + 3, z + k, f"stripped_{w}_log")
    v.box(x - 3, y - 1, z - 2, x + 3, y - 1, z + 2, "cobblestone")
    for k in range(4):
        v.box(x - 4, y + 3 + k, z - 3 + k, x + 4, y + 3 + k, z - 3 + k, f"{roof}_stairs[facing=south]"); v.box(x - 4, y + 3 + k, z + 3 - k, x + 4, y + 3 + k, z + 3 - k, f"{roof}_stairs[facing=north]")
        if k < 3: v.box(x - 3, y + 3 + k, z - 2 + k, x + 3, y + 3 + k, z + 2 - k, f"{w}_planks")
    v.box(x - 4, y + 6, z, x + 4, y + 6, z, f"{roof}_planks"); v.box(x - 2, y + 3, z - 1, x + 2, y + 3, z + 1, AIR)
    s = 1 if face == "south" else -1
    v.box(x, y, z + 2 * s, x, y + 1, z + 2 * s, AIR)
    for i in (-2, 2): v.set(x + i, y + 1, z + 2 * s, "glass_pane"); v.set(x + i, y + 1, z - 2 * s, "glass_pane")
    v.set(x, y + 3, z, "lantern[hanging=true]"); v.set(x - 2, y, z - s, "crafting_table"); v.set(x + 2, y, z - s, "barrel[facing=up]")


@marvel("whale", "the Whale That Swam Up", 48, "air", rise=150, weight=1.8,
        hint="If a shadow passes over you {way} of here, and there isn't a cloud, don't be afraid. There are people living on it.",
        book=("Living on Bess", "Goodwife Annet", [
            "We noticed about a week after we built the house. The view kept changing.",
            "She doesn't mind us. We scratch behind the fin on Sundays, and she hums. The windows rattle, and all of the hens lay at once.",
            "We don't steer. You wouldn't ask your grandmother to turn left."]))
def whale(v, r):
    y = max(150, int(v.g.max()) + 62)
    y = min(y, 250)
    skin, belly = Mix("blue_concrete*3 cyan_terracotta*2 light_blue_terracotta*3 blue_terracotta*2 gray_concrete"), Mix("white_concrete*4 light_gray_concrete*2 white_terracotta")
    body = curve([(38, y - 1, 0), (28, y, 0), (12, y + 1, 1), (-6, y, 2), (-22, y + 2, 0), (-34, y + 7, -3), (-42, y + 12, -5)], 1)
    fat = lambda t: 11.5 * math.sin(math.pi * min(1, t * .85 + .17) ** .8) ** .55 + 1.3 if t < .55 else 11.5 * (1 - (t - .55) / .45) ** 1.05 + 1.6
    v.tube(body, fat, skin)
    a, X, Y, Z = v.view(-46, y - 16, -20, 48, y + 24, 20)
    m = (a > AIR) & (Y < y - 3.5 + np.maximum(0, -X - 12) * .3); a[np.broadcast_to(m, a.shape)] = belly.sample(v.rng, int(m.sum()))
    groove = (a > AIR) & (Y < y - 3) & (X > 4) & (Z % 3 == 0); a[groove] = B("light_gray_concrete")
    v.where((14, y - 5, -14, 46, y - 3, 14), lambda X, Y, Z: Y == np.round(y - 4 + np.maximum(0, 26 - X) * .06), "black_concrete", only=lambda q: q > AIR)                    # her mouth
    for s in (-1, 1):
        for k, q in ((3, "white_concrete"), (1.6, "black_concrete")): v.ball(19, y - .5, s * 11.2, k, q, rz=1.7 if k > 2 else 2.2)
        v.set(20, y, s * 13, "sea_lantern")
        fin = curve([(14, y - 5, s * 9), (8, y - 9, s * 18), (-2, y - 10, s * 27)], 1)
        for d in range(-4, 4): v.tube(fin + (d, 0, 0), .8, skin)
        tail = curve([(-41, y + 12, -5), (-46, y + 14, -5 + s * 7), (-47, y + 13, -5 + s * 15)], 1)
        for d in range(0, 5): v.tube(tail + (d - 1, 0, -s * d * .3), .8, skin)
    v.box(-20, y + 10, -1, -14, y + 14, 1, skin, only=lambda q: is_air[q])
    # The village on her back.
    top = y + 12
    v.where((-14, y + 4, -11, 26, top - 1, 11), lambda X, Y, Z: ((X - 6) / 19) ** 2 + (Z / 9.5) ** 2 <= 1, "dirt", only=lambda q: is_air[q] | (q > 0)); v.where((-14, top - 1, -11, 26, top - 1, 11), lambda X, Y, Z: ((X - 6) / 19) ** 2 + (Z / 9.5) ** 2 <= 1, Mix("grass_block*6 moss_block"))
    v.where((-14, top, -11, 26, top + 9, 11), lambda X, Y, Z: X == X, AIR)
    cottage(v, -4, top, -4, "spruce", "dark_oak"); cottage(v, 14, top, -4, "oak", "spruce"); cottage(v, 5, top, 5, "birch", "dark_oak", "north")
    tree(v, -7, 4, "oak", 5, top); tree(v, 21, 2, "cherry", 5, top)
    v.box(-3, top - 1, 0, 19, top - 1, 0, "dirt_path"); v.box(12, top - 1, 4, 16, top - 1, 6, "farmland[moisture=7]"); v.box(14, top - 1, 4, 14, top - 1, 6, "water")
    for x in (12, 13, 15, 16):
        for z in (4, 5, 6): v.set(x, top, z, r.pick(["wheat[age=7]", "carrots[age=7]", "beetroots[age=3]"]))
    for x in range(-12, 26):                                    # rail
        for s in (-1, 1):
            z = s * int(round(9 * math.sqrt(max(0, 1 - ((x - 6) / 18.5) ** 2))))
            if abs(z) > 1 and v.air(x, top, z): v.set(x, top, z, "oak_fence")
    v.box(30, y + 9, 0, 30, y + 14, 0, "white_stained_glass"); v.ball(30, y + 16, 0, 2.6, "white_wool", ry=1)                                             # her breath
    # A mooring line with rungs, let down to the ground.
    g = v.ground_at(6, 15) + 1
    v.box(6, g - 2, 14, 6, top - 1, 14, "stripped_spruce_log"); v.ladder(6, 15, g, top - 1, "south"); v.box(5, top - 1, 9, 7, top - 1, 14, "spruce_planks"); v.box(5, top, 8, 7, top + 2, 16, AIR); v.set(5, top, 14, "lantern")
    v.box(5, g - 1, 15, 7, g - 1, 18, "cobblestone"); v.box(5, g, 16, 7, g + 2, 18, AIR)
    v.chest(-6, top, -4, "east", "rich", hoard=True); v.chest(16, top, -4, "west", "home"); v.book(5, top, 6, "north"); v.chest(3, top, 5, "east", "home")
    for x in range(-10, 24, 2):
        for s in (-1, 1):
            z = s * r.i(9, 12)
            for h in range(y + 8, y, -1):
                if not v.air(x, h, z) and v.air(x, h - 1, z) and r.ch(.6):
                    for k in range(1, r.i(3, 10)): v.put(x, h - k, z, "cave_vines_plant[berries=true]" if k % 4 == 1 else "cave_vines_plant")
                    break
    return 6, g, 17


@marvel("hanging", "the Tower Hung Upside Down", 28, "flat", None, 14, rise=100, weight=1.6,
        hint="The tower {way} of here was built from the top down, and then they ran out of ground.",
        book=("Complaint to the Mason", "the Client", [
            "Sir. You will recall that I asked for a tower forty ells in height. I did not think that I would have to say in which direction.",
            "I have now lived here for a year. The soup stays in the bowl. The rain comes up. I have stopped writing to my brother about it.",
            "Yesterday I dropped a spoon and it went in the usual direction. I wept."]))
def hanging(v, r):
    v.clear(14)
    G = v.level(5)
    H = r.i(38, 46)
    top = G + H + 12                                                    # underside of the rock it hangs from
    wall, trim = Mix("stone_bricks*7 cracked_stone_bricks*1.5 mossy_stone_bricks*2 andesite"), "polished_andesite"
    n = noise(r, (57, 57), 8, 2)
    for x in range(-24, 25):                                    # a piece of country, torn out by the roots
        for z in range(-24, 25):
            d = math.hypot(x, z) / 21 + n[x + 28, z + 28] * .22
            if d >= 1: continue
            lo, hi = top + int(9 * d ** 2 + 3 * n[z + 28, x + 28]), top + 13 + int(3 * (1 - d) + 2 * n[x + 28, z + 28])
            v.box(x, lo, z, x, hi - 3, z, Mix("stone*6 andesite*2 tuff coal_ore*.2 iron_ore*.15")); v.box(x, max(lo, hi - 3), z, x, hi - 1, z, "dirt"); v.set(x, hi, z, "grass_block")
            if r.ch(.1): 
                for k in range(1, r.i(2, 9)): v.put(x, lo - k, z, "hanging_roots" if k == 1 and r.ch(.5) else "spruce_fence" if k == 1 else AIR)
            if r.ch(.2): v.put(x, hi + 1, z, r.pick(["short_grass", "poppy", "oxeye_daisy", "fern"]))
    for _ in range(6): x, z = r.i(-14, 14), r.i(-14, 14); tree(v, x, z, r.pick(["oak", "birch"]), r.i(5, 7), v.down(x, top + 24, z)) if v.get(x, v.down(x, top + 24, z) - 1, z) == B("grass_block") else None
    R = 7
    base, tip = top + 4, G + 12
    v.cyl(0, 0, R, tip, base, wall); v.cyl(0, 0, R + 1, base - 7, base - 4, trim, R - .4)
    v.cyl(0, 0, R + 1.6, tip - 1, tip + 2, wall)                                   # what ought to be its crown, now at the bottom
    for k in range(9): v.cyl(0, 0, max(.4, (R + 1.4) * (1 - k / 9)), tip - 2 - k, tip - 2 - k, "deepslate_tiles")
    for k in range(12): a = k * math.pi / 6; v.box(round(math.cos(a) * 8), tip - 3, round(math.sin(a) * 8), round(math.cos(a) * 8), tip - 2, round(math.sin(a) * 8), wall) if k % 2 else None
    v.cyl(0, 0, R - 1.4, tip, base, AIR)
    helix(v, 0, 0, 3.4, R - 1.4, tip, range(tip, base - 6, 8)[-1], 8, "stone_bricks", "stone_brick", "round", 0, 4, 1)
    fl = list(range(tip, base - 6, 8))
    for y in fl:
        v.cyl(0, 0, 3 if y > tip else R - 1.4, y - 1, y - 1, "spruce_planks")
        for k in range(4):                                          # windows, arched at the wrong end; furniture on the ceiling
            a = k * math.pi / 2; dx, dz = round(math.cos(a)), round(math.sin(a))
            v.box(dx * (R - 1), y + 2, dz * (R - 1), dx * (R + 1), y + 4, dz * (R + 1), "light_blue_stained_glass")
        c = y + 6
        if y + 7 < base - 3: v.set(1, c, 0, "oak_stairs[facing=west,half=top]"); v.set(-1, c, 0, "oak_slab[type=top]"); v.set(0, c, -1, "bookshelf"); v.set(0, c, 1, "lantern[hanging=true]")
    # In by a rope of ladders through the point.
    g = min(G, v.ground_at(0, 0) + 1); v.box(1, g, 0, 1, tip - 1, 0, "stripped_spruce_log")
    for y in range(g, tip): v.set(0, y, 0, "ladder[facing=west]")
    for x, z in ((-1, 0), (0, 1)): v.box(x, G, z, x, G + 3, z, AIR)            # room to step on to it under the point
    v.set(0, tip - 1, 0, "ladder[facing=west]"); v.box(0, tip, 0, 0, tip + 2, 0, AIR)
    # Out at the top, on to the grass.
    y1 = v.down(0, top + 24, 0)
    v.box(0, base - 8, 0, 0, y1 + 1, 0, AIR); v.box(1, base - 8, 0, 1, y1 - 1, 0, "stone_bricks")
    for y in range(fl[-1], y1): v.set(0, y, 0, "ladder[facing=west]"); v.set(1, y, 0, "stone_bricks")
    v.chest(-2, fl[-1] + 0, 1, "east", "rich", hoard=True); v.chest(-2, fl[1], 0, "east", "library"); v.book(-1, fl[2], 2, "south"); v.chest(4, y1 + 1, 5, "west", "common")
    return 0, G, 20


@marvel("door", "the Door at the Top", 34, "flat", None, 14, rise=95, weight=1.5,
        hint="There is a stair {way} of here which goes up to a door, and there's nothing behind the door. I knocked. Something knocked back.",
        book=("Please Read Before Knocking", "the Doorkeeper", [
            "The stair was here first. We added the door to stop people falling off.",
            "Those who open it from this side see only sky, and a long way down, a pool. It is a deep pool. We made sure of that.",
            "Those who open it from the other side have not, so far, explained themselves."]))
def door(v, r):
    v.clear(26)
    G, H = v.level(10), r.i(54, 66)
    pale = Mix("smooth_quartz*5 calcite*3 quartz_bricks*3 white_concrete")
    v.base(lambda X, Z: np.hypot(X, Z) < 7, G - 1, "calcite", Mix("quartz_bricks*4 calcite"), 20)
    R, turns, a0 = 15, H / 26, r.f(0, 6.28)
    steps = H * 2
    # The pool it opens on.
    a = a0 + turns * 2 * math.pi; px, pz = round(R * math.cos(a + .28)), round(R * math.sin(a + .28)) + 5
    gp = v.level(5, px, pz, 20) - 1
    v.cyl(px, pz, 7, gp - 9, gp, "smooth_quartz"); v.cyl(px, pz, 5.4, gp - 7, gp, "water"); v.cyl(px, pz, 2, gp - 8, gp - 8, "sea_lantern"); v.cyl(px, pz, 7, gp + 1, gp + 5, AIR); v.box(px - 5, gp, pz, px - 5, gp, pz, "smooth_quartz")
    v.chest(px + 3, gp - 4, pz, "west", "common")
    bx, bz = round(R * math.cos(a0)), round(R * math.sin(a0))
    v.base(lambda X, Z: np.hypot(X - bx, Z - bz) < 4, G - 1, "calcite", pale, 4)
    dx, dz = (int(np.sign(bx)), 0) if abs(bx) > abs(bz) else (0, int(np.sign(bz)))
    v.steps(bx + dx * 4, bz + dz * 4, dx, dz, G, "calcite")
    for k in range(steps + 1):                                  # half a block at a time, unheld by anything
        y, a = G + k / 2, a0 + k / steps * turns * 2 * math.pi
        for q in np.arange(R - 2.4, R + 2.5, .5):
            for da in (-.02, 0, .02, .04):
                x, z = round(q * math.cos(a + da)), round(q * math.sin(a + da)); f = int(math.floor(y))
                if y == f: v.set(x, f - 1, z, pale); v.set(x, f, z, AIR)
                elif v.air(x, f, z): v.set(x, f, z, "smooth_quartz_slab"); v.set(x, f - 1, z, pale)
        if k % 16 == 8:
            for q in (R - 3.4, R + 3.4): x, z = round(q * math.cos(a)), round(q * math.sin(a)); v.box(x, int(y) - 1, z, x, int(y), z, "quartz_pillar"); v.set(x, int(y) + 1, z, "end_rod")
    a = a0 + turns * 2 * math.pi
    y, cx, cz = G + H, round(R * math.cos(a + .28)), round(R * math.sin(a + .28))
    v.cyl(cx, cz, 5, y - 1, y - 1, pale); v.cyl(cx, cz, 4, y - 2, y - 2, pale); v.cyl(cx, cz, 2, y - 3, y - 4, "calcite")
    v.box(cx - 3, y, cz + 2, cx + 3, y + 7, cz + 2, "smooth_quartz"); v.box(cx - 2, y + 8, cz + 2, cx + 2, y + 8, cz + 2, "gold_block"); v.box(cx - 1, y, cz + 2, cx + 1, y + 5, cz + 2, "black_concrete"); v.box(cx, y, cz + 2, cx, y + 1, cz + 2, AIR)
    v.set(cx, y, cz + 2, "warped_door[facing=south,half=lower]"); v.set(cx, y + 1, cz + 2, "warped_door[facing=south,half=upper]"); v.set(cx, y + 6, cz + 2, "sea_lantern")
    for i in (-3, 3): v.set(cx + i, y + 8, cz + 2, "end_rod")
    v.box(cx - 4, y - 1, cz + 3, cx + 4, y - 1, cz + 6, AIR)
    v.chest(cx + 3, y, cz - 1, "west", "rich", hoard=True); v.book(cx - 3, y, cz - 1, "east")
    return round((R + 4) * math.cos(a0 - .5)), v.level(1, round(19 * math.cos(a0 - .5)), round(19 * math.sin(a0 - .5))), round((R + 4) * math.sin(a0 - .5))


@marvel("beanstalk", "the Beanstalk", 34, "flat", ("plains", "forest", "meadow", "taiga", "savanna", "swamp", "jungle"), 12, rise=125, weight=1.6,
        hint="A boy {way} of here traded his cow for something and has not been home since. You can see it from my window. It keeps going up.",
        book=("To Whom It May Concern", "Jack's Mother", [
            "He has gone up it again. If you should meet him, tell him that supper was on Tuesday.",
            "There's a house at the top with a door like a barn. Whoever lives there is out, by the look of it, and has left a goose behind.",
            "I don't want the gold. I would like the cow back."]))
def beanstalk(v, r):
    v.clear(18)
    G, H = v.level(7), r.i(80, 92)
    stem = Mix("green_terracotta*3 stripped_jungle_wood*.6 lime_terracotta*2 moss_block*3 green_concrete")
    ph = math.pi / 2 + .9 - (H + 1) * .36                    # so that the climb comes out well clear of his front door
    for s in range(3):
        P = [((3.6 + 1.4 * math.sin(y * .07)) * math.cos(ph + s * 2.094 + y * .12), G - 6 + y, (3.6 + 1.4 * math.sin(y * .07)) * math.sin(ph + s * 2.094 + y * .12)) for y in np.arange(0, H + 8, .8)]
        v.tube(P, lambda t: 2.5 - .9 * t, stem)
        for k in range(3):
            a = ph + s * 2.094 + k * .7; v.tube(curve([(2 * math.cos(a), G + 3, 2 * math.sin(a)), (8 * math.cos(a), G + 1, 8 * math.sin(a)), (13 * math.cos(a), G - 3, 13 * math.sin(a))]), 1.1, stem)
    # Leaves to climb by: each a step above the last, all the way round.
    k, a = 0, ph
    for y in range(G, G + H + 1):
        x, z = 8.2 * math.cos(a), 8.2 * math.sin(a)
        big = (y - G) % 12 == 11
        v.disk((x, y, z), 3.4 if big else 1.9, Mix("moss_block*3 oak_leaves[persistent=true]*0.001 lime_wool*2 green_wool*2"), t=.5)
        v.cyl(round(x), round(z), 3 if big else 1.5, y + 1, y + 3, AIR)
        v.tube([(3 * math.cos(a), y - 1, 3 * math.sin(a)), (x, y, z)], .6, "lime_terracotta", only=lambda q: is_air[q])
        if big and r.ch(.7): v.set(round(x + math.cos(a)), y + 1, round(z + math.sin(a)), r.pick(["shroomlight", "flowering_azalea", "melon", "pumpkin"]))
        a += .36
    # The cloud, and the house on it.
    y = G + H + 1
    cloud, n = Mix("white_wool*6 snow_block*4 white_stained_glass*.6"), noise(r, (69, 69), 8, 2)
    for x in range(-32, 33):
        for z in range(-32, 33):
            d = math.hypot(x, z) / 31 + n[x + 34, z + 34] * .2
            if d < 1: v.box(x, y - 1 - int(5 * (1 - d) ** .6), z, x, y - 1, z, cloud, only=lambda q: is_air[q])
            if .55 < d < .95 and n[z + 34, x + 34] > .25: v.box(x, y, z, x, y + int(4 * n[z + 34, x + 34]), z, cloud)
    a -= .36
    for q in np.arange(0, 3.6, .36): 
        x, z = round(8.2 * math.cos(a - q)), round(8.2 * math.sin(a - q)); t = int(q / .36)
        v.cyl(x, z, 2.2, y - t, y + 4 - max(0, t - 4) if t < 7 else y - t + 3, AIR)
    for t in range(10): x, z = 8.2 * math.cos(a - t * .36), 8.2 * math.sin(a - t * .36); v.disk((x, y - 1 - t, z), 1.9, "moss_block", t=.5)
    v.box(-13, y, -27, 13, y + 17, -10, Mix("cobblestone*4 stone_bricks*3 mossy_cobblestone")); v.box(-11, y, -25, 11, y + 16, -12, AIR); v.box(-13, y - 1, -27, 13, y - 1, -10, "spruce_planks")
    for k in range(10): v.box(-14, y + 17 + k, -28 + k, 14, y + 17 + k, -9 - k, "spruce_planks"); v.box(-12, y + 17 + k, -26 + k, 12, y + 17 + k, -11 - k, AIR) if k < 8 else None
    v.box(-4, y, -11, 4, y + 12, -10, "dark_oak_planks"); v.box(-4, y, -11, 0, y + 12, -10, AIR); v.ball(3, y + 6, -9, 1, "gold_block")                        # his door, ajar
    for s in (-9, 9): v.box(s - 1, y + 6, -11, s + 1, y + 10, -10, "yellow_stained_glass")
    v.box(-9, y + 7, -23, 1, y + 7, -16, "oak_planks"); [v.box(i, y, k, i, y + 6, k, "oak_log") for i in (-9, 1) for k in (-23, -16)]                                            # his table
    for h in range(8): v.set(2, y + h, -18, "ladder[facing=east]")
    v.box(1, y, -18, 1, y + 7, -18, "oak_log"); v.set(2, y + 7, -18, "ladder[facing=east]")
    v.disk((-5, y + 8, -20), 2.4, "white_concrete", t=.5); v.ball(-5, y + 10, -20, 1.6, "gold_block", ry=2)                                                      # and what the goose left on it
    v.ball(7, y + 2, -21, 3, "white_wool", ry=2.4); v.tube([(9, y + 3, -20), (9.5, y + 6, -19)], 1, "white_wool"); v.box(10, y + 6, -18, 11, y + 6, -18, "orange_concrete"); v.set(9, y + 7, -18, "black_concrete")
    v.chest(-1, y + 8, -21, "south", "rich", hoard=True); v.chest(-8, y, -14, "east", "home"); v.book(-2, y + 8, -17, "north"); v.box(-10, y + 14, -19, 10, y + 14, -19, "spruce_log[axis=x]"); v.box(0, y + 12, -19, 0, y + 13, -19, "shroomlight")
    return 0, v.level(2, 0, 17), 18
