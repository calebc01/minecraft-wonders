"""What giants left lying about, and one or two of the giants."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_fluid
from ..voxel import Mix, helix, noise
from .stage import Frame, SEA, curve, hills, marvel

GREEN = Mix("waxed_oxidized_copper*7 waxed_oxidized_cut_copper*2 waxed_weathered_copper*1.4")


@marvel("goddess", "the Drowned Goddess", 34, "shallow", depth=(4, 22), rise=80, weight=1.6,
        hint="A woman stands in the sea {way} of here, up to the waist. She has been holding that lamp up for a very long time.",
        book=("Hymn, With Notes", "Keeper of the Lamp", [
            "She was built at the end of the harbor, and she was meant to be looked at from below.",
            "The harbor went first. Then the town. We rowed out to her each night and climbed up inside her arm to light the lamp. It was only polite.",
            "She used to look out to sea. She is looking down now. I think that she is wondering where we all went."]))
def goddess(v, r):
    v.flood = None
    fl = v.level(8) - 1
    F = Frame(0, SEA, 0, 90, 0, r.pick([-1, 1]) * r.f(4, 8))          # u forward, to the south; s to the west
    F0 = F
    robe = lambda put, U, H, S: put((U / (7 - .02 * H)) ** 2 + (S / (9.5 - .03 * H + .5 * np.sin(np.arctan2(S, U) * 14))) ** 2 < 1, GREEN)
    v.solid(F0, (-11, fl - SEA - 3, -12), (11, 9, 12), robe)
    v.solid(F0, (-10, 9, -13), (10, 23, 13), lambda put, U, H, S: put((U / (5.6 + .06 * (H - 9))) ** 2 + (S / (7.4 + 3.4 * np.sin((H - 9) / 14 * 1.8))) ** 2 < 1, GREEN))
    for s in (-1, 1): v.tube(curve([F0.at(-2, 23, s * 9), F0.at(5, 17, s * 4), F0.at(6, 10, s * -4)]), 1.3, "waxed_oxidized_cut_copper")
    v.rod(F0, (0, 21, 0), (0.6, 28, 0), 3, GREEN)
    v.ball(*F0.at(1.5, 33, 0), 6.4, GREEN, ry=7.4, rz=6)
    v.rod(F0, (7, 33.5, 0), (8.4, 31, 0), .8, GREEN)
    for s in (-2.5, 2.5): v.ball(*F0.at(7.6, 34, s), 1.1, "sea_lantern"); v.rod(F0, (7.4, 36, s - 1), (7.4, 36, s + 1), .5, "waxed_oxidized_cut_copper")
    v.rod(F0, (8, 29.4, -1.6), (8, 29.4, 1.6), .5, "waxed_weathered_cut_copper")
    for k in range(9):                                              # her crown; some of the rays are missing
        a = math.pi * (k + .5) / 9
        if r.ch(.78): v.tube([F0.at(0, 37 + 2.4 * math.sin(a), 6 * math.cos(a)), F0.at(-.5, 38 + 9 * math.sin(a), 12.5 * math.cos(a))], .75, "waxed_oxidized_cut_copper")
    for s in (-4, -2, 0, 2, 4): v.tube(curve([F0.at(-3, 38, s), F0.at(-7, 32, s * 1.3), F0.at(-6, 22, s * 1.7)]), 1.3, GREEN)                            # hair
    # The arm that holds the lamp, with a stair inside.
    sh, hand = np.array(F0.at(0, 20, 11)), np.array(F0.at(2, 45, 14))
    v.ball(*sh, 4, GREEN); v.tube([sh, hand], 3, GREEN)
    v.tube(curve([F0.at(0, 20, -11), F0.at(3, 11, -14), F0.at(8, 9, -9)]), 2.6, GREEN); v.block(Frame(*F0.at(9, 11, -8), 90, 20, 0), (-1, -4, -4), (1, 6, 4), "waxed_exposed_cut_copper")          # and a book
    v.disk(hand + (0, 2, 0), 5, "waxed_oxidized_cut_copper", t=.6); hx, hy, hz = (round(w) for w in hand + (0, 3, 0))
    for k in range(20): a = k * math.pi / 10; v.set(round(hand[0] + 4.7 * math.cos(a)), hy, round(hand[2] + 4.7 * math.sin(a)), "iron_bars")
    v.ball(hx, hy + 4, hz, 2.4, "shroomlight", ry=3.4); v.box(hx, hy, hz, hx, hy + 1, hz, "gold_block")
    # Hollow: from a door at the waterline up to the lamp, by ladders that lean as she leans.
    v.solid(F0, (-3.4, 1.5, -5), (3.4, 20, 5), lambda put, U, H, S: put(U == U, AIR)); v.solid(F0, (-3.4, .5, -5), (3.4, 1.4, 5), lambda put, U, H, S: put(U == U, "waxed_oxidized_cut_copper"))
    v.solid(F0, (-1, 1.6, -11), (1, 4, -4), lambda put, U, H, S: put(U == U, AIR)); x, y, z = F0.cell(0, 1, -12); v.box(x - 2, SEA + 1, z - 2, x + 2, SEA + 1, z + 2, "spruce_planks", only=lambda a: is_air[a]); v.box(x - 1, y + 1, z - 1, x + 1, y + 3, z + 1, AIR)
    fy = F0.cell(0, 1, 0)[1] + 1
    # One upright shaft: ladder up the middle to the shoulders, a landing, then up the arm in steps.
    mid = F0.cell(0, 18, 0)[1]
    X0, Z0 = F0.cell(-2, 10, 0)[0], F0.cell(-2, 10, 0)[2]
    v.box(X0, fy - 1, Z0, X0, mid, Z0, "waxed_oxidized_cut_copper"); v.ladder(X0, Z0 + 1, fy, mid, "south")
    v.solid(F0, (-3, 16, -5), (3, 17, 11), lambda put, U, H, S: put(U == U, "waxed_oxidized_cut_copper")); v.solid(F0, (-2, 17.5, -4), (2, 20.5, 11), lambda put, U, H, S: put(U == U, AIR))
    v.ladder(X0, Z0 + 1, fy, mid, "south"); v.box(X0, mid + 1, Z0, X0, mid + 2, Z0 + 1, AIR)
    p = np.array(F0.cell(0, 18, 11))
    top = hy - 1
    prev = None
    for y in range(int(p[1]) - 1, top + 2):
        c = sh + (hand - sh) * np.clip((y - sh[1]) / (hand[1] - sh[1]), 0, 1.06); q = (round(c[0]), round(sh[2]) + 1)
        if prev and q != prev:                                 # she leans, so the ladder shifts sideways: overlap the two by a rung
            v.box(q[0], y - 1, q[1], q[0], y + 1, q[1], AIR); v.box(prev[0], y, prev[1], prev[0], y + 1, prev[1], AIR)
            for k in (y - 2, y - 1): v.set(q[0], k, q[1], "ladder[facing=south]"); v.set(q[0], k, q[1] - 1, "waxed_oxidized_cut_copper")
        v.set(q[0], y, q[1], "ladder[facing=south]"); v.set(q[0], y, q[1] - 1, "waxed_oxidized_cut_copper"); prev = q
    v.box(prev[0], top, prev[1], prev[0], top + 2, prev[1], AIR); v.set(prev[0], top, prev[1], "ladder[facing=south]"); v.set(prev[0], top, prev[1] - 1, "waxed_oxidized_cut_copper"); v.box(prev[0], top + 1, prev[1], hx + 3, top + 3, prev[1], AIR)
    v.chest(hx + 3, hy, prev[1] - 1, "west", "rich", hoard=True)
    v.book(*F0.at(2, 3, 3), "north"); v.chest(*F0.at(2, 3, -2), theme="common"); v.set(*F0.cell(2, 6, 0), "lantern"); v.set(*F0.cell(1, 15, 3), "lantern")
    return 0, SEA + 1, 26


PIECE = {"p": 7, "r": 9, "n": 10, "b": 11, "q": 14, "k": 15}


@marvel("chess", "the Unfinished Game", 36, "flat", None, 11, rise=30, down=8, weight=1.6,
        hint="Two giants were playing chess {way} of here. White is in trouble. I went and stood there for an hour and I couldn't see a way out either.",
        book=("Game the 412th", "the Referee", [
            "White opened in spring. Black replied nine winters later. These things can't be rushed.",
            "White has been thinking about the next move for two hundred years. We've stopped bringing refreshments.",
            "I looked under the fallen king. Nobody said that I couldn't. He was sitting on something."]))
def chess(v, r):
    v.clear(34)
    G = v.level(18, q=60)
    v.base(lambda X, Z: (np.abs(X) < 31) & (np.abs(Z) < 31), G - 1, "stone_bricks", "polished_andesite", 22)
    white, black = Mix("smooth_quartz*4 calcite*3 quartz_bricks white_concrete*2"), Mix("blackstone*3 polished_blackstone*4 black_concrete*2 gilded_blackstone*.1")
    n = noise(r, (57, 57), 7, 2)
    S = 7
    v.where((-28, G, -28, 27, G, 27), lambda X, Y, Z: ((X + 28) // S + (Z + 28) // S) % 2 == 0, Mix("smooth_quartz*4 calcite*2 diorite")); v.where((-28, G, -28, 27, G, 27), lambda X, Y, Z: ((X + 28) // S + (Z + 28) // S) % 2 == 1, Mix("polished_blackstone*4 blackstone*2 basalt"))
    v.where((-28, G, -28, 27, G, 27), lambda X, Y, Z: n[(X + 28), (Z + 28)] > .55, Mix("moss_block*3 grass_block*3 coarse_dirt"))
    at = lambda f, k: (-28 + S * f + 3, -28 + S * k + 3)

    def turn(x, z, prof, mat, y0=G + 1):
        for h, q in enumerate(prof): v.cyl(x, z, q, y0 + h, y0 + h, mat)

    def piece(kind, x, z, m):
        y = G + 1
        base = [2.6, 2.6, 2, 1.4]
        if kind == "p": turn(x, z, base + [1.2, 1.2, 1.8], m); v.ball(x, y + 8, z, 1.8, m)
        elif kind == "r": turn(x, z, base[:3] + [1.8] * 4 + [2.6, 2.6], m); [v.box(x + round(2.4 * math.cos(k * .785)), y + 9, z + round(2.4 * math.sin(k * .785)), x + round(2.4 * math.cos(k * .785)), y + 9, z + round(2.4 * math.sin(k * .785)), m) for k in range(0, 8, 2)]; v.cyl(x, z, 1.2, y + 8, y + 8, AIR)
        elif kind == "b": turn(x, z, base + [1.2, 1.1, 1.1, 1.8], m); v.ball(x, y + 10, z, 1.9, m, ry=2.8); v.set(x, y + 13, z, m); v.box(x, y + 11, z - 2, x + 2, y + 11, z + 2, AIR)
        elif kind == "n":
            turn(x, z, base[:3] + [1.8], m); d = -1 if m is white else 1
            v.tube(curve([(x, y + 3, z - d), (x, y + 6, z - 1.4 * d), (x, y + 9, z), (x, y + 9, z + 2.4 * d)]), 1.35, m); v.set(x - 1, y + 11, z - d, m); v.set(x + 1, y + 11, z - d, m); v.box(x - 1, y + 9, z + d, x - 1, y + 9, z + d, "redstone_block"); v.box(x + 1, y + 9, z + d, x + 1, y + 9, z + d, "redstone_block")
        else:
            turn(x, z, base + [1.4, 1.2, 1.2, 1.2, 1.3, 1.5, 2.2, 1.6, 2.2] + ([2.4] if kind == "k" else []), m)
            if kind == "q": [v.set(x + round(2.2 * math.cos(k * .785)), y + 13, z + round(2.2 * math.sin(k * .785)), "gold_block") for k in range(8)]; v.ball(x, y + 14, z, 1, m)
            else: v.box(x, y + 14, z, x, y + 18, z, "gold_block"); v.box(x - 1, y + 16, z, x + 1, y + 16, z, "gold_block")
    men = {(6, 0): ("k", black), (5, 0): ("r", black), (5, 1): ("p", black), (6, 1): ("p", black), (7, 2): ("p", black), (0, 1): ("p", black), (3, 5): ("q", black), (4, 4): ("n", black), (2, 2): ("b", black), (1, 2): ("p", black),
           (0, 7): ("r", white), (0, 6): ("p", white), (1, 5): ("p", white), (5, 6): ("p", white), (6, 5): ("p", white), (7, 6): ("p", white), (2, 5): ("n", white), (1, 6): ("b", white), (4, 7): ("q", white)}
    flip = r.ch(.5)
    for (f, k), (kind, m) in men.items():
        if kind == "p" and r.ch(.12): continue
        piece(kind, *at(7 - f if flip else f, k), m)
    kx, kz = at(0 if flip else 7, 7)                                             # the white king, on his side
    d = 1 if flip else -1
    F = Frame(kx - 2 * d, G + 3, kz, 0 if d > 0 else 180, 0, 0)
    for u, q in enumerate([2.6, 2.6, 2, 1.4, 1.4, 1.2, 1.2, 1.2, 1.3, 1.5, 2.2, 1.6, 2.2, 2.4]): v.solid(F, (u, -3, -3), (u, 3, 3), lambda put, U, H, S: put(H * H + S * S < q * q + .4, white))
    v.rod(F, (14, 0, 0), (18, 0, 0), .4, "gold_block"); v.rod(F, (16, 0, -1), (16, 0, 1), .4, "gold_block")
    v.box(kx - 1, G - 5, kz - 1, kx + 3, G - 2, kz + 3, "stone_bricks"); v.box(kx, G - 4, kz, kx + 2, G - 2, kz + 2, AIR); v.box(kx + 1, G - 1, kz + 1, kx + 1, G, kz + 1, AIR)
    v.box(kx + 1, G + 1, kz + 1, kx + 1, G + 2, kz + 3, AIR); [v.set(kx + 1, y, kz + 1, "ladder[facing=north]") for y in range(G - 4, G + 1)]; v.box(kx + 1, G - 4, kz + 2, kx + 1, G, kz + 2, "stone_bricks")
    v.chest(kx, G - 4, kz, "south", "rich", hoard=True); v.set(kx + 2, G - 4, kz, "soul_lantern")
    x, z = at(3, 3); v.book(x, G + 1, z, "south"); v.chest(at(7 if flip else 0, 0)[0], G + 1, at(0, 0)[1], "south", "common")
    for k in range(6): v.box(-2, G - k, 31 + k, 2, G - k, 31 + k, "stone_brick_stairs[facing=north]") if G - k > v.ground_at(0, 31 + k) else None
    return 0, v.level(2, 0, 34), 35


@marvel("supper", "the Giant's Supper", 30, "flat", ("plains", "forest", "meadow", "savanna", "taiga", "snowy", "grove", "swamp"), 11, rise=65, down=5, weight=1.7,
        hint="Somebody laid a table {way} of here and never came back to it. You could stable horses under the chair.",
        book=("Recipe, Serves One", "Unsigned, Very Large", [
            "Take forty sheep. Peel them.",
            "Take a lake. Boil it. Add the sheep, and a small orchard. Stir with a mast.",
            "Leave to cool on the table for a hundred years, or until the little people have stopped climbing on it."]))
def supper(v, r):
    v.clear(28)
    G, T = v.level(12), 24
    w = r.pick(["oak", "spruce", "dark_oak", "mangrove"])
    top, leg = Mix(f"{w}_planks*8 stripped_{w}_wood"), f"stripped_{w}_wood"
    y = G + T
    v.box(-16, y - 1, -10, 16, y, 10, top); v.box(-15, y - 4, -9, 15, y - 2, 9, top); v.box(-13, y - 4, -7, 13, y - 2, 7, AIR)
    for x in (-14, 14):
        for z in (-8, 8): v.box(x - 1, v.ground_at(x, z) - 3, z - 1, x + 1, y - 2, z + 1, leg)
    v.box(-14, G - 1, 8, -14, y, 8, AIR); v.box(-14, G, 9, -14, G + 1, 9, AIR); v.base(lambda X, Z: (np.abs(X + 14) < 3) & (np.abs(Z - 11) < 3), G - 1, "dirt", v.soil(), 3)               # one leg is hollow
    for h in range(G, y + 1): v.set(-14, h, 8, "ladder[facing=south]")
    v.box(-14, G - 1, 8, -14, G - 1, 8, leg); v.box(-14, G, 9, -14, G + 1, 9, AIR)
    # The chair, pushed back.
    for x in (-6, 6): v.box(x - 1, v.ground_at(x, -24) - 3, -25, x + 1, y + 16, -23, leg); v.box(x - 1, v.ground_at(x, -14) - 3, -15, x + 1, G + 13, -13, leg)
    v.box(-7, G + 13, -25, 7, G + 14, -13, top)
    g = v.ground_at(6, -12) + 1; v.ladder(6, -12, g, G + 14, "south")
    for h in (y - 2, y + 4, y + 10): v.box(-5, h, -24, 5, h + 2, -24, top)
    v.box(-7, y + 14, -25, 7, y + 17, -23, top)
    # What is on it: a pie, a mug, a candle, a loaf, a knife and a book.
    v.disk((0, y + 1, -2), 7, "white_concrete", t=.5); v.disk((0, y + 2, -2), 7.4, "white_concrete", t=.5, rin=5.6)
    v.where((-6, y + 2, -8, 6, y + 6, 4), lambda X, Y, Z: (np.hypot(X, Z + 2) < 5.4 + (Y > y + 4) * .5) & ~((X > 0) & (Z < -2) & (X < -(Z + 2) * 2.5)), Mix("yellow_terracotta*3 orange_terracotta*2 brown_concrete"))
    v.where((-5, y + 2, -7, 5, y + 5, 3), lambda X, Y, Z: (np.hypot(X, Z + 2) < 4.2), Mix("red_mushroom_block*2 red_concrete*2 nether_wart_block"), only=lambda q: q > AIR)
    v.box(1, y + 2, -5, 4, y + 4, -3, AIR)
    v.cyl(11, 4, 4, y + 1, y + 9, Mix("light_gray_concrete*3 iron_block")); v.cyl(11, 4, 2.8, y + 3, y + 9, AIR); v.cyl(11, 4, 2.8, y + 3, y + 8, "water"); v.ladder(6, 4, y + 1, y + 9, "west"); v.hoop((11, y + 5, 9), 2.6, .7, "light_gray_concrete", (1, 0, 0)); v.cyl(11, 4, 2.8, y + 1, y + 2, "light_gray_concrete")
    v.cyl(-11, -5, 3.4, y + 1, y + 1, "gold_block"); v.cyl(-11, -5, 1.7, y + 2, y + 11, "smooth_quartz" if r.ch(.5) else "white_wool"); v.set(-11, y + 12, -5, "black_wool"); v.ball(-11, y + 14, -5, 1.1, "shroomlight", ry=2)
    for h in range(y + 3, y + 10): 
        if r.ch(.45): a = r.f(0, 6.28); v.box(round(-11 + 2.4 * math.cos(a)), h - r.i(1, 3), round(-5 + 2.4 * math.sin(a)), round(-11 + 2.4 * math.cos(a)), h, round(-5 + 2.4 * math.sin(a)), "calcite", only=lambda q: is_air[q])
    v.ball(8, y + 3, -6, 5, Mix("brown_terracotta*2 orange_terracotta*3 packed_mud*2"), ry=2.6, rz=2.8)
    v.box(-13, y + 1, 1, -4, y + 1, 7, "red_terracotta"); v.box(-12, y + 2, 2, -5, y + 2, 6, "smooth_quartz"); v.box(-9, y + 2, 1, -8, y + 2, 7, "red_terracotta")
    for x in (-11, -6): [v.box(x - 1, y + 3, z, x + 1, y + 3, z, "gray_carpet") for z in (3, 5)]
    v.box(-14, y + 1, 8, -14, y + 1, 8, AIR); v.box(3, y + 1, 7, 13, y + 1, 8, "iron_block"); v.box(-2, y + 1, 7, 2, y + 1, 8, "dark_oak_planks")
    v.chest(2, y + 2, -4, "south", "rich", hoard=True); v.book(-9, y + 3, 4, "south"); v.chest(11, y + 3, 4, "south", "home"); v.chest(0, G + 15, -20, "south", "home")
    v.set(-14, G + 2, 10, "wall_torch[facing=south]"); v.set(4, y + 1, 3, "lantern"); v.set(-4, y + 1, -9, "lantern")
    return -14, G, 16


@marvel("sword", "the Sword of Somebody Else", 30, "flat", None, 14, rise=85, down=12, weight=1.7,
        hint="No one pulled that sword out of the stone {way} of here. No one has ever got their arms around it.",
        book=("The Rules of the Stone", "Attendant (Retired)", [
            "Whosoever draws this sword from the stone shall be king of everything.",
            "Applicants must supply their own ladder. The hilt is sixty paces up. Kindly do not swing from the ribbon.",
            "In eleven hundred years, we have had four thousand applicants, two sprains, and one very nice picnic."]))
def sword(v, r):
    v.clear(26)
    G = v.level(9)
    n = noise(r, (61, 61), 6, 2)
    rock = Mix("stone*5 andesite*3 cobblestone*2 tuff")
    for x in range(-24, 25):
        for z in range(-24, 25):
            d, a, g = math.hypot(x, z), math.atan2(z, x), v.ground_at(x, z)
            h = 9 * (1 - d / 13) + 2.6 * n[x + 30, z + 30]
            if d < 14: v.box(x, g - 2, z, x, max(g, int(G + h)), z, rock)
            if d < 25 and abs(math.sin(a * 3.5 + n[x + 30, z + 30] * 1.4)) < .09 + .5 / (d + 1): v.box(x, g - 5, z, x, max(g, int(G + h)), z, AIR); v.set(x, g - 6, z, "magma_block" if r.ch(.3) else "blackstone")       # the ground split when it landed
    F = Frame(0, G + 2, 0, r.f(-25, 25), 0, r.pick([-1, 1]) * r.f(6, 10))
    B0 = r.i(44, 52)
    steel, edge = Mix("light_gray_concrete*4 iron_block*3 polished_andesite"), "white_concrete"
    runes = Mix("sea_lantern*2 light_blue_concrete*3 cyan_stained_glass")
    v.solid(F, (-6, -10, -2), (6, B0, 2), lambda put, U, H, S: (put((np.abs(U) < 5.4) & (np.abs(S) < 1.7 - np.abs(U) * .23), steel), put((np.abs(U) > 4.2) & (np.abs(U) < 5.4) & (np.abs(S) < .7), edge), put((np.abs(U) < 1.1) & (np.abs(S) > .7) & (np.abs(S) < 1.7) & (H > 12) & (H < B0 - 6), "gray_concrete"),
                                                      put((np.abs(U) < 1.1) & (np.abs(S) > .7) & (np.abs(S) < 1.7) & (H > 14) & (H < B0 - 8) & (np.floor(H / 2) % 3 != 0) & (np.floor(H + U) % 2 == 0), runes)))
    v.tube(curve([F.at(-14, B0 + 4, 0), F.at(-8, B0 + 1, 0), F.at(0, B0 + 1.5, 0), F.at(8, B0 + 1, 0), F.at(14, B0 + 4, 0)]), 1.9, Mix("gold_block*5 raw_gold_block"))
    for s in (-14, 14): v.ball(*F.at(s, B0 + 4, 0), 2.4, "gold_block")
    v.rod(F, (0, B0 + 3, 0), (0, B0 + 15, 0), 1.7, "brown_wool")
    for h in range(4, 15, 2): v.disk(F.at(0, B0 + h, 0), 2.1, "gold_block", F.R[:, 1], .5)
    v.ball(*F.at(0, B0 + 18, 0), 3, "gold_block"); v.ball(*F.at(0, B0 + 18, 0), 2.2, "red_stained_glass")
    v.ball(*F.at(0, B0 + 18, 0), 1.2, "shroomlight")
    rib = curve([F.at(6, B0 + 1, 2), F.at(9, B0 - 8, 4), F.at(6, B0 - 16, 3), F.at(11, B0 - 26, 6)]); v.tube(rib, .8, "red_wool")                               # a ribbon, somebody's favour
    # A scaffold left by the last applicant, and what the attendants kept in the rock.
    # The scaffold stands on the side she leans to, clear of the blade; the room is on the other.
    c = F.cell(0, B0 + 3, 0); s = 1 if c[2] >= 0 else -1; lx, lz, face = c[0], c[2] + 4 * s, "south" if s > 0 else "north"
    a, b = sorted((-3 * s, -14 * s)); v.box(-2, G, min(-6 * s, -14 * s), 2, G + 3, max(-6 * s, -14 * s), AIR); v.box(-3, G, min(-3 * s, -8 * s), 3, G + 3, max(-3 * s, -8 * s), AIR); v.box(-3, G - 1, a, 3, G - 1, b, "stone_bricks"); v.steps(0, -14 * s, 0, -s, G, "stone_bricks")
    v.chest(-3, G, -4 * s, "east", "barracks"); v.book(3, G, -5 * s, "west"); v.set(0, G + 3, -4 * s, "soul_lantern[hanging=true]")
    gl = v.down(lx, G + 14, lz + s); v.steps(lx, lz + s, 0, s, gl, "cobblestone")
    v.box(lx, gl - 1, lz, lx, c[1] + 1, lz, "stripped_spruce_log"); v.box(lx - 2, c[1] + 1, min(c[2] + s, lz + s), lx + 2, c[1] + 1, max(c[2] + s, lz + s), "spruce_planks", only=lambda q: is_air[q]); v.ladder(lx, lz + s, gl, c[1] + 1, face)
    v.box(lx - 2, c[1] + 2, min(lz - s, lz + s), lx + 2, c[1] + 4, max(lz - s, lz + s), AIR)
    v.chest(lx - 2, c[1] + 2, lz - s, face, "rich", hoard=True); v.set(lx + 2, c[1] + 2, lz, "lantern")
    return 0, v.level(2, 0, -20 * s), -21 * s


@marvel("hands", "the Hands That Hold the Light", 34, "flat", None, 13, rise=60, down=16, weight=1.7,
        hint="Two hands come up out of the ground {way} of here. They're holding something, and they're being ever so careful with it.",
        book=("What the Hands Said", "a Pilgrim", [
            "They came up in one night. In the morning the sheep were standing in a ring around them.",
            "We asked the hands what they wanted. We felt silly. Then the fingers closed a little bit, the way that you would cup a moth.",
            "I have been up there. It is warm. It's the only place I have ever felt entirely held."]))
def hands(v, r):
    v.clear(30)
    G = v.level(12)
    skin = Mix("stone*5 andesite*3 smooth_stone*2 mossy_cobblestone*1.2 cobblestone")
    for s in (-1, 1):
        wrist, palm = (s * 13, G - 8, 0), (s * 11, G + 12, 0)
        v.tube(curve([wrist, (s * 13.5, G + 2, 0), palm]), lambda t: 5 - .6 * math.sin(t * 3), skin)
        for dz in np.arange(-5, 6, 1.0): v.tube(curve([(s * 13, G + 8, dz * .8), (s * 12.5, G + 15, dz), (s * 11, G + 20, dz * 1.05)]), 2.3, skin)
        for k, dz in enumerate((-6, -2.2, 1.8, 5.6)):
            L = (0, 3, 4, 1.5)[k]
            P = curve([(s * 11.5, G + 18, dz), (s * 12, G + 24, dz * 1.15), (s * 10, G + 30 + L * .6, dz * 1.1), (s * 5.5, G + 33 + L, dz * .95)])
            v.tube(P, lambda t: 2 - .5 * t, skin)
            for q in (.33, .66): c = P[int(len(P) * q)]; v.ball(*c, 2.35, skin)
            e = P[-2]; v.ball(e[0] + s * .6, e[1] + 1.4, e[2], 1, "smooth_quartz")
        v.tube(curve([(s * 11, G + 12, 6), (s * 8, G + 17, 11), (s * 4, G + 23, 11)]), lambda t: 2.4 - .6 * t, skin)
        for h in range(3): v.hoop((s * 13.3, G + 1 + h * 1.5, 0), 5.2, .7, "gold_block" if h != 1 else "lapis_block")
        v.skirt(s * 13, 0, 11, G + 1)
    # What they hold: a small sun with a temple inside it.
    cy = G + 23
    v.ball(0, cy, 0, 8, Mix("yellow_stained_glass*4 orange_stained_glass*2 white_stained_glass"), inner=AIR, thick=1.1)
    v.where((-7, cy - 7, -7, 7, cy - 4, 7), lambda X, Y, Z: X ** 2 + Z ** 2 + (Y - cy) ** 2 < 50, "smooth_quartz")
    for k in range(6): a = k * math.pi / 3; v.box(round(4 * math.cos(a)), cy - 3, round(4 * math.sin(a)), round(4 * math.cos(a)), cy + 1, round(4 * math.sin(a)), "quartz_pillar")
    v.disk((0, cy + 2, 0), 4.6, "gold_block", t=.5); v.ball(0, cy + 4.4, 0, 1.6, "ochre_froglight"); v.box(0, cy - 3, 0, 0, cy - 3, 0, "gold_block"); v.set(0, cy - 4, 0, "sea_lantern")
    v.chest(0, cy - 2, 0, "south", "rich", hoard=True); v.book(2, cy - 3, -1, "west")
    # Steps up the inside of one wrist, and through a gap in the light.
    x, z = 0, 9
    g = v.ground_at(x, z)
    v.box(0, g - 2, 8, 0, cy - 4, 8, "stone_bricks"); v.ladder(0, 9, g + 1, cy - 4, "south"); v.box(-1, cy - 4, 6, 1, cy - 4, 8, "smooth_quartz"); v.box(0, cy - 3, 5, 0, cy - 2, 9, AIR); v.box(-1, cy - 3, 8, 1, cy - 1, 8, AIR)
    v.base(lambda X, Z: (np.abs(X) < 8) & (np.abs(Z) < 8), G - 1, "stone", Mix("mossy_stone_bricks*3 stone_bricks*3 moss_block"), 5)
    v.box(0, G - 1, 8, 0, cy - 4, 8, "stone_bricks"); v.ladder(0, 9, min(g + 1, G), cy - 4, "south")
    v.chest(-5, G, -5, "south", "common"); [v.set(i, G, k, "candle[candles=4,lit=true]") for i, k in ((-2, 3), (3, 2), (2, -3), (-4, 1), (4, -4))]
    return 0, v.level(2, 0, 20), 22


@marvel("dragon", "the Dragon Who Turned to Stone", 36, "flat", None, 14, rise=70, down=8, weight=1.8,
        hint="There is a dragon {way} of here, wrapped around a tower. It's all right. It has been stone for longer than there have been hens.",
        book=("The Last Watch", "Tower Guard Emmet", [
            "It came on my watch. Of course it did.",
            "It didn't burn us. It climbed the tower, and wound itself round, and looked at the moon. Then it breathed out, and I watched the grey go down its neck.",
            "I have thought about it a good deal. I think it was old, and wanted something to hold on to."]))
def dragon(v, r):
    v.clear(32)
    G = v.level(10)
    H = r.i(38, 44)
    R = 6
    wall = Mix("stone_bricks*6 cracked_stone_bricks*2 mossy_stone_bricks*2 cobblestone")
    v.base(lambda X, Z: np.hypot(X, Z) < 9, G - 1, "cobblestone", "stone_bricks", 10)
    v.cyl(0, 0, R, G, G + H, wall); v.cyl(0, 0, R - 1.6, G, G + H, AIR)
    n = noise(r, (17, H + 12, 17), 5)
    v.where((-8, G + H - 9, -8, 8, G + H, 8), lambda X, Y, Z: n[(X + 8), (Y - G), (Z + 8)] > .75 - (Y - G - H + 9) * .11, AIR)
    helix(v, 0, 0, 1.4, R - 1.6, G, G + H - 10, 8, "stone_bricks", "stone_brick", "round", .5, 4, 1); v.box(0, G - 1, 0, 0, G + H - 11, 0, "stone_bricks")
    v.box(-1, G, 3, 1, G + 3, R + 1, AIR); v.box(-1, G, R + 1, 1, G + 2, R + 4, AIR)
    y1 = G + H - 10
    scale, back, bell = Mix("deepslate*4 cobbled_deepslate*3 polished_deepslate*2 tuff*2 moss_block*.5"), "deepslate_tiles", Mix("tuff*4 polished_tuff*2 andesite")
    turns = 2.6
    P = [(27 * math.cos(-1.2), G + 1, 27 * math.sin(-1.2)), (20 * math.cos(-.5), G + 2, 20 * math.sin(-.5)), (14 * math.cos(.2), G + 3, 14 * math.sin(.2))]
    P += [(10.4 * math.cos(.7 + t * turns * 2 * math.pi), G + 4 + t * (H - 6), 10.4 * math.sin(.7 + t * turns * 2 * math.pi)) for t in np.linspace(0, 1, 22)]
    a = .7 + turns * 2 * math.pi
    P += [(8 * math.cos(a + .6), G + H + 5, 8 * math.sin(a + .6)), (4 * math.cos(a + 1.2), G + H + 11, 4 * math.sin(a + 1.2)), (6 * math.cos(a + 2.1), G + H + 14, 6 * math.sin(a + 2.1))]
    C = curve(P)
    fat = lambda t: .8 + 3.6 * math.sin(math.pi * min(1, t * 1.15) ** 1.4) ** .8 if t < .82 else 2.3
    out = lambda c: np.array([c[0], 0, c[2]]) / (math.hypot(c[0], c[2]) + 1e-6)
    v.tube(C, fat, scale)
    for k in range(4, len(C) - 6, 4):
        t = k / len(C); v.tube([C[k] + out(C[k]) * fat(t) * .7 + (0, fat(t) * .6, 0), C[k] + out(C[k]) * (fat(t) + 1.7) + (0, fat(t) * .6 + 1.4, 0)], .55, back)
        v.ball(*(C[k] - out(C[k]) * .3 - (0, fat(t) * .5, 0)), max(.8, fat(t) * .72), bell, only=lambda q: q == B("tuff"))
    # The head, looking up at the moon.
    e = C[-1]; d = C[-1] - C[-8]; yaw = math.degrees(math.atan2(d[2], d[0]))
    F = Frame(*e, yaw, 22, 0)
    v.solid(F, (-3, -4, -4), (11, 5, 4), lambda put, U, H, S: (put((np.abs(S) < 3.4 - np.clip(U, 0, 11) * .17) & (H < 3.2 - np.clip(U, 0, 11) * .2) & (H > -.4 + 0 * U), scale), put((np.abs(S) < 2.7 - np.clip(U, 0, 11) * .14) & (H < -1.4 - np.clip(U, 0, 11) * .22) & (H > -3.2 - np.clip(U, 0, 11) * .22) & (U < 9.6), scale),
                                                       put((np.abs(np.abs(S) - 1.9 + U * .06) < .6) & (H < -.2) & (H > -1.6) & (U > 3) & (U.round() % 2 == 0), "calcite")))
    for s in (-1, 1): v.set(*F.cell(3, 1.6, s * 3), "sea_lantern"); v.tube(curve([F.at(-1, 2.5, s * 2), F.at(-5, 5, s * 3.4), F.at(-9, 5.5, s * 3)]), lambda t: 1 - .4 * t, "bone_block")
    # Wings: one folded against the tower, one spread and torn.
    k = int(len(C) * .74); w0, o = C[k], out(C[k]); side = np.array([-o[2], 0, o[0]])
    for s, reach in ((1, 1.0), (-1, .72)):
        root = w0 + side * s * 3 + (0, 2, 0); tip = root + side * s * 13 * reach + o * 5 + (0, 13 * reach, 0)
        v.tube([root, tip], 1, back)
        ends = [tip + side * s * x * reach + o * q + (0, y * reach, 0) for x, q, y in ((11, 4, -3), (7, 5, -13), (-1, 5, -18))]
        for q in ends: v.tube([tip, q], .6, back)
        for p, q in zip([ends[0], ends[1], ends[2]], [ends[1], ends[2], root]):
            for t in np.linspace(0, 1, 40):
                b = p + (q - p) * t
                L = np.linalg.norm(b - tip)
                if r.ch(.04): continue
                v.tube([tip, tip + (b - tip) * (.86 + .14 * abs(2 * t - 1))], .4, bell, only=lambda z: is_air[z])
    b0 = v.down(3, y1 + 1, 0); v.cyl(0, 0, R - 1.6, y1 - 1, y1 - 1, "spruce_planks", only=lambda q: is_air[q])
    v.box(-3, G - 5, -3, 3, G - 2, 3, wall); v.box(-2, G - 5, -2, 2, G - 2, 2, AIR); v.box(-3, G - 6, -3, 3, G - 6, 3, "stone_bricks"); v.box(2, G - 1, 2, 2, G - 1, 2, AIR); [v.set(2, y, 2, "ladder[facing=north]") for y in range(G - 5, G)]; v.box(2, G - 5, 3, 2, G - 1, 3, "stone_bricks")
    v.chest(-2, G - 5, 0, "east", "rich", hoard=True); v.chest(0, G - 5, -2, "south", "barracks"); v.set(-2, G - 5, -2, "lantern"); v.book(-3, y1, 0, "east"); v.set(3, y1, 0, "lantern")
    v.skirt(18, -14, 8, G)
    return 0, v.level(2, 0, 20), 21


@marvel("teapot", "the Teapot", 30, "flat", None, 10, rise=45, down=10, weight=1.4,
        hint="{way}, you say? Mind the teapot. No, bigger than that. No. Bigger.",
        book=("A Note on Manners", "the Hostess", [
            "It is polite to wait until everyone has been served before moving in.",
            "We've made the upstairs into two bedrooms. The spout whistles when the wind is in the east. The lid has come off only twice.",
            "Should anybody arrive who is the right size for the cup, please be out."]))
def teapot(v, r):
    v.clear(28)
    G = v.level(12)
    c1, c2 = r.pick([("white_concrete", "blue_concrete"), ("white_concrete", "red_concrete"), ("light_blue_concrete", "yellow_concrete"), ("pink_concrete", "white_concrete")])
    y = G + 10
    v.base(lambda X, Z: np.hypot(X + 4, Z) < 12, G - 1, "dirt", v.soil(), 4); v.base(lambda X, Z: np.hypot(X - 19, Z) < 9, G - 1, "dirt", v.soil(), 4)
    v.cyl(-6, 0, 8, G, G + 1, c2); v.ball(-6, y, 0, 12, c1, ry=10, rz=12, inner=AIR, thick=1.3)
    v.where((-20, y - 11, -14, 8, y + 11, 14), lambda X, Y, Z: (np.abs(Y - y) < 2.2) & (np.abs(np.sin(np.arctan2(Z, X + 6) * 5) * 1.6 - (Y - y)) < .8), c2, only=lambda q: q == B(c1))
    v.disk((-6, y + 9, 0), 5.4, c2, t=.7); v.ball(-6, y + 10, 0, 5, c1, ry=2.4); v.ball(-6, y + 13.4, 0, 1.8, c2)
    v.tube(curve([(5, y - 3, 0), (10, y - 1, 0), (12, y + 5, 0), (16, y + 9, 0)]), lambda t: 2.9 - 1.1 * t, c1); v.tube(curve([(-16, y + 5, 0), (-20, y + 7, 0), (-24.5, y + 5, 0), (-26, y, 0), (-24, y - 5, 0), (-20, y - 6.5, 0), (-16, y - 5, 0)]), 1.4, c2)
    # The pour.
    v.box(15, y + 9, 0, 16, y + 12, 0, AIR); v.set(17, y + 10, 0, AIR); v.box(14, y + 9, 0, 16, y + 9, 0, c1); v.box(17, y + 9, 0, 17, y + 9, 0, AIR); v.set(16, y + 10, 0, "water"); v.tick(16, y + 10, 0, "water"); v.box(15, y + 10, 0, 15, y + 11, 0, c1); v.box(16, y + 10, -1, 16, y + 11, -1, c1); v.box(16, y + 10, 1, 16, y + 11, 1, c1)
    v.box(17, G + 5, 0, 18, y + 10, 0, AIR)
    v.disk((19, G, 0), 9, c2, t=.5); v.disk((19, G + 1, 0), 9.4, c1, t=.5, rin=7.6)
    for k in range(7): v.cyl(19, 0, 3 + k * .62, G + 1 + k, G + 1 + k, c1); v.cyl(19, 0, 2 + k * .62, G + 1 + k, G + 1 + k, Mix("water") if 1 <= k < 6 else AIR if k else c1)
    v.hoop((19, G + 5, 8.4), 2.2, .7, c2, (1, 0, 0))
    # Living in it.
    f0 = y - 7
    v.where((-18, y - 9, -12, 6, f0 - 1, 12), lambda X, Y, Z: ((X + 6) / 10.8) ** 2 + (Z / 10.8) ** 2 + ((Y - y) / 8.8) ** 2 < 1, "birch_planks"); v.where((-18, y, -12, 6, y, 12), lambda X, Y, Z: ((X + 6) / 11) ** 2 + (Z / 11) ** 2 < 1, "birch_planks", only=lambda q: is_air[q])
    v.box(-7, f0 - 1, 5, -5, f0 - 1, 12, "bricks"); v.box(-7, f0, 6, -5, f0 + 2, 14, AIR)
    for k in range(f0 - G + 1): v.box(-7, G - 1, 12 + k, -5, f0 - 1 - k, 12 + k, "bricks"); v.box(-7, f0 - k, 12 + k, -5, f0 + 3 - k, 12 + k, AIR)
    v.box(-10, f0, 0, -10, y, 0, c2); [v.set(-9, h, 0, "ladder[facing=east]") for h in range(f0, y + 1)]
    for a in np.arange(.4, 6.2, .9): x, z = -6 + 11.4 * math.cos(a), 11.4 * math.sin(a); v.ball(x, y + 3, z, 1.3, "light_blue_stained_glass", only=lambda q: ~is_air[q])
    v.set(-6, y - 1, 0, "lantern[hanging=true]"); v.set(-6, f0, -3, "smoker"); v.set(-4, f0, -3, "crafting_table"); v.box(-3, f0, 1, -2, f0, 1, "birch_slab[type=top]"); v.box(-10, f0, -4, -10, f0 + 1, -4, "barrel[facing=up]"); v.set(-5, y + 1, 4, "red_bed[facing=west,part=foot]"); v.set(-6, y + 1, 4, "red_bed[facing=west,part=head]"); v.set(-6, y + 7, 0, "shroomlight")
    v.chest(-6, y + 1, -6, "south", "rich", hoard=True); v.chest(-1, f0, 3, "west", "home"); v.book(-2, y + 1, -3, "west")
    return -6, v.level(2, -6, 26), 27


@marvel("bell", "the Bell That Fell", 32, "flat", None, 9, rise=35, down=8, weight=1.3,
        hint="The great bell lies {way} of here, on its side. On certain nights you can feel it in your teeth.",
        book=("On the Tolling", "Deaf Marten, Ringer", [
            "It rang once. That was the plan, and it went well.",
            "What nobody had asked was how long it would go on ringing. It was four years. I am told that it was a lovely note.",
            "When it finally stopped, it fell over. I think it was tired. Live in it if you like. Do not, whatever you do, hum."]))
def bell(v, r):
    v.clear(26)
    G = v.level(9)
    F = Frame(-7, G + 7, 0, r.f(-9, 9), r.f(-9, -5), 0)                       # u from crown to mouth
    skin = Mix("waxed_exposed_copper*4 waxed_exposed_cut_copper*2 waxed_weathered_copper*3 gold_block*.3")
    rad = lambda U: 5.2 + 3.6 * np.clip(U / 20, 0, 1) + 3.4 * np.clip((U - 14) / 7, 0, 1) ** 2

    def f(put, U, H, S):
        d, n = np.hypot(H, S), noise(r, U.shape, 5)
        crack = np.abs(np.arctan2(S, H) + .9 + .13 * np.sin(U * .9)) < .02 + .012 * np.clip(U - 5, 0, 30)
        R = np.where(U < 0, np.sqrt(np.clip(27 - U * U, 0, 99)), rad(U))
        put((d <= R) & (U < 21), skin); put((d <= R) & ((np.abs(U - 17) < .7) | (np.abs(U - 3) < .7) | (U > 20)), "gold_block")
        put((d < R - 1.5) & (U > -3) & (U <= 22), AIR); put(crack & (U > 5) & (d > 3) & (d < 14) & (H > -4), AIR)
        put((d < R - 1) & (H < -4.5) & (U > -3) & (U < 23), "spruce_planks")
    v.solid(F, (-6, -13, -13), (23, 13, 13), f)
    v.rod(F, (-6, 0, 0), (-11, 0, 0), 1.4, "polished_deepslate"); v.hoop(F.at(-13, 0, 0), 3, 1, "polished_deepslate", (0, 0, 1))
    v.tube([F.at(-2, 0, 0), F.at(19, -5, 2)], .9, "polished_deepslate"); v.ball(*F.at(21, -4.6, 2), 2.6, "polished_deepslate")
    v.skirt(-4, 0, 16, G + 1)
    v.solid(F, (-3, -4.4, -9), (24, 6, 9), lambda put, U, H, S: put((np.hypot(H, S) < rad(U) - 1.7) & np.isin(v.view(*(np.array([F.at(u, h, s) for u in (-3, 24) for h in (-4.4, 6) for s in (-9, 9)]).min(0) - 1), *(np.array([F.at(u, h, s) for u in (-3, 24) for h in (-4.4, 6) for s in (-9, 9)]).max(0) + 1))[0], [B("dirt"), B("sand"), B("stone"), B("snow_block"), B("red_sand")]), AIR))
    x, y, z = F.cell(22, -4, -4); v.steps(x, z, 1, 0, y, "coarse_dirt")                                          # a way in over the lip
    v.box(*F.cell(20, -4, -5), *(np.array(F.cell(22, 0, -3)) + (0, 2, 0)), AIR)
    v.chest(*F.at(-1, 0, 2), "east", "rich", hoard=True); v.chest(*F.at(8, 0, -4), theme="home"); v.book(*F.at(3, 0, -2), "east"); c = F.cell(4, 0, 3); v.set(c[0], v.down(*c), c[2], "campfire"); c = F.cell(12, 0, 5); v.set(c[0], v.down(*c), c[2], "lantern"); c = F.cell(6, 0, -5); v.set(c[0], v.down(*c), c[2], "barrel[facing=up]")
    x, y, z = F.cell(33, 0, -4)
    return x, v.level(1, x, z), z
