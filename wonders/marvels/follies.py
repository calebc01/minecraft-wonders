"""Machines and entertainments, all of them left running or left behind."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_leaf
from ..voxel import Mix, noise
from .stage import Frame, curve, marvel


@marvel("orrery", "the Great Orrery", 30, "flat", None, 12, rise=55, down=8, weight=1.7,
        hint="Somebody has built the sky {way} of here, out of copper. It's more accurate than the real one.",
        book=("On the Correct Position of the Moon", "Astronomer Royal", [
            "We built it to follow the heavens. For ninety years it did so.",
            "Then one winter it began to run a little ahead. An hour. Then a day. We looked up, and saw the stars hurrying to catch up.",
            "We've stopped the mechanism. No one has dared to touch it since. If you find a planet on the ground, please don't move it."]))
def orrery(v, r):
    v.clear(28)
    G = v.level(12)
    v.base(lambda X, Z: np.hypot(X, Z) < 22, G - 1, "stone_bricks", Mix("polished_deepslate*3 deepslate_tiles*2"), 46)
    for q in (21, 15, 9): v.hoop((0, G - 1, 0), q, .6, "waxed_cut_copper")
    for k in range(12): a = k * math.pi / 6; v.tube([(9 * math.cos(a), G - 1, 9 * math.sin(a)), (21 * math.cos(a), G - 1, 21 * math.sin(a))], .4, "waxed_oxidized_cut_copper"); v.set(round(18 * math.cos(a + .26)), G - 1, round(18 * math.sin(a + .26)), "sea_lantern")
    cy = G + 21
    metal = [Mix("waxed_copper_block*3 waxed_cut_copper"), Mix("waxed_oxidized_copper*3 waxed_oxidized_cut_copper"), "gold_block"]
    v.tube([(0, G, 0), (0, cy, 0)], 1.3, "polished_deepslate"); v.cyl(0, 0, 5, G, G, "deepslate_tiles"); v.cyl(0, 0, 3.6, G + 1, G + 1, "waxed_cut_copper"); v.cyl(0, 0, 2.6, G + 2, G + 3, "deepslate_tiles")
    v.ball(0, cy, 0, 4.6, Mix("ochre_froglight*3 shroomlight*2 glowstone*2"))
    a = r.f(0, 6.28)
    v.hoop((0, cy, 0), 20, .8, metal[0], (math.cos(a) * .5, .85, math.sin(a) * .5)); v.hoop((0, cy, 0), 17.6, .8, metal[1], (math.cos(a + 1.8), .35, math.sin(a + 1.8))); v.hoop((0, cy, 0), 15, .7, metal[2], (math.cos(a + 3), 1.6, math.sin(a + 3)))
    worlds = [("terracotta*3 brown_terracotta", 1.3), ("sandstone*3 smooth_sandstone yellow_terracotta", 1.9), ("blue_concrete*4 lime_concrete*2 white_concrete", 2.1), ("red_terracotta*3 red_sandstone", 1.7), ("orange_terracotta*2 white_terracotta*2 brown_terracotta", 3.6), ("light_blue_concrete*2 cyan_terracotta packed_ice", 2.5)]
    for k, (mat, q) in enumerate(worlds):
        b, d = a + k * 2.4 + r.f(-.3, .3), 7.5 + k * 2.1; h = cy + 3.4 * math.sin(b * 1.3)
        p = (d * math.cos(b), h, d * math.sin(b))
        if k == 3 and r.ch(.8):                                              # the one that fell
            v.ball(p[0] * 1.4, G + 1, p[2] * 1.4, q + 1, Mix(mat)); v.tube([(0, cy, 0), (p[0] * .5, h - 1, p[2] * .5)], .5, "waxed_cut_copper"); continue
        v.tube([(0, cy, 0), p], .5, "waxed_cut_copper"); v.ball(*p, q, Mix(mat))
        if k == 4: v.disk(p, q + 2.6, "yellow_stained_glass", (.3, 1, .2), .5, rin=q + .8)
        if k == 2: v.ball(p[0] + 3.4, p[1] + 1.5, p[2], .8, "end_stone")
    # The works, under the floor.
    v.box(-7, G - 7, -7, 7, G - 2, 7, "deepslate_bricks"); v.box(-6, G - 6, -6, 6, G - 2, 6, AIR)
    for x, z, q in ((-3, -5, 2.4), (2, -5, 2.6), (-5, 0, 2)): v.disk((x, G - 4, z), q, "waxed_cut_copper", (0, 0, 1) if z < -2 else (1, 0, 0), .5); v.set(x, G - 4, z, "gold_block")
    v.box(5, G - 6, 6, 5, G - 1, 6, AIR); v.box(5, G - 6, 7, 5, G - 1, 7, "deepslate_bricks"); v.ladder(5, 6, G - 6, G - 1, "north"); v.set(-5, G - 6, 5, "lantern"); v.set(3, G - 6, -3, "lantern")
    v.chest(0, G - 6, 3, "north", "rich", hoard=True); v.chest(-5, G - 6, 3, "east", "library"); v.book(3, G - 6, 4, "west")
    v.steps(0, 22, 0, 1, G, "stone_bricks", 3)
    return 0, v.level(2, 0, 27), 28


@marvel("maze", "the Green Labyrinth", 34, "flat", ("plains", "forest", "meadow", "taiga", "savanna", "jungle", "cherry", "swamp"), 10, rise=16, down=8, weight=1.6,
        hint="They planted a hedge {way} of here to keep something in. Then somebody trimmed it nicely, and people started going in on purpose.",
        book=("The Way Out", "a Gardener", [
            "Keep your left hand on the hedge. It is a perfectly good rule, provided that the hedge keeps still.",
            "I trim the outside. The inside trims itself.",
            "There is a fountain in the middle, and a chest that I have never opened, as I don't care to know whose it is. If you hear shears, that's me. If you hear breathing, that's the hedge."]))
def maze(v, r):
    v.clear(29)
    G = v.level(18)
    n, C = 13, 4                                                # cells a side, blocks a cell
    half = n * C // 2
    v.base(lambda X, Z: (np.abs(X) < half + 2) & (np.abs(Z) < half + 2), G - 1, "dirt", Mix("grass_block*6 moss_block*2 podzol"), 14)
    hedge = Mix("oak_leaves[persistent=true]*7 azalea_leaves[persistent=true]*2 flowering_azalea_leaves[persistent=true]*.7") if r.ch(.6) else Mix("spruce_leaves[persistent=true]*6 dark_oak_leaves[persistent=true]*3")
    v.box(-half, G, -half, half, G + 3, half, hedge); v.box(-half, G - 1, -half, half, G - 1, half, Mix("dirt_path*3 gravel*2 coarse_dirt"))
    at = lambda i: -half + 1 + i * C
    room = lambda i, k: v.box(at(i), G, at(k), at(i) + 2, G + 3, at(k) + 2, AIR)
    mid = {(i, k) for i in range(5, 8) for k in range(5, 8)}
    seen, st = {(6, 12)}, [(6, 12)]; room(6, 12)
    while st:
        i, k = st[-1]
        go = [q for q in ((i + 1, k), (i - 1, k), (i, k + 1), (i, k - 1)) if 0 <= q[0] < n and 0 <= q[1] < n and q not in seen and q not in mid]
        if not go: st.pop(); continue
        q = r.pick(go); seen.add(q); st.append(q); room(*q)
        v.box(min(at(i), at(q[0])), G, min(at(k), at(q[1])), max(at(i), at(q[0])) + 2, G + 3, max(at(k), at(q[1])) + 2, AIR)
    for _ in range(6):                                              # a few loops, to be unkind to people with rules
        i, k = r.i(1, n - 3), r.i(1, n - 2)
        if (i, k) not in mid and (i + 1, k) not in mid: v.box(at(i), G, at(k), at(i + 1) + 2, G + 3, at(k) + 2, AIR)
    v.box(at(6), G, half - 1, at(6) + 2, G + 3, half + 2, AIR)
    v.steps(at(6) + 1, half + 2, 0, 1, G, "gravel")
    a, b = at(5), at(7) + 2
    v.box(a, G, a, b, G + 8, b, AIR); v.box(a, G - 1, a, b, G - 1, b, "mossy_stone_bricks")
    s = r.pick([(6, 4), (4, 6), (8, 6)]); v.box(min(at(6), at(s[0])), G, min(at(6), at(s[1])), max(at(6), at(s[0])) + 2, G + 2, max(at(6), at(s[1])) + 2, AIR)
    v.disk((0, G, 0), 3, "stone_bricks", t=.5); v.disk((0, G, 0), 2, "water", t=.5); v.box(0, G, 0, 0, G + 3, 0, "chiseled_stone_bricks"); v.set(0, G + 4, 0, "sea_lantern")
    for i, k in ((a, a), (a, b), (b, a), (b, b)): v.box(i, G, k, i, G + 5, k, "quartz_pillar"); v.set(i, G + 6, k, "lantern")
    v.tube(curve([(a, G + 6, a), (0, G + 9, 0), (b, G + 6, b)]), .5, "smooth_quartz"); v.tube(curve([(a, G + 6, b), (0, G + 9, 0), (b, G + 6, a)]), .5, "smooth_quartz")
    v.chest(a + 1, G, a + 1, "south", "rich", hoard=True); v.book(b - 1, G, a + 1, "south")
    ends = r.shuffled([q for q in seen if sum((v.air(at(q[0]) + 1 + 2 * d[0], G, at(q[1]) + 1 + 2 * d[1])) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 1 and q != (6, 12)])
    for k, q in enumerate(ends[:9]):
        x, z = at(q[0]) + 1, at(q[1]) + 1
        if k < 2: v.chest(x, G, z, "south", "common")
        elif k < 4: v.ctx.spawner(v, x, G, z, "jungle")
        elif k < 6: v.box(x, G, z, x, G + 1, z, "mossy_cobblestone_wall"); v.set(x, G + 2, z, "skeleton_skull[rotation=2]")
        else: v.set(x, G, z, "lantern")
    for x in (-3, 5): v.box(x if x < 0 else x - 1, G, half + 1, x if x < 0 else x - 1, G + 4, half + 1, "mossy_stone_bricks"); v.set(x if x < 0 else x - 1, G + 5, half + 1, "lantern")
    return at(6) + 1, v.level(1, at(6) + 1, 29), 29


@marvel("train", "the Midnight Express", 46, "flat", None, 22, rise=60, down=10, weight=1.8,
        hint="There's a railway {way} of here. It doesn't start anywhere, and it doesn't finish. There is a train on it, nearly.",
        book=("Timetable (Amended)", "the Stationmaster", [
            "Midnight service: delayed.",
            "Midnight service: delayed owing to bridge.",
            "Midnight service: delayed owing to absence of bridge.",
            "Passengers are advised that refreshments are still being served in the second carriage, and to walk toward the back of the train slowly, and one at a time."]))
def train(v, r):
    v.clear(rect=(-46, -9, 46, 9))
    hi = int(max(v.heights(-44, -5, 44, 5).max(), v.level(20) + 8))
    lo = v.level(12, 14)
    y = max(min(hi + 6, lo + 34), lo + 22)                           # the level of the rails
    brick = Mix("stone_bricks*4 bricks*5 mossy_stone_bricks*1.5 cracked_stone_bricks")
    gap = (8, 27)
    n = noise(r, (95, 60), 5)

    def standing(X, Y):
        """How much of the viaduct is left near the break."""
        k = n[(X + 46).clip(0, 94), (Y - lo + 10).clip(0, 59)] * 2.4
        return (X < gap[0] + k - (y - Y) * .18) | (X > gap[1] + k + (y - Y) * .16)
    span, rad = 15, 5.6
    for x in range(-45, 46):
        g = [v.ground_at(x, z) for z in range(-3, 4)]
        u = (x + 45) % span - span / 2 + .5
        for z in range(-3, 4):
            top = y - 1
            for h in range(min(g) - 2, top + 1):
                open_ = abs(u) < rad and (h < y - 11 or (h - (y - 11)) ** 2 + u * u < rad ** 2)
                if not open_ and standing(np.array(x), np.array(h)): v.set(x, h, z, brick)
        if standing(np.array(x), np.array(y)):
            for z in (-3, 3): v.set(x, y, z, "stone_brick_wall" if r.ch(.85) else AIR)
            v.set(x, y - 1, -1, "gravel"); v.set(x, y - 1, 1, "gravel"); v.set(x, y - 1, 0, "gravel")
            if x % 2 == 0: v.box(x, y - 1, -2, x, y - 1, 2, "stripped_spruce_log[axis=z]")
    for _ in range(90): x, z = r.i(gap[0], gap[1]), r.i(-8, 8); h = v.down(x, lo + 12, z); v.set(x, h, z, brick)
    black, trim, glass = Mix("black_concrete*4 polished_blackstone*2 gray_concrete"), "gold_block", "yellow_stained_glass"
    livery = r.pick([("green_concrete", "dark_oak_planks"), ("red_concrete", "mangrove_planks"), ("blue_concrete", "spruce_planks")])

    def carriage(F, L=17, dead=False):
        def f(put, U, H, S):
            out = (np.abs(S) < 3.4) & (H > .6) & (H < 7.4 - np.abs(S) * .35)
            inn = (np.abs(S) < 2.4) & (H > 1.6) & (H < 6.2) & (U > 1) & (U < L - 1)
            put(out, livery[0]); put(out & (H < 2.4), livery[1]); put(out & (H > 6), "gray_concrete"); put(out & (np.abs(H - 2.6) < .5), trim)
            put(out & ~inn & (H > 3.4) & (H < 5.4) & (U % 4 > 1.2) & (U > 1.4) & (U < L - 1.4), glass); put(inn, AIR)
            put(out & ((U < 1.1) | (U > L - 1.1)) & (np.abs(S) < .8) & (H > 1.6) & (H < 4.2), AIR)
            put((np.abs(np.abs(S) - 2) < .7) & (H < .8) & (H > -.6) & (((U - 3) % (L - 6)) < 2.4), "polished_blackstone")
        v.solid(F, (0, -.6, -4), (L, 8, 4), f)
        for u in range(4, L - 2, 4):
            for s in (-2, 2): c = F.cell(u, 2, s); v.set(*c, "red_wool" if F.R[1, 1] < .99 else f"dark_oak_stairs[facing={'west' if u % 8 else 'east'}]")
            if u % 8 == 4: v.set(*F.cell(u, 6, 0), "lantern[hanging=true]")
    # Two carriages safe, one leaning over the edge, and the engine gone on ahead, straight down.
    F1, F2 = Frame(-42, y - .5, 0), Frame(-23.5, y - .5, 0)
    carriage(F1); carriage(F2)
    F3 = Frame(-5, y - .4, 0, 0, -13, 0); carriage(F3, 16)
    nose = F3.at(18, 0, 0)
    E_ = Frame(nose[0] + 1, nose[1] + 1, 0, 0, -r.f(56, 64), r.f(-6, 6))

    def engine(put, U, H, S):
        d = np.hypot(H - 4.4, S)
        put((U > 7) & (U < 23) & (d < 3.1), black); put((U > 7) & (U < 23) & (d < 3.3) & (np.abs(U % 5) < .6), trim); put((U >= 22) & (U < 24) & (d < 2.7), "polished_blackstone")
        put((U > 0) & (U < 7.4) & (np.abs(S) < 3.5) & (H > 1) & (H < 9), livery[0]); put((U > 1) & (U < 6.6) & (np.abs(S) < 2.5) & (H > 2) & (H < 8), AIR); put((U > -.6) & (U < 8) & (np.abs(S) < 4) & (H >= 9) & (H < 10), "gray_concrete"); put((U > 2) & (U < 5.4) & (np.abs(S) > 2.5) & (np.abs(S) < 3.5) & (H > 5) & (H < 7.6), glass)
        put((np.hypot(U - 20, S) < 1.4) & (H > 7) & (H < 11.6), black); put((np.hypot(U - 20, S) < 2) & (H > 10.4) & (H < 11.8), "polished_blackstone"); put((np.hypot(U - 13, S) < 1.6) & (H > 7) & (H < 9), trim)
        put((U > 1) & (U < 24) & (np.abs(S) < 3) & (H > .4) & (H < 1.6), "polished_blackstone")
        for u, q in ((3.5, 2), (9, 2.4), (14.5, 2.4), (20, 1.7)): put((np.hypot(U - u, H - .6) < q) & (np.abs(np.abs(S) - 2.8) < .7), "red_concrete" if q > 1.8 else "polished_blackstone")
        put((U > 23) & (U < 27 - H) & (np.abs(S) < 3.4 - (U - 23) * .5) & (H < 2.6) & (H > -.6), "iron_block"); put((U > 23) & (U < 25) & (np.hypot(H - 6.4, S) < 1.1), "sea_lantern")
    v.solid(E_, (-1, -2, -5), (27, 12, 5), engine)
    # A stair tower up to the platform at the end.
    x0 = -44; g = v.level(2, x0, 8)
    v.base(lambda X, Z: (np.abs(X - x0 - 1) < 3) & (np.abs(Z - 10) < 4), g - 1, "dirt", "gravel", 6)
    v.box(x0 - 1, g - 3, 4, x0 + 3, y - 1, 8, brick); v.box(x0, g, 5, x0 + 2, y + 3, 7, AIR); v.box(x0 + 1, g, 6, x0 + 1, y - 1, 6, "stripped_spruce_log"); v.ladder(x0 + 1, 7, g, y - 1, "south")
    v.box(x0 + 1, g, 8, x0 + 1, g + 2, 8, AIR); v.box(x0, y - 1, 5, x0 + 2, y - 1, 7, "spruce_planks", only=lambda q: is_air[q]); v.set(x0 + 1, y - 1, 7, "ladder[facing=south]"); v.box(x0, y, 3, x0 + 2, y + 2, 4, AIR); v.box(x0, y - 1, 3, x0 + 2, y - 1, 4, "spruce_planks")
    v.box(x0 + 1, y, 3, x0 + 1, y + 2, 5, AIR); v.box(-45, y, -2, -43, y + 3, 2, AIR); v.set(x0, y, 7, "lantern")
    v.box(-43, y, -1, -43, y, 1, "spruce_planks")                                 # up into the first carriage, and across the couplings
    for a, b in ((-25, -23), (-7, -4)): v.box(a, y, -1, b, y + 1, 1, "spruce_planks", only=lambda q: is_air[q]); v.box(a, y + 2, -1, b, y + 4, 1, AIR)
    v.chest(*F2.at(8, 2, 0), "west", "home"); v.chest(*F1.at(13, 2, 1), "west", "common"); v.book(*F2.at(3, 2, 1), "east"); v.chest(*F3.at(13, 2, 0), "west", "rich", hoard=True)
    return x0 + 1, g, 11


@marvel("fair", "the Fair That Stayed", 36, "flat", None, 11, rise=60, down=6, weight=1.7,
        hint="The fair came {way} of here one summer and was so happy that it forgot to leave.",
        book=("Last Night", "the Ticket Seller", [
            "One go on the wheel: one copper. One go on the horses: one copper. Guess your weight: free, but you won't like it.",
            "On the last night no one wanted to go home. So we kept it turning. And they stayed, and we stayed, and it got light, and then got dark, and someone said: once more.",
            "I do not know when we stopped. I only know that I still have all the tickets, and there's no one in the queue."]))
def fair(v, r):
    v.clear(35)
    G = v.level(16)
    v.base(lambda X, Z: (np.abs(X) < 33) & (np.abs(Z) < 24), G - 1, "dirt", Mix("grass_block*5 dirt_path*2 coarse_dirt*2 gravel"), 8)
    R, cy, wz = 21, G + 25, -12
    cols = ["red", "yellow", "light_blue", "lime", "orange", "magenta", "white", "cyan", "pink", "blue", "red", "yellow"]
    steel = "white_concrete"
    for z in (wz - 3, wz + 3):
        v.hoop((0, cy, z), R, .7, steel, (0, 0, 1)); v.hoop((0, cy, z), R * .55, .5, steel, (0, 0, 1))
        for k in range(12): a = k * math.pi / 6; v.tube([(0, cy, z), (R * math.cos(a), cy + R * math.sin(a), z)], .4, "light_gray_concrete"); v.ball(R * math.cos(a + .26), cy + R * math.sin(a + .26), z, .6, "shroomlight" if k % 2 else "sea_lantern")
        for s in (-1, 1): v.tube([(0, cy, z + (1 if z > wz else -1) * 2), (s * 14, G - 2, z + (1 if z > wz else -1) * 3)], .9, "red_concrete")
    v.tube([(0, cy, wz - 6), (0, cy, wz + 6)], 1.6, "gold_block")
    out = r.i(0, 11)
    for k in range(12):                                            # cars; one of them has come down
        a = k * math.pi / 6; x, y = round(R * math.cos(a)), round(cy + R * math.sin(a)) - 3
        c = cols[k]
        if k == out and k not in (9,): x, y, z = 24, G + 1, wz + 9
        else: z = wz; v.box(x, y + 3, z - 2, x, y + 3, z + 2, "iron_block")
        v.box(x - 2, y - 1, z - 1, x + 2, y - 1, z + 1, f"{c}_concrete"); v.shell(x - 2, y, z - 1, x + 2, y, z + 1, f"{c}_concrete"); v.box(x - 2, y + 2, z - 1, x + 2, y + 2, z + 1, f"{c}_wool"); v.box(x - 2, y + 1, z - 1, x - 2, y + 1, z - 1, "iron_bars"); v.box(x + 2, y + 1, z + 1, x + 2, y + 1, z + 1, "iron_bars"); v.box(x + 2, y + 1, z - 1, x + 2, y + 1, z - 1, "iron_bars"); v.box(x - 2, y + 1, z + 1, x - 2, y + 1, z + 1, "iron_bars")
    v.box(-3, G - 1, wz + 2, 3, G - 1, wz + 6, "spruce_planks")
    # The horses.
    hx, hz = -20, 10
    v.cyl(hx, hz, 8, G, G, "stripped_birch_wood"); v.cyl(hx, hz, 8, G, G, "gold_block", 7.2); v.cyl(hx, hz, 1.6, G + 1, G + 8, "gold_block")
    for h in range(5):
        q = 8.6 - h * 1.8
        for x in range(-9, 10):
            for z in range(-9, 10):
                d = math.hypot(x, z)
                if d <= q + .3 and (d > q - 2.2 or h == 4): v.set(hx + x, G + 8 + h, hz + z, "red_wool" if int((math.atan2(z, x) / math.pi + 1) * 6) % 2 else "white_wool")
    v.ball(hx, G + 14, hz, 1.2, "gold_block")
    for k in range(8):
        a = k * math.pi / 4; x, z = round(5.4 * math.cos(a)) + hx, round(5.4 * math.sin(a)) + hz; h = G + 1 + k % 2; tx, tz = round(-math.sin(a)), round(math.cos(a)); tx, tz = (tx, 0) if abs(math.sin(a)) >= abs(math.cos(a)) else (0, tz)
        m = r.pick(["white_concrete", "brown_concrete", "black_concrete", "light_gray_concrete", "yellow_terracotta"])
        v.box(x, G + 1, z, x, G + 8, z, "lightning_rod[facing=up]"); v.box(x - tx, h + 1, z - tz, x + tx, h + 1, z + tz, m); v.set(x + tx, h + 2, z + tz, m); v.set(x + 2 * tx, h + 2, z + 2 * tz, m); v.set(x + tx, h, z + tz, "white_concrete"); v.set(x - tx, h, z - tz, "white_concrete"); v.set(x, h + 2, z, f"{r.pick(['red', 'blue', 'purple'])}_carpet"); v.set(x, h + 3, z, "lightning_rod[facing=up]")
        v.set(round(8 * math.cos(a)) + hx, G + 7, round(8 * math.sin(a)) + hz, "shroomlight")
    # The big top, and the stalls.
    tx, tz = 17, 10
    for h in range(13):
        q = 11 if h < 5 else 11.6 - (h - 4) * 1.35
        for x in range(-12, 13):
            for z in range(-12, 13):
                d = math.hypot(x, z)
                if d <= q + .3 and d > q - (1.1 if h < 5 else 1.7): v.set(tx + x, G + h, tz + z, "blue_wool" if int((math.atan2(z, x) / math.pi + 1) * 8) % 2 else "yellow_wool")
    v.cyl(tx, tz, 9.8, G - 1, G - 1, Mix("sand*3 coarse_dirt")); v.box(tx, G, tz, tx, G + 15, tz, "stripped_spruce_log"); v.box(tx + 1, G + 14, tz, tx + 3, G + 15, tz, "red_wool"); v.box(tx - 1, G, tz + 9, tx + 1, G + 3, tz + 12, AIR); v.box(tx - 12, G, tz - 1, tx - 9, G + 3, tz + 1, AIR)
    v.hoop((tx, G, tz), 5, .6, "red_concrete"); v.box(tx - 1, G, tz + 4, tx + 1, G, tz + 6, AIR)
    v.set(tx + round(8 * math.cos(a)), G, tz + round(8 * math.sin(a)), "hay_block")
    v.set(tx - 1, G, tz - 1, "campfire")
    for k, x in enumerate((-8, -3, 2)):
        c = cols[k * 2 + r.i(0, 1)]; z = 18
        for i in (0, 4):
            for q in (0, 3): v.box(x + i, G, z + q, x + i, G + 2, z + q, "oak_fence")
        for i in range(5): v.box(x + i, G + 3, z - 1, x + i, G + 3, z + 3, f"{c}_wool" if i % 2 else "white_wool")
        v.box(x, G, z, x + 4, G, z, "spruce_slab[type=top]"); v.set(x + 2, G, z + 2, "barrel[facing=up]"); v.set(x + 1, G + 1, z, r.pick(["cake", "melon", "pumpkin", "decorated_pot"]))
    for x in range(-28, 29, 8):                                     # bunting between the posts
        v.box(x, G, 3, x, G + 5, 3, "oak_fence"); v.set(x, G + 6, 3, "lantern")
        if x < 28:
            for i in range(1, 8): v.set(x + i, G + 5 - (1 if 2 <= i <= 6 else 0), 3, cols[(x + i) % 12] + "_wool" if i % 2 else "oak_fence")
    v.box(-2, G, 22, 2, G + 6, 22, "red_concrete"); v.box(-1, G, 22, 1, G + 3, 22, AIR); v.box(-1, G + 5, 22, 1, G + 5, 22, "shroomlight"); v.box(-6, G, 20, -4, G + 3, 22, "yellow_concrete"); v.box(-5, G + 1, 22, -5, G + 1, 22, AIR)
    v.blinker(-2, G + 7, 22, 2, casing="red_concrete")
    v.chest(tx, G, tz - 5, "south", "rich", hoard=True); v.chest(tx + 5, G, tz + 3, "west", "home"); v.book(tx - 4, G, tz - 3, "south"); v.chest(24, G + 1, wz + 9, "south", "common")
    return 0, v.level(2, 0, 28), 29


@marvel("monolith", "the Monolith", 26, "flat", None, 12, rise=60, down=30, weight=1.3,
        hint="A black door stands {way} of here with no wall round it. Birds won't fly over it. They walk.",
        book=("One, Four, Nine", "Surveyor Ott", [
            "Height, nine rods. Breadth, four. Depth, one. I measured it three times, and it was exact three times.",
            "On the fourth day I measured my own hut, my bed and my left hand. One, four, nine. One, four, nine.",
            "I have come to think that it was already here, and that it was the world that arrived."]))
def monolith(v, r):
    v.clear(25)
    G = v.level(9)
    v.where((-24, G - 30, -24, 24, G + 30, 24), lambda X, Y, Z: (np.hypot(X, Z) < 23) & (Y == np.minimum(v.g[(X + v.M), (Z + v.M)], 400)), Mix("coarse_dirt*3 gravel*2 dead_brain_coral_block tuff*3"))
    v.base(lambda X, Z: np.hypot(X, Z) < 10, G - 1, "deepslate", Mix("polished_blackstone*5 blackstone"), 40)
    for q in (9, 6.5): v.hoop((0, G - 1, 0), q, .5, "sculk")
    v.box(-6, G, -2, 6, G + 35, 1, "black_concrete"); v.box(-5, G + 1, -1, 5, G + 34, 0, "obsidian")
    for _ in range(26):                                            # stones that have forgotten to come down
        a, d, h = r.f(0, 6.28), r.f(11, 21), r.f(3, 30); q = r.f(.6, 2.2); v.ball(d * math.cos(a), G + h, d * math.sin(a), q, Mix("blackstone*2 deepslate*3 tuff*2"), ry=q * .8)
    for k in range(9): a = k * .698; x, z = round(17 * math.cos(a)), round(17 * math.sin(a)); g = v.ground_at(x, z) + 1; v.box(x, g, z, x, g + 1 + k % 3 * 2, z, "polished_blackstone"); v.set(x, g + 2 + k % 3 * 2, z, "soul_lantern")
    # It goes as far down as it goes up. At its foot is a room with a sky in it.
    b = max(G - 26, -50)
    v.box(-11, b - 1, -11, 11, b + 10, 11, "black_concrete"); v.box(-10, b, -10, 10, b + 9, 10, AIR); v.box(-10, b - 1, -10, 10, b - 1, 10, "polished_blackstone"); v.box(-10, b - 2, -10, 10, b - 2, 10, "obsidian")
    for _ in range(80):
        q = [r.i(-11, 11), r.i(b, b + 10), r.i(-11, 11)]; k = r.i(0, 2)
        if k == 1: q[1] = b + 10
        else: q[k] = r.pick([-11, 11])
        v.set(*q, r.pick(["sea_lantern", "pearlescent_froglight", "white_concrete", "white_concrete"]))
    v.box(-2, b, -1, 2, b + 7, 0, "black_concrete")
    v.box(7, b, 7, 7, G - 1, 7, AIR); v.box(7, b, 8, 7, G - 1, 8, "obsidian"); v.ladder(7, 7, b, G - 1, "north"); v.box(6, G, 6, 8, G + 2, 8, AIR); v.where((5, b + 10, 5, 9, G - 2, 9), lambda X, Y, Z: (np.abs(X - 7) + np.abs(Z - 7)) > 0, "blackstone", only=lambda q: is_air[q])
    v.chest(0, b, 4, "south", "rich", hoard=True); v.book(0, b, -5, "north"); v.chest(-8, b, -8, "south", "deep")
    return 0, v.level(2, 0, 22), 23


@marvel("gate", "the Ring That Remembers", 28, "flat", None, 12, rise=45, down=8, weight=1.5,
        hint="A ring stands on its edge {way} of here, big enough to sail through. My cousin threw a stone in. It came back on Thursday.",
        book=("Dialing Instructions", "Gatewright Imre", [
            "Seven signs to open it. I shall write down six of them. Whoever really needs to go will know the seventh.",
            "We sent through a goat, a lamp, and Oswin. The goat came back. It looked older, and it seemed to be disappointed in us.",
            "The light in it is only a reflection now. I'm almost sure. But I've put the bench where I can see."]))
def gate(v, r):
    v.clear(26)
    G = v.level(12)
    R = 15
    cy = G + R + 3
    v.base(lambda X, Z: (np.abs(X) < 19) & (np.abs(Z) < 13), G - 1, "deepslate_bricks", Mix("deepslate_tiles*4 cracked_deepslate_tiles polished_deepslate*2"), 40)
    v.box(-13, G, -4, 13, G + 1, 4, "deepslate_bricks"); v.box(-9, G + 2, -3, 9, G + 3, 3, "polished_deepslate")
    pool = Mix("light_blue_stained_glass*6 cyan_stained_glass*2 blue_stained_glass*2 white_stained_glass*.8")
    v.disk((0, cy, 0), R, pool, (0, 0, 1), .5)
    for q in range(3, R, 4): v.hoop((0, cy, 0), q, .5, "white_stained_glass" if q % 8 == 3 else "blue_stained_glass", (0, 0, 1))
    v.disk((0, cy, 0), 1.6, "sea_lantern", (0, 0, 1), .5)
    v.hoop((0, cy, 0), R + .8, 1.9, Mix("polished_deepslate*4 deepslate_tiles*2 waxed_oxidized_cut_copper"), (0, 0, 1))
    lit = r.i(4, 6)
    for k in range(7):                                             # seven signs, not all of them lit
        a = math.pi / 2 + k * 2 * math.pi / 7; x, y = (R + 1) * math.cos(a), cy + (R + 1) * math.sin(a)
        for s in (-2, 2): v.ball(x, y, s, 1.5, "waxed_oxidized_copper", rz=.8); v.set(round(x), round(y), s + (1 if s > 0 else -1), "orange_stained_glass" if k >= lit else "shroomlight")
    v.box(-3, G, 4, 3, G + 1, 4, "deepslate_bricks")
    for k in range(4): v.box(-4, G, 3 + 4 - k, 4, G + k, 3 + 4 - k, "polished_deepslate"); v.box(-4, G + k, 7 - k, 4, G + k, 7 - k, "polished_deepslate_stairs[facing=north]")
    v.box(-3, G + 4, 0, 3, G + 7, 0, AIR); v.box(-3, G + 4, -3, 3, G + 7, 3, AIR)
    v.where((-4, G + 4, 0, 4, G + 9, 0), lambda X, Y, Z: ((X) ** 2 + (Y - cy) ** 2 < R ** 2) & ~((np.abs(X) < 2) & (Y < G + 7)), pool)
    for x in (-15, 15):
        for z in (-9, 9): v.box(x - 1, G, z - 1, x + 1, G + 1, z + 1, "deepslate_bricks"); v.box(x, G + 2, z, x, G + r.i(4, 9), z, "polished_deepslate"); v.set(x, v.down(x, G + 14, z), z, "soul_lantern")
    v.set(5, G, 10, "polished_deepslate"); v.set(5, G + 1, 10, "waxed_copper_bulb[lit=true]"); [v.set(5 + i, G, 10 + k, "polished_deepslate_slab") for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1))]; v.box(-7, G, 11, -5, G, 11, "dark_oak_stairs[facing=south]")
    v.box(-3, G - 6, -10, 3, G - 2, -5, "deepslate_bricks"); v.box(-2, G - 5, -9, 2, G - 2, -6, AIR); v.box(-1, G - 1, -7, -1, G - 1, -7, AIR); [v.set(-1, h, -7, "ladder[facing=west]") for h in range(G - 5, G)]; v.box(0, G - 5, -7, 0, G - 2, -7, "deepslate_bricks")
    v.chest(2, G - 5, -8, "west", "rich", hoard=True); v.set(-2, G - 5, -9, "soul_lantern"); v.book(-6, G, 9, "north"); v.chest(9, G, -8, "south", "common")
    return 0, v.level(2, 0, 20), 21
