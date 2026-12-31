"""Creatures too large to be believed, and engines too odd to be explained."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_fluid
from ..voxel import Mix, helix, noise
from .sky import cottage
from .stage import Frame, SEA, curve, marvel, tree


@marvel("tortoise", "Old Slow, Who Carries the Hill", 30, "flat", None, 12, rise=50, down=6, weight=1.7,
        hint="The hill {way} of here was south of us when I was small. It is not in any hurry.",
        book=("Travels on a Hill", "Brother Pim", [
            "Day 1. The hill moved. Day 90. The hill moved again.",
            "I have built my cell on the highest part. The view is excellent, and by the time I am old it will be a different one.",
            "It turned its head today and looked at me. It took the whole morning. I've never felt so thoroughly seen."]))
def tortoise(v, r):
    v.clear(28)
    G = v.level(12)
    y = G + 7
    shell = lambda X, Y, Z, k=0: (X / (19 - k)) ** 2 + (Z / (15.5 - k)) ** 2 + ((Y - y) / (15 - k)) ** 2 < 1
    bx = (-19, y - 1, -16, 19, y + 15, 16)
    for sx in (-1, 1):
        for sz in (-1, 1): g = v.ground_at(sx * 14, sz * 12); v.tube([(sx * 10, y + 1, sz * 8), (sx * 14, y - 2, sz * 12), (sx * 14.5, g, sz * 12.5)], 3.6, Mix("green_terracotta*4 green_concrete lime_terracotta")); [v.ball(sx * 14.5 + d + sx * 2, g + 1, sz * 12.5 + (2.6 * sz), 1, "bone_block") for d in (-2, 0, 2)]
    v.where((-18, y - 3, -15, 18, y, 15), lambda X, Y, Z: (X / 17.5) ** 2 + (Z / 14) ** 2 < 1, Mix("yellow_terracotta*4 sandstone*2"))
    v.where(bx, lambda X, Y, Z: shell(X, Y, Z), Mix("yellow_terracotta*3 packed_mud*4 orange_terracotta*1.2"))
    # Plates: each a hexagon of paler horn.
    v.where(bx, lambda X, Y, Z: ((np.abs(((X + (np.round(Z / 6) % 2) * 3.5) % 7) - 3.5) > 2.9) | (np.abs(((Z + 3) % 6) - 3) > 2.5)) & ~shell(X, Y, Z, 1.2), "dark_oak_wood", only=lambda q: q > AIR); v.where((-20, y - 1, -17, 20, y + 1, 17), lambda X, Y, Z: ((X / 20) ** 2 + (Z / 16.6) ** 2 < 1) & ((X / 18.4) ** 2 + (Z / 15) ** 2 > 1), Mix("orange_terracotta*2 brown_terracotta"))
    v.tube(curve([(16, y, 0), (21, y + 2, 0), (24, y + 5, 0)]), 3, Mix("green_terracotta*4 lime_terracotta")); v.ball(25, y + 6, 0, 4, Mix("green_terracotta*4 lime_terracotta"), ry=3.6, rz=3.6); v.box(26, y + 4, -2, 29, y + 4, 2, "black_terracotta", only=lambda q: q > AIR)
    for s in (-1, 1): v.ball(26.5, y + 7.4, s * 3, 1.1, "black_concrete"); v.set(28, y + 8, s * 3, "white_concrete")
    v.tube([(-18, y, 0), (-24, y - 3, 0)], lambda t: 1.8 - 1.3 * t, "green_terracotta")
    top = y + 13
    v.where((-10, y + 9, -8, 10, top - 1, 8), lambda X, Y, Z: (X / 10.5) ** 2 + (Z / 8.5) ** 2 < 1, "dirt"); v.where((-10, top - 1, -8, 10, top - 1, 8), lambda X, Y, Z: (X / 10.5) ** 2 + (Z / 8.5) ** 2 < 1, "grass_block"); v.where((-10, top, -8, 10, top + 9, 8), lambda X, Y, Z: X == X, AIR)
    cottage(v, 0, top, -3, "spruce", "mangrove"); tree(v, -7, 2, "oak", 5, top); tree(v, 7, 2, "cherry", 5, top)
    # A cellar in the shell, and a ladder down behind the leg.
    v.where((-12, y + 1, -10, 12, y + 6, 10), lambda X, Y, Z: (X / 11) ** 2 + (Z / 9) ** 2 < 1, AIR); v.where((-12, y, -10, 12, y, 10), lambda X, Y, Z: (X / 11) ** 2 + (Z / 9) ** 2 < 1, "spruce_planks")
    g = v.ground_at(0, 18) + 1; v.box(0, g - 1, 17, 0, y, 17, "stripped_spruce_log"); v.ladder(0, 18, g, y, "south"); v.box(-1, y, 8, 1, y, 17, "spruce_planks"); v.box(-1, y + 1, 7, 1, y + 3, 18, AIR)
    v.box(-4, y + 1, 5, -4, top - 1, 5, "stripped_spruce_log"); v.box(-4, y + 1, 6, -4, top + 1, 6, AIR); v.ladder(-4, 6, y + 1, top - 1, "south")
    v.set(5, y + 1, 5, "lantern"); v.set(-7, y + 1, -3, "lantern"); v.set(4, top, 2, "lantern")
    v.chest(8, y + 1, 0, "west", "rich", hoard=True); v.chest(-2, top, -4, "east", "home"); v.book(0, y + 1, -7, "south")
    return 0, g, 20


@marvel("crab", "the Crab in the Castle", 26, "shore", depth=(0, 14), slope=12, rise=55, down=6, weight=1.8,
        hint="The keep on the shore {way} of here isn't where it was last week. Mind the front of it.",
        book=("Letter to the Lord", "the Castellan", [
            "My lord. I regret to report the loss of the castle.",
            "It was not taken by storm, by siege, or by treachery. It was taken by a crab. It tried the chapel first, and found it small.",
            "The garrison have stayed aboard. We're quite comfortable. We believe that we are on our way to visit you."]))
def crab(v, r):
    v.clear(24)
    G = max(v.level(10), SEA)
    y = G + 4
    red = Mix("red_terracotta*4 orange_terracotta*2 red_concrete")
    v.ball(3, y + 1, 0, 9, red, ry=5, rz=8.6); v.ball(3, y - 1.5, 0, 8.4, "orange_terracotta", ry=2.6, rz=8)
    for s in (-1, 1):
        for k, (dx, L) in enumerate(((7, 15), (2, 17), (-3, 16))):
            a, b = dx + (k == 0) * 6 - (k == 2) * 6, s * L; v.tube(curve([(dx, y, s * 6), (dx + (a - dx) * .5, y + 7, s * L * .62), (a, y + 2, b), (a + (a - dx) * .1, v.ground_at(round(a), b) - 1, b + s)]), lambda t: 1.9 - 1.1 * t, red)
        big = 1.35 if s > 0 else 1
        C = curve([(9, y + 1, s * 6), (15, y + 3, s * 11), (19, y + 5, s * 7)]); v.tube(C, 1.8, red); x, z = 20, s * 6
        v.ball(x, y + 6, z, 3.8 * big, red, ry=2.7 * big, rz=3 * big); v.tube(curve([(x + 1, y + 8, z), (x + 3.4 * big, y + 10, z), (x + 5, y + 7.4, z - s)]), 1.1 * big, red); v.tube(curve([(x + 1, y + 5, z), (x + 4, y + 4.6, z), (x + 5, y + 6, z - s)]), .9 * big, red)
        v.tube([(9, y + 4, s * 2.4), (12, y + 9, s * 3)], .6, red); v.ball(12, y + 10, s * 3, 1.3, "black_concrete"); v.set(13, y + 11, s * 3, "white_concrete")
    # The shell: a whole keep, worn at an angle.
    F = Frame(-5, y + 2, 0, 0, r.f(9, 13), r.f(-4, 4))
    wall = Mix("stone_bricks*6 mossy_stone_bricks*2 cracked_stone_bricks*1.4 andesite")

    def keep(put, U, H, S):
        w = np.maximum(np.abs(U), np.abs(S)); m = (np.floor(U / 2) + np.floor(S / 2)) % 2 == 0
        put((w < 8.5) & (H > -4) & (H < 22), wall); put((w < 9.5) & (H >= 20) & (H < 22), wall); put((w < 9.5) & (w > 8.3) & (H >= 22) & (H < 24) & m, wall); put((w < 7) & (H > 0) & (H < 6.4), AIR); put((w < 7) & (H > 7.5) & (H < 13.4), AIR); put((w < 7) & (H > 14.5) & (H < 20.4), AIR)
        for h in (3, 10, 17): put((w > 6.8) & (w < 8.6) & (np.minimum(np.abs(U), np.abs(S)) < .8) & (H > h - 1) & (H < h + 1.4), "light_blue_stained_glass")
        for a in (-1, 1):
            for b in (-1, 1): d = np.hypot(U - a * 8.5, S - b * 8.5); put((d < 3.2) & (H > 6) & (H < 27), wall); put((d < 3.8 * np.clip((34 - H) / 7, 0, 1)) & (H >= 27), "dark_prismarine")
    v.solid(F, (-13, -4, -13), (13, 35, 13), keep)
    fl = [F.cell(0, h, 0)[1] for h in (0.6, 8.1, 15.1, 22.4)]
    for q in fl[:3]: v.where((-14, q - 1, -7, 5, q - 1, 7), lambda X, Y, Z: (np.abs(X + 5 + (q - y) * .2) < 6) & (np.abs(Z) < 6), "spruce_planks", only=lambda a: a >= 0); v.where((-14, q, -6, 5, q + 3, 6), lambda X, Y, Z: np.abs(X + 5 + (q - y) * .2) < 5.6, AIR)
    lx = -8; v.box(lx, fl[0], -4, lx, fl[3] - 1, -4, "stripped_spruce_log"); v.box(lx, fl[0], -3, lx, fl[3] + 1, -3, AIR); v.ladder(lx, -3, fl[0], fl[3] - 1, "south")
    v.box(-6, fl[0], 6, -4, fl[0] + 2, 12, AIR); v.box(-6, fl[0] - 1, 6, -4, fl[0] - 1, 11, "spruce_planks"); g = max(SEA + 1, v.ground_at(-5, 13) + 1); v.box(-5, g - 2, 12, -5, fl[0] - 1, 12, "stripped_spruce_log"); v.ladder(-5, 13, g, fl[0] - 1, "south"); v.box(-5, fl[0], 12, -5, fl[0] + 2, 13, AIR); v.box(-6, g - 1, 13, -4, g - 1, 15, "spruce_planks"); v.box(-6, g, 14, -4, g + 2, 15, AIR)
    for q in fl[:3]: v.set(-4, q, 4, "lantern")
    v.chest(-6, fl[2], 3, "north", "rich", hoard=True); v.chest(-3, fl[1], -3, "south", "barracks"); v.book(-4, fl[1], 3, "north")
    return -5, g, 15


@marvel("serpent", "the Knots in the Water", 40, "sea", depth=(6, 45), rise=45, down=4, weight=1.7,
        hint="{way} of here, a day out, there are five green bridges with nothing on either end of them. Don't tie up to one.",
        book=("Soundings", "Pilot Bree", [
            "By the mark, seven. By the deep, nine. By the mark, eye.",
            "We rowed under the first arch, and under the second, and it was Tolly who said that they were warm.",
            "It was asleep. I'm sure that it was asleep. I have written down where it is, so that nobody shall ever go there, and I see now that that was foolish."]))
def serpent(v, r):
    skin, belly = Mix("dark_prismarine*4 prismarine_bricks*3 warped_planks*2 green_concrete"), "lime_terracotta"
    P, x = [(-37, SEA - 8, 6), (-34, SEA + 5, 5), (-31, SEA + 9, 3)], -31
    n, bump = 0, r.i(0, 1)
    for k in range(5):
        h = (7, 11, 15, 12, 0)[k]; z = 7 * math.sin(k * 1.5 + 1)
        if k < 4: P += [(x + 5, SEA - 8, z), (x + 11, SEA + h, z * .5)]; x += 11.5
    P += [(18, SEA - 7, 2), (24, SEA + 4, 0), (26, SEA + 16, 0), (31, SEA + 22, 0)]
    C = curve(P, .7); N = len(C)
    v.tube(C, lambda t: 1 + 3.1 * min(1, t * 3.2), skin); v.tube(C + (0, -2.6, 0), lambda t: .5 + 1.2 * min(1, t * 3), belly, only=lambda q: ~is_air[q])
    for i in range(12, N - 8, 6): t = min(1, i / N * 3.2); v.tube([C[i] + (0, 2 + 2.6 * t, 0), C[i] + (-1, 4 + 3 * t, 0)], .6, "orange_terracotta", only=lambda q: is_air[q] | is_fluid[q])
    hy = SEA + 23
    v.ball(33, hy, 0, 5, skin, ry=3.6, rz=4); v.where((33, hy - 1, -3, 40, hy + 1, 3), lambda X, Y, Z: np.abs(Z) < 3.6 - (X - 33) * .3, skin); v.where((33, hy - 4, -3, 39, hy - 3, 3), lambda X, Y, Z: np.abs(Z) < 3.2 - (X - 33) * .3, skin); v.where((34, hy - 2, -2, 39, hy - 2, 2), lambda X, Y, Z: X == X, AIR)
    for s in (-1, 1): v.ball(35, hy + 2, s * 3, 1.2, "ochre_froglight"); v.set(36, hy + 2, s * 4, "black_concrete"); [v.set(q, hy - 2, s * 2, "pointed_dripstone[vertical_direction=down,thickness=tip]") for q in (36, 38)]; v.tube([(31, hy + 3, s * 2), (26, hy + 7, s * 4)], lambda t: 1 - .6 * t, "bone_block")
    # A rock to land on, with what is left of a boat, and rungs that somebody very brave has driven in.
    v.where((16, SEA - 30, 6, 34, SEA + 1, 22), lambda X, Y, Z: np.hypot(X - 25, Z - 14) < 7 + (SEA - Y) * .35 - (Y > SEA) * 1.6, Mix("stone*4 cobblestone*2 mossy_cobblestone andesite"), only=lambda q: is_fluid[q] | is_air[q])
    v.box(24, SEA + 1, 5, 26, SEA + 1, 9, "spruce_planks"); g = SEA + 2
    v.box(24, SEA + 2, 4, 26, SEA + 5, 13, AIR); v.box(27, g, 4, 27, hy - 5, 4, "stripped_spruce_log"); v.ladder(27, 5, g, hy - 5, "south"); v.box(26, g - 1, 5, 28, g - 1, 8, "spruce_planks"); v.box(26, g, 5, 26, g + 3, 8, AIR)
    v.box(26, hy - 5, 2, 29, hy - 5, 4, "spruce_planks", only=lambda q: is_air[q]); v.set(27, hy - 5, 5, "ladder[facing=south]"); v.box(26, hy - 4, 3, 29, hy - 2, 5, AIR)
    v.ball(32, hy, 0, 3.4, AIR, ry=2.4, rz=2.6); v.box(28, hy - 4, 1, 31, hy - 1, 4, AIR); v.box(28, hy - 5, 0, 31, hy - 5, 4, "spruce_planks"); v.box(29, hy - 3, 0, 31, hy - 3, 2, "spruce_planks"); v.box(29, hy - 2, 0, 31, hy, 2, AIR); v.box(28, hy - 4, 2, 28, hy - 4, 3, "spruce_planks"); v.box(28, hy - 3, 2, 28, hy, 3, AIR)
    v.chest(33, hy - 2, 0, "west", "rich", hoard=True); v.set(33, hy - 3, 0, "spruce_planks"); v.set(25, SEA + 2, 18, "lantern"); v.chest(22, SEA + 2, 15, "east", "common"); v.book(26, SEA + 2, 16, "north")
    return 25, SEA + 2, 13


@marvel("eye", "the Eye in the Hill", 28, "flat", None, 14, rise=36, down=14, weight=1.6,
        hint="You'll feel it before you see it, {way} of here. It has seen you already.",
        book=("What It Saw", "a Shepherd", [
            "It opened on a Tuesday. It looked at the sheep, and then it looked at me, and then it looked at the sheep again.",
            "I've since found that you can walk in by the black part. It doesn't seem to mind. It waters a little.",
            "There is a small chair in there, at the back, facing out. It was still warm."]))
def eye(v, r):
    v.clear(26)
    G = v.level(12)
    n = noise(r, (57, 57), 7, 2)
    soil = v.soil() if hasattr(v, "soil") else "grass_block"
    for x in range(-26, 27):                                   # a hill for it to be in
        for z in range(-24, 15):
            h = 23 * (1 - (x / 25.0) ** 2 - ((z + 6) / 19.0) ** 2) + 2 * n[x + 28, z + 28]; g = v.ground_at(x, z)
            if G + h > g and h > 0: v.box(x, g, z, x, int(G + h) - 1, z, Mix("dirt*3 stone*2 coarse_dirt")); v.set(x, int(G + h), z, soil)
    cy, cz, R = G + 9, 2, 11
    iris = r.pick([("lime_concrete", "green_concrete", "emerald_block"), ("light_blue_concrete", "blue_concrete", "lapis_block"), ("orange_concrete", "brown_concrete", "raw_gold_block"), ("purple_concrete", "magenta_concrete", "amethyst_block")])
    lid = lambda x: 8.6 * math.sqrt(max(0, 1 - (x / 14.0) ** 2))
    for x in range(-14, 15): v.box(x, int(cy - lid(x) * .8), cz + 4, x, int(cy + lid(x)), 18, AIR, only=lambda q: q != -1)
    v.ball(0, cy, cz, R, Mix("smooth_quartz*5 white_concrete*4")); front = lambda X, Y, Z: (Z > cz + 6)
    v.where((-R, cy - R, cz + 6, R, cy + R, cz + R + 1), lambda X, Y, Z: np.hypot(X, Y - cy) < 6.4, Mix(f"{iris[0]}*4 {iris[1]}*3 {iris[2]}"), only=lambda q: ~is_air[q]); v.where((-R, cy - R, cz + 6, R, cy + R, cz + R + 1), lambda X, Y, Z: (np.hypot(X, Y - cy) < 7.1) & (np.hypot(X, Y - cy) > 5.9), "black_concrete", only=lambda q: ~is_air[q])
    for _ in range(9):
        a = r.pick([r.f(-.5, .5), r.f(2.7, 3.6)]); v.tube([(8 * math.cos(a), cy + 8 * math.sin(a), cz + 7.6), (10.6 * math.cos(a), cy + 8 * math.sin(a), cz + 3)], .4, "red_concrete", only=lambda q: ~is_air[q])
    v.where((-3, cy - 3, cz + 5, 3, cy + 3, cz + R + 2), lambda X, Y, Z: np.hypot(X, Y - cy) < 2.9, "black_concrete"); v.ball(3.4, cy + 3.4, cz + 9, 1.4, "sea_lantern")
    for s, k in ((1, 1), (-1, .8)):                                             # lids and lashes
        L = [(x, cy + s * lid(x) * k + s * .6, cz + 10.5 - abs(x) * .42) for x in range(-14, 15)]; v.tube(L, 1.7, Mix("pink_terracotta*3 terracotta*2 white_terracotta"))
        if s > 0: [v.tube(curve([L[i], np.array(L[i]) + (.12 * (i - 14), 3, 3), np.array(L[i]) + (.4 * (i - 14), 6, 4)]), .6, "black_wool") for i in range(3, 27, 3)]
    # In by the pupil.
    v.ball(0, cy, cz, 8, AIR); v.where((-8, cy - 4, cz - 8, 8, cy - 3, cz + 8), lambda X, Y, Z: X ** 2 + (Z - cz) ** 2 < 58, "smooth_quartz"); f = cy - 2
    v.box(-1, f, cz + 5, 1, f + 2, cz + 13, AIR); v.box(-1, f - 1, cz + 5, 1, f - 1, cz + 11, "black_concrete"); v.steps(0, cz + 12, 0, 1, f, Mix("stone_bricks mossy_stone_bricks"))
    v.ball(0, cy + 7, cz, 1.4, "pearlescent_froglight"); v.box(-1, f, cz - 20, 1, f + 2, cz - 6, AIR); v.box(-1, f - 1, cz - 20, 1, f - 1, cz - 6, "red_terracotta"); v.where((-3, f - 2, cz - 20, 3, f + 4, cz - 8), lambda X, Y, Z: (np.hypot(X, Y - f - 1) < 3.6) & (np.hypot(X, Y - f - 1) > 2.3), Mix("pink_terracotta*3 red_terracotta*2"))
    v.box(-5, f - 1, cz - 24, 5, f + 5, cz - 15, Mix("pink_terracotta*2 red_terracotta*2 terracotta")); v.box(-4, f, cz - 23, 4, f + 4, cz - 16, AIR); v.box(-1, f, cz - 16, 1, f + 2, cz - 14, AIR)
    v.set(0, f, cz + 2, "dark_oak_stairs[facing=north]"); v.set(-3, f, cz - 17, "soul_lantern"); v.set(3, f, cz - 22, "soul_lantern")
    v.chest(0, f, cz - 22, "south", "rich", hoard=True); v.book(3, f, cz, "west"); v.chest(-3, f, cz - 20, "east", "crypt")
    return 0, v.level(2, 0, 25), 25


@marvel("duck", "the Duck", 22, "sea", depth=(5, 60), rise=40, down=2, weight=1.5,
        hint="There is a duck {way} of here. I don't wish to say more than that. You'll know.",
        book=("Ship's Log, the Duck", "Captain Mabel Orr", [
            "Fair wind. All well. Passing vessels stare.",
            "We were boarded by pirates at noon. They looked at the deck, and at the beak, and at one another, and then they left, and I believe that one of them was crying.",
            "She has never sunk. She has tipped over eleven times, and each time she's come up smiling."]))
def duck(v, r):
    yel = Mix("yellow_concrete*7 yellow_wool*2"); S = SEA
    v.ball(-2, S + 5, 0, 13, yel, ry=8, rz=10.5); v.ball(7, S + 18, 0, 7.6, yel, ry=7.2, rz=7.2); v.tube([(5, S + 10, 0), (7, S + 15, 0)], 5, yel)
    v.tube(curve([(-12, S + 8, 0), (-16, S + 12, 0), (-17, S + 15, 0)]), lambda t: 4 - 2.8 * t, yel)
    v.where((12, S + 14, -5, 20, S + 18, 5), lambda X, Y, Z: ((X - 12) / 7.5) ** 2 + (Z / 4.6) ** 2 < 1, "orange_concrete", only=lambda q: is_air[q]); v.where((13, S + 16, -5, 20, S + 16, 5), lambda X, Y, Z: X > 12, "black_concrete", only=lambda q: q == B("orange_concrete"))
    for s in (-1, 1): v.ball(12, S + 21, s * 4.6, 1.6, "black_concrete"); v.set(14, S + 22, s * 5, "sea_lantern"); v.ball(-4, S + 7, s * 9.6, 6.6, Mix("yellow_wool*3 orange_concrete*.2"), ry=3.4, rz=2)
    v.cyl(6, 0, 6, S + 24, S + 24, "blue_concrete"); v.cyl(6, 0, 3.8, S + 25, S + 28, "white_concrete"); v.cyl(6, 0, 3.8, S + 25, S + 25, "blue_concrete"); v.set(10, S + 26, 0, "gold_block")                       # her captain's hat
    # Aboard: hold, cabin, and bridge behind the eyes.
    v.ball(-2, S + 5, 0, 11, AIR, ry=6.2, rz=8.6); v.where((-14, S - 2, -10, 10, S + 1, 10), lambda X, Y, Z: ((X + 2) / 11.6) ** 2 + (Z / 9.2) ** 2 < 1, "birch_planks"); f = S + 2
    v.ball(7, S + 18, 0, 6, AIR, ry=5.8, rz=5.8); v.cyl(7, 0, 5.4, S + 15, S + 15, "birch_planks"); b = S + 16
    v.box(5, f, -1, 5, b - 1, -1, "stripped_birch_log"); v.box(5, f, 0, 5, b + 1, 0, AIR); v.ladder(5, 0, f, b - 1, "south")
    for z in (-4, 4): v.disk((12, S + 21, z), 1.2, "black_stained_glass", (1, 0, 0), .6)
    v.box(-3, f, 6, -1, f + 2, 14, AIR); v.box(-3, f - 1, 6, -1, f - 1, 14, "birch_planks"); v.box(-5, S, 11, 1, S, 15, "birch_planks"); v.box(-5, S + 1, 12, 1, S + 4, 15, AIR); v.box(-3, S + 1, 12, -1, S + 1, 12, "birch_planks"); v.box(-3, S + 1, 11, -1, S + 1, 11, "birch_planks")
    v.set(-7, f, 0, "red_bed[facing=west,part=head]"); v.set(-6, f, 0, "red_bed[facing=west,part=foot]"); v.set(-4, f, -6, "smoker"); v.set(0, f, -6, "crafting_table"); v.set(-8, f, 3, "lantern"); v.set(3, f, 4, "lantern"); v.set(8, b, 3, "lantern"); v.set(10, b, 0, "oak_trapdoor[half=top]")
    v.chest(8, b, -3, "south", "rich", hoard=True); v.chest(-9, f, -2, "east", "home"); v.book(9, b, 1, "west")
    return -2, S + 1, 14


@marvel("submarine", "the Nautical Mistake", 34, "flat", None, 12, rise=30, down=10, weight=1.7,
        hint="A great iron fish lies {way} of here with a man's bed in it. How it got so far from the sea is a question for the man.",
        book=("Captain's Log, Deep Voyager", "Captain Aurel Finch", [
            "We dived at dawn. It is very dark down here, and curiously dry.",
            "Day 12. We've seen no fish. We have seen a cow.",
            "I put it to the crew that we may have dived in the wrong direction. The navigator is in tears. I have ordered tea, and full speed ahead."]))
def submarine(v, r):
    v.clear(32)
    G = v.level(12)
    F = Frame(0, G + 5, 0, 0, r.f(3, 6), r.pick([-1, 1]) * r.f(5, 10))
    n = noise(r, (75, 40), 6)
    skin = r.pick([Mix("waxed_copper_block*3 waxed_cut_copper*3 waxed_exposed_cut_copper"), Mix("waxed_weathered_cut_copper*3 waxed_weathered_copper*3 waxed_oxidized_copper"), Mix("iron_block*3 light_gray_concrete*4 gray_concrete")])
    prof = lambda U: 7 * np.sqrt(np.clip(1 - (np.abs(U) / 29.5) ** 3, 0, 1))
    for x in range(-31, 32):                                       # the trench she ploughed, and the lip in front of her nose
        for z in range(-11, 12):
            g = v.ground_at(x, z); q = abs(z) + n[x + 34, z + 16] * 1.4
            if q < 8.6 and x < 27: v.box(x, g - 2, z, x, g + 3, z, AIR); v.box(x, g - 4, z, x, g - 3, z, "coarse_dirt")
            elif q < 11: v.box(x, g + 1, z, x, g + r.i(1, 2), z, Mix("coarse_dirt*3 dirt*2 gravel"))

    def hull(put, U, H, S):
        d = np.hypot(H, S); R = prof(U)
        put(d < R, skin); put((d < R) & (np.abs((U + 30) % 10 - 5) < .6), "polished_deepslate"); put(d < R - 1.3, AIR); put((d < R - 1.2) & (H < -2.6), "dark_oak_planks"); put((d < R - 1.2) & (np.abs(np.abs(U) - 9.5) < .6), "polished_deepslate"); put((np.abs(S) < 1) & (np.abs(np.abs(U) - 9.5) < 1) & (H > -2.6) & (H < 1), AIR)
        for u in (-20, -5, 5, 16): put((d < R + .5) & (d > R - 1.5) & (np.hypot(U - u, H - .5) < 1.8) & (np.abs(S) > 3), "light_blue_stained_glass")
        put((np.hypot(U - 23, H - 1) < 2.7) & (np.abs(S) > 2) & (d < R + .7) & (d > R - 1.6), "ochre_froglight"); put((np.abs(U) < 5.5) & (np.abs(S) < 3 * np.sqrt(np.clip(1 - (U / 5.6) ** 2, 0, 1))) & (H > 5) & (H < 12), skin); put((np.abs(U) < 3.6) & (np.abs(S) < 1.4) & (H > 4) & (H < 11), AIR)
        put((np.abs(S) < .6) & (H > 5) & (H < 9 - np.abs(U + 18) * .5) & (np.abs(U + 18) < 7), "gold_block"); put((np.abs(H) < .6) & (np.abs(S) < 13 - np.maximum(0, U + 20) * 1.2) & (U > -24) & (U < -17) & (d > 4), "gold_block"); put((np.abs(S) < .6) & (np.abs(H) < 9) & (U > -29) & (U < -25) & (d > 2), "gold_block")
    v.solid(F, (-30, -14, -14), (31, 13, 14), hull)
    for k in range(4): a = k * math.pi / 2 + .5; v.tube([F.at(-30.5, 0, 0), F.at(-30.5, 5 * math.sin(a), 5 * math.cos(a))], 1, "gold_block")
    v.tube([F.at(2, 9, 0), F.at(2, 16, 0), F.at(5, 16, 0)], .9, "gold_block"); v.tube(curve([F.at(28, 3, 0), F.at(31, 1, 0), F.at(30, -4, 0)]), .6, "bone_block")
    # A plate has come off amidships.
    e = F.cell(0, -2, 6); s = 1
    v.solid(F, (-1.6, -2.5, 3), (1.6, 1.4, 12), lambda put, U, H, S: put(U == U, AIR)); f = e[1]; v.box(-1, f - 1, 5, 1, f - 1, 7, "dark_oak_planks"); v.steps(0, 8, 0, 1, f, "gravel") if f > v.ground_at(0, 9) else None
    for k in range(8): g = v.ground_at(0, 7 + k); q = f + k; v.box(-1, q, 7 + k, 1, q + 3, 7 + k, AIR) if g >= q else None; v.box(-1, q - 1, 7 + k, 1, q - 1, 7 + k, "gravel") if g >= q else None
    for u in (-15, -4, 5, 15): x, y, z = F.cell(u, 0, -3); v.set(x, v.down(x, y, z), z, "lantern")
    b = F.cell(-15, -2, 1); y = v.down(b[0], b[1] + 2, b[2]); v.set(b[0], y, b[2], "red_bed[facing=west,part=foot]"); v.set(b[0] - 1, y, b[2], "red_bed[facing=west,part=head]")
    for u in range(12, 20, 2): x, y, z = F.cell(u, 0, 3); v.set(x, v.down(x, y, z), z, r.pick(["waxed_copper_bulb[lit=true]", "blast_furnace[lit=true,facing=north]", "cauldron", "waxed_copper_bulb[lit=true]"]))
    v.chest(*F.at(20, -1, 0), "west", "rich", hoard=True); v.chest(*F.at(-18, -1, -2), "south", "home"); v.book(*F.at(14, -1, -2), "west")
    return 0, v.level(2, 0, 20), 21


@marvel("anchor", "the Anchor of Something", 24, "flat", None, 13, rise=125, down=6, weight=1.6,
        hint="An anchor lies {way} of here, with its chain going straight up. We have looked. It does go straight up.",
        book=("Harbor Dues", "Harbormistress", [
            "To the vessel moored above. You've been here for eighty-one years. Dues: forty thousand and six.",
            "I climbed up to deliver this by hand. There was a deck, and washing on a line, and someone had left a cup of tea.",
            "I've drunk the tea. I am crossing off the forty thousand. You still owe the six."]))
def anchor(v, r):
    v.clear(22)
    G = v.level(9)
    iron, D = Mix("polished_deepslate*4 deepslate_tiles*2 iron_block*.4"), Mix("polished_blackstone*3 deepslate_tiles*2")
    n = noise(r, (45, 45), 5)
    for x in range(-17, 18):
        for z in range(-9, 10):
            d = math.hypot(x / 17, z / 9) + n[x + 20, z + 20] * .1; g = v.ground_at(x, z)
            if d < .8: v.box(x, g - 1, z, x, g + 2, z, AIR); v.set(x, g - 2, z, "coarse_dirt")
            elif d < 1.1: v.set(x, g + 1, z, "coarse_dirt")
    v.tube([(0, G - 2, 0), (0, G + 24, 0)], 2, iron); v.tube(curve([(-15, G + 10, 0), (-12, G + 2, 0), (0, G - 2, 0), (12, G + 2, 0), (15, G + 10, 0)]), 2.1, iron); v.tube([(-9, G + 20, 0), (9, G + 20, 0)], 1.4, Mix("stripped_dark_oak_wood")); [v.ball(s * 9, G + 20, 0, 2, "gold_block") for s in (-1, 1)]
    for s in (-1, 1): v.where((s * 15 - 4, G + 8, -3, s * 15 + 4, G + 16, 3), lambda X, Y, Z: (np.abs(X - s * 15 + s * (Y - G - 8) * .2) < 4 - (Y - G - 8) * .5) & (np.abs(Z) < 1.6), iron)
    v.hoop((0, G + 27, 0), 3, 1, iron, (0, 0, 1))
    y, k, H = G + 31, 0, r.i(82, 92)
    while y < G + H: v.hoop((0, y + 1, 0), 3.4, .95, D, (1, 0, 0) if k % 2 == 0 else (0, 0, 1)); y += 5; k += 1
    top = y
    cloud, m = Mix("white_wool*6 snow_block*4 white_stained_glass*.6"), noise(r, (49, 49), 7, 2)
    for x in range(-22, 23):
        for z in range(-20, 21):
            d = math.hypot(x / 21, z / 17) + m[x + 24, z + 24] * .2
            if d < 1: v.box(x, top - 1 - int(4 * (1 - d) ** .6), z, x, top - 1, z, cloud)
    # What it is tied to: a jetty, a capstan, a hut, and the washing.
    v.box(-3, top - 1, -3, 3, top - 1, 14, "spruce_planks"); v.cyl(0, 0, 2, top, top + 3, "stripped_dark_oak_wood"); v.cyl(0, 0, 2.5, top + 4, top + 4, "gold_block"); [v.tube([(0, top + 3, 0), (5 * math.cos(a), top + 3, 5 * math.sin(a))], .4, "stripped_spruce_log") for a in (0, 1.57, 3.14, 4.71)]
    cottage(v, -11, top, -2, "spruce", "dark_oak"); [v.box(x, top, -8, x, top + 4, -8, "spruce_fence") for x in (4, 14)]; [v.box(x, top + 2, -8, x, top + 3, -8, f"{r.pick(['red', 'white', 'blue', 'yellow'])}_wool") for x in (6, 8, 10, 12)]; v.box(5, top + 4, -8, 13, top + 4, -8, "spruce_fence"); v.box(11, top, 3, 11, top, 3, "spruce_slab[type=top]"); v.set(11, top + 1, 3, "flower_pot"); v.set(13, top, 3, "spruce_stairs[facing=east]")
    g = v.ground_at(0, 5) - 1; v.box(0, g - 1, 4, 0, top - 1, 4, "stripped_spruce_log"); v.box(0, g, 5, 0, top + 2, 5, AIR); v.ladder(0, 5, g, top - 1, "south")
    for q in range(g + 14, top - 6, 16): v.box(-1, q, 4, 1, q, 7, "spruce_planks", only=lambda a: is_air[a]); v.set(0, q, 5, "ladder[facing=south]"); v.box(-1, q + 1, 6, 1, q + 3, 7, AIR); v.set(1, q + 1, 7, "lantern")
    v.chest(-13, top, -2, "east", "rich", hoard=True); v.book(9, top, 5, "north"); v.chest(12, top, -4, "south", "home")
    return 0, v.level(2, 0, 14), 15


@marvel("inverted", "the Pyramid on Its Point", 28, "flat", ("desert", "badlands", "savanna", "plains"), 12, rise=60, down=8, weight=1.6,
        hint="A pyramid stands {way} of here. The architect was told to put the big part at the bottom. The architect was an artist.",
        book=("In Defense of My Design", "Architect Senbi", [
            "They said that it would fall. I said, when?",
            "They could not give me a date.",
            "The king is buried on the top floor, nearest the sun, as he had asked. The robbers dug underneath for a hundred years. I used to bring them water."]))
def inverted(v, r):
    v.clear(20)
    G, N = v.level(6), 24
    y = G + 5
    stone, trim = r.pick([(Mix("sandstone*5 smooth_sandstone*2 cut_sandstone*2"), "chiseled_sandstone"), (Mix("red_sandstone*5 smooth_red_sandstone*2 cut_red_sandstone*2"), "chiseled_red_sandstone")])
    v.cyl(0, 0, 5, G - 3, G - 1, stone); v.cyl(0, 0, 3, G, G, "gold_block")
    H = 26
    for h in range(H): q = 1 + int(h * (N - 1) / H); v.box(-q, y + h, -q, q, y + h, q, stone)
    for s in (-1, 1):
        for h in range(H): q = 1 + int(h * (N - 1) / H); [v.set(s * q, y + h, k * q, trim) for k in (-1, 1)]
    top = y + H
    v.box(-N, top, -N, N, top, N, stone); v.shell(-N, top + 1, -N, N, top + 1, N, trim); v.box(-N + 1, top, -N + 1, N - 1, top, N - 1, Mix("grass_block*5 sand*2 moss_block"))
    for _ in range(8): x, z = r.i(-N + 4, N - 4), r.i(-N + 4, N - 4); tree(v, x, z, "jungle" if r.ch(.5) else "acacia", r.i(5, 8), top + 1) if max(abs(x), abs(z)) > 9 else None
    v.box(-4, top + 1, -4, 4, top + 1, 4, stone); v.box(-4, top + 2, -4, 4, top + 6, 4, stone); v.box(-3, top + 1, -3, 3, top + 5, 3, AIR); v.box(-3, top, -3, 3, top, 3, trim); v.box(-1, top + 1, 4, 1, top + 3, 4, AIR); v.box(-1, top + 1, 5, 1, top + 1, 5, AIR); [v.box(-3 + k, top + 7 + k, -3 + k, 3 - k, top + 7 + k, 3 - k, "gold_block" if k > 1 else stone) for k in range(4)]
    # Up through the point: a shaft, three chambers, each larger than the last.
    v.box(0, G - 1, -1, 0, top, -1, stone); v.box(0, G, 0, 0, top, 0, AIR); v.ladder(0, 0, G, top, "south")
    v.box(0, G, 1, 0, G + 1, 4, AIR); v.box(-1, G, -2, 1, y, -1, stone)
    for q0, w, h in ((y + 7, 3, 4), (y + 13, 8, 4), (y + 19, 13, 5)):
        v.box(-w, q0, -w, w, q0 + h - 1, w, AIR); v.box(-w, q0 - 1, -w, w, q0 - 1, w, trim if w == 3 else stone); v.box(0, q0 - 1, -1, 0, q0 + h, -1, stone); v.box(0, q0 - 1, 0, 0, q0 + h, 0, "ladder[facing=south]")
        for a, b in ((w - 1, w - 1), (1 - w, w - 1), (w - 1, 1 - w), (1 - w, 1 - w)): v.set(a, q0, b, "lantern")
        if w > 3: [v.box(a, q0, b, a, q0 + h - 1, b, trim) for a in (-w + 3, w - 3) for b in range(-w + 3, w, 5)]
    q0 = y + 19
    v.box(8, q0, -1, 10, q0, 1, "gold_block"); v.box(9, q0 + 1, 0, 9, q0 + 1, 0, "red_terracotta"); v.chest(9, q0, 4, "west", "rich", hoard=True); v.chest(-6, y + 13, 5, "east", "crypt"); v.book(5, y + 13, 2, "west"); v.ctx.suspicious(v, -9, q0 - 1, 6); v.ctx.spawner(v, -9, q0, -7, "crypt", .6)
    return 0, v.level(2, 0, 8), 9


@marvel("nest", "the Nest", 24, "flat", None, 15, rise=70, down=8, weight=1.5,
        hint="If you find a feather {way} of here that you can't lift, go home.",
        book=("Field Notes", "Ornithologist Quill", [
            "Eggs: three. Shells: the thickness of a door. I knocked. Something knocked back.",
            "The mother returned at dusk. I don't have a word for the size of her. The stars went out along one side, and then they came on again.",
            "One has hatched. It has looked at me, and it has said, quite distinctly, 'Mama.' I shall need a much larger notebook."]))
def nest(v, r):
    v.clear(20)
    G, H = v.level(9), r.i(34, 42)
    n = noise(r, (41, 41), 5, 2)
    rock = Mix("stone*5 andesite*3 tuff*1.4 mossy_cobblestone*.8")
    for h in range(-6, H): v.where((-15, G + h, -15, 15, G + h, 15), lambda X, Y, Z: np.hypot(X, Z) < 6.5 + 7 * (1 - min(1, max(0, h) / (H * .8))) ** 2 + 2.2 * n[(X + 20) , (Z + 20)] * math.cos(h * .21) + (h > H - 7) * (h - H + 7) * .5, rock)
    y = G + H
    for k in range(230):                                        # logs, laid any way round
        a, d = r.f(0, 6.28), r.f(9, 13.5); q = np.array([d * math.cos(a), y - 2 + (d - 8) * .8 + r.f(-1, 1.4), d * math.sin(a)]); t = a + math.pi / 2 + r.f(-.6, .6); L = r.f(2, 5); e = np.array([math.cos(t), r.f(-.25, .25), math.sin(t)]) * L
        v.tube([q - e, q + e], .5, r.pick(["oak_wood", "spruce_wood", "stripped_oak_wood", "dark_oak_wood", "jungle_wood"]), only=lambda z: is_air[z])
    v.cyl(0, 0, 9.5, y - 1, y - 1, Mix("hay_block*4 moss_block*2 brown_wool*2 stripped_oak_wood")); v.cyl(0, 0, 8, y, y + 9, AIR)
    egg = r.pick(["light_blue_terracotta*5 brown_terracotta", "white_terracotta*5 brown_concrete*.7", "cyan_terracotta*4 yellow_terracotta*.6"])
    v.ball(-4, y + 3, -3, 3.2, Mix(egg), ry=4.2); v.ball(3, y + 3, -4, 3.2, Mix(egg), ry=4.2); v.ball(3, y + 1.6, 4, 3.4, Mix(egg), ry=4); v.ball(3, y + 1.6, 4, 2.5, AIR, ry=3.1); v.box(-1, y + 2, 0, 7, y + 7, 8, AIR); v.box(-1, y, 3, 0, y + 1, 5, AIR); v.box(0, y, 3, 1, y + 1, 5, AIR)
    f = curve([(-6, y, 5), (-3, y + 5, 7), (2, y + 11, 8)]); v.tube(f, .5, "smooth_quartz"); [v.tube([f[i], f[i] + (-2.4, 1.6, 0)], .5, "white_wool" if i % 3 else "orange_wool") for i in range(4, len(f), 1)]; [v.tube([f[i], f[i] + (1.6, 2.4, .5)], .5, "white_wool" if i % 3 else "orange_wool") for i in range(4, len(f), 1)]
    z = next(z for z in range(16, 5, -1) if all(v.air(0, q, z) for q in range(G + 12, y - 6)) is False or z == 6) + 1; g = v.ground_at(0, 15) + 1; z = 15
    v.box(0, g - 1, 14, 0, y + 5, 14, "stripped_spruce_log"); v.box(0, g, 15, 0, y + 8, 15, AIR); v.ladder(0, 15, g, y + 5, "south"); v.box(-1, y + 5, 9, 1, y + 5, 14, "spruce_planks"); v.box(-1, y + 6, 7, 1, y + 8, 15, AIR); v.box(0, y, 8, 0, y + 5, 8, "stripped_spruce_log"); v.box(0, y, 7, 0, y + 7, 7, AIR); v.ladder(0, 7, y, y + 5, "north"); v.set(1, y + 6, 13, "lantern")
    v.chest(3, y, 5, "west", "rich", hoard=True); v.book(-3, y, 2, "south"); v.chest(-6, y, 0, "east", "common"); v.set(6, y, 0, "lantern")
    return 0, g, 17


@marvel("wave", "the Wave That Stopped", 32, "flat", None, 12, rise=45, down=6, weight=1.7,
        hint="The sea came as far as {way} of here, once, and then it changed its mind. You can still see it changing.",
        book=("The Day of the Wave", "Schoolmaster Hale", [
            "It stood up over the town, and we stood under it, and I took the children's names, because it was nine o'clock.",
            "Then Perrin, who is six, put up her hand and said, 'Please stop.' And it did.",
            "Nobody knows how long it means to wait. She says good morning to it every day. We all do. It costs nothing to be polite."]))
def wave(v, r):
    v.clear(30)
    G = v.level(14)
    C = curve([(-20, -1, 0), (-14, 6, 0), (-7, 16, 0), (2, 25, 0), (11, 28, 0), (17, 25, 0), (18, 20, 0), (15, 17.5, 0)], 1); T = np.linspace(0, 1, len(C)); W = 27
    blue, deep, foam = Mix("light_blue_stained_glass*5 cyan_stained_glass*2 light_blue_concrete packed_ice*2"), Mix("blue_stained_glass*3 blue_ice*2 blue_concrete*2 packed_ice*2"), Mix("snow_block*4 white_wool*2 white_stained_glass*2")
    Yg, Zg = np.meshgrid(np.arange(-3, 33), np.arange(-26, 23), indexing="ij"); near = np.full(Yg.shape, 99.0); at = np.zeros(Yg.shape)
    for (a, b, _), t in zip(C, T): rad = 6.4 - 5 * t; d = np.hypot(Zg - a, Yg - b) - rad; at = np.where(d < near, t, at); near = np.minimum(near, d)
    for x in range(-W, W + 1):
        s = 1 - .42 * (abs(x) / W) ** 2 + .04 * math.sin(x * .7); o = 2.4 * math.sin(x * .22)
        for h in range(-2, 33):
            for z in range(-25, 23):
                a, b = int(round(h / s)) + 3, int(round((z - o) / s)) + 26
                if 0 <= a < 36 and 0 <= b < 49 and near[a, b] < 0 and (h >= 0 or v.air(x, G + h, z)): t = at[a, b]; v.set(x, G + h, z, foam if t > .8 or near[a, b] > -1 and t > .5 and r.ch(.35) else blue if near[a, b] > -2 or t > .55 else deep)
    for _ in range(50): x, z, h = r.i(-W, W), r.i(12, 25), r.i(8, 26); v.put(x, G + h, z, r.pick(["white_stained_glass", "snow_block", "light_blue_stained_glass"]))                 # drops, waiting
    for _ in range(11):                                        # fish who were passing
        x, h = r.i(-20, 20), r.i(5, 13); z = int(-17 + h * .95 + 2.4 * math.sin(x * .22)); c = r.pick(["orange_concrete", "yellow_concrete", "red_concrete", "pink_concrete"]); v.box(x - 1, G + h, z, x + 1, G + h, z, c); v.set(x - 2, G + h + 1, z, c); v.set(x - 2, G + h - 1, z, c); v.set(x + 1, G + h, z, "black_concrete")
    k = r.i(-8, 8); F = Frame(k, G + 29, 6 + 2.4 * math.sin(k * .22), 90, 16, 0)
    v.solid(F, (-6, -2, -3), (6, 3, 3), lambda put, U, H, S: (put((np.abs(S) < 2.6 * np.sqrt(np.clip(1 - (U / 6.4) ** 2, 0, 1))) & (H > -1.5) & (H < 1.4), "spruce_planks"), put((np.abs(S) < 1.7 * np.sqrt(np.clip(1 - (U / 5.4) ** 2, 0, 1))) & (H > -.5) & (H < 2.4), AIR))); v.tube([F.at(0, 0, 0), F.at(0, 9, 0)], .5, "stripped_spruce_log"); [v.box(k, F.cell(0, h, 0)[1], F.cell(0, h, 0)[2] - 1 - (8 - h) // 2, k, F.cell(0, h, 0)[1], F.cell(0, h, 0)[2] - 1, "white_wool") for h in range(3, 9)]
    # The town's one remaining house, and a cave bored through the foot of the wave.
    v.base(lambda X, Z: (np.abs(X + 8) < 7) & (np.abs(Z - 9) < 6), G - 1, "dirt", v.soil(), 9); cottage(v, -8, G, 8, "oak", "spruce"); v.box(6, G - 1, 5, 12, G - 1, 9, "stone_bricks"); [v.box(x, G, z, x, G + r.i(0, 3), z, "stone_bricks") for x in (6, 12) for z in range(5, 10)]
    v.box(1, G, -24, 3, G + 3, 6, AIR); v.box(1, G - 1, -24, 3, G - 1, 8, "packed_ice"); v.ball(2, G + 2, -10, 5, AIR, ry=4); v.box(-3, G - 1, -15, 7, G - 1, -5, "packed_ice"); v.box(-2, G, -14, 6, G + 1, -6, AIR); v.set(2, G + 6, -10, "sea_lantern"); v.set(5, G, -13, "sea_lantern")
    v.chest(-2, G, -10, "east", "rich", hoard=True); v.chest(-10, G, 8, "east", "home"); v.book(4, G, -7, "west")
    return 2, v.level(2, 2, 22), 23


@marvel("drill", "the Great Drill", 30, "flat", None, 13, rise=40, down=40, weight=1.6,
        hint="The clever people {way} of here made a machine to find out what was at the bottom. Ask yourself why there's only the machine.",
        book=("Depth Log", "Chief Borer Hask", [
            "10 fathoms: clay. 20 fathoms: stone. 30 fathoms: stone, but warmer.",
            "40 fathoms: a floor. Tiled. Rather nice.",
            "We've stopped the drill. We've wiped our boots. Somebody has got to go down and say sorry, and I'm the one who had the map upside down."]))
def drill(v, r):
    v.clear(28)
    G = v.level(12)
    F = Frame(0, G + 2, 0, 0, -r.f(48, 54), 0)                                  # u runs down and forward, into the ground
    skin, dark = Mix("yellow_concrete*5 yellow_terracotta*2 orange_concrete"), Mix("polished_deepslate*3 gray_concrete*2")
    n = noise(r, (61, 61), 5)
    for x in range(-12, 26):
        for z in range(-15, 16):
            d = math.hypot(x - 7, z) + n[x + 28, z + 28] * 2; g = v.ground_at(x, z)
            if d < 9: v.box(x, int(g - 5 * (1 - d / 9)), z, x, g + 3, z, AIR)
            elif d < 15: v.box(x, g + 1, z, x, g + int(3.4 * math.sin((d - 9) / 6 * math.pi)), z, Mix("cobblestone*3 gravel*2 stone*2 coarse_dirt*2")) if math.sin((d - 9) / 6 * math.pi) > .3 else None

    def body(put, U, H, S):
        d = np.hypot(H, S); put((U > -26) & (U < 2) & (d < 7), skin); put((U > -26) & (U < 2) & (d < 7.4) & (np.abs((U + 26) % 9) < 1.2), dark); put((U > -24.5) & (U < -1) & (d < 5.6), AIR)
        put((np.hypot(U + 13, S) < 2.2) & (H > 5) & (H < 8), "light_blue_stained_glass"); t = (np.arctan2(S, H) / (2 * np.pi) + U / 6) % 1; R = 7.6 * np.clip(1 - (U - 2) / 15, 0, 1)
        put((U >= 2) & (U < 17) & (d < R), Mix("iron_block*3 light_gray_concrete*2")); put((U >= 2) & (U < 17) & (d < R + .9) & (t < .32), "polished_blackstone"); [put((U > -22) & (U < 0) & (np.abs(np.arctan2(S, H) - a) < .22) & (d > 6.5) & (d < 9.4), dark) for a in (-2.2, 2.2, -.9, .9)]
    v.solid(F, (-27, -10, -10), (18, 10, 10), body)
    for s in (-3, 3): c = F.at(-26, 0, s); v.tube([c, np.array(c) + (0, 6, 0)], 1.2, dark)
    # Floors, level, inside something that isn't; the last opens on to the tunnel.
    fl = []
    for u in (-20, -13, -6):
        x, y, z = F.cell(u, -1, 0); fl.append((x, y)); v.where((x - 7, y - 1, -5, x + 7, y - 1, 5), lambda X, Y, Z: (np.hypot((X - x) * .75, Z) < 5.2), "spruce_planks", only=lambda q: is_air[q])
    b = G - 26; x1 = fl[-1][0]; lx = fl[1][0]
    v.box(lx, b, -3, lx, fl[0][1] - 1, -3, "iron_block"); v.box(lx, b, -2, lx, fl[0][1] + 1, -2, AIR); v.ladder(lx, -2, b, fl[0][1] - 1, "south")
    v.box(lx - 1, fl[0][1] - 1, -2, lx + 1, fl[0][1] - 1, 1, "spruce_planks", only=lambda q: is_air[q]); g = v.ground_at(lx, 16) + 1
    e = fl[1][1]; v.box(lx - 1, e, -1, lx + 1, e + 2, 13, AIR); v.box(lx - 1, e - 1, -1, lx + 1, e - 1, 12, "spruce_planks"); v.set(lx, e - 1, -2, "ladder[facing=south]"); v.steps(lx, 12, 0, 1, e, "cobblestone") if e > g else [v.box(lx - 1, e + k, 12 + k, lx + 1, e + k + 3, 12 + k, AIR) or v.box(lx - 1, e + k - 1, 12 + k, lx + 1, e + k - 1, 12 + k, "cobblestone") for k in range(g - e + 2)]
    # The floor they found.
    v.box(-10, b - 2, -9, 12, b + 7, 9, Mix("quartz_bricks*4 smooth_quartz*2")); v.box(-9, b, -8, 11, b + 6, 8, AIR)
    for i in range(-9, 12):
        for k in range(-8, 9): v.set(i, b - 1, k, "black_concrete" if (i + k) % 2 else "white_concrete")
    v.box(lx, b, -3, lx, b + 7, -3, "iron_block"); v.ladder(lx, -2, b, b + 7, "south"); [v.box(i, b, k, i, b + 6, k, "quartz_pillar") for i in (-6, 1, 8) for k in (-6, 6)]; [v.set(i, b + 6, k, "sea_lantern") for i in (-3, 5) for k in (-3, 3)]
    v.box(4, b, 0, 6, b, 0, "dark_oak_slab[type=top]"); v.set(3, b, 0, "dark_oak_stairs[facing=west]"); v.set(7, b, 0, "dark_oak_stairs[facing=east]"); v.set(5, b + 1, 0, "cake"); v.set(9, b, -7, "bookshelf"); v.set(10, b, -7, "bookshelf"); v.box(-8, b, 7, -6, b + 1, 7, "bookshelf")
    v.chest(10, b, 0, "west", "rich", hoard=True); v.chest(lx + 1, e, -3, "south", "smith") if v.air(lx + 1, e, -3) else v.chest(-8, b, -6, "south", "smith"); v.book(4, b, 3, "north")
    return lx, v.level(2, lx, 22), 23
