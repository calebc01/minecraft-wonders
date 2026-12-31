"""Ordinary things, several sizes too large."""
import math
import numpy as np
from ..blocks import AIR, B, is_air
from ..voxel import Mix, noise
from .sky import cottage
from .stage import Frame, SEA, curve, marvel, tree

HUES = ["red", "orange", "yellow", "lime", "light_blue", "blue", "purple", "magenta", "pink", "cyan"]


@marvel("painting", "the Painting You Can Enter", 28, "flat", None, 11, rise=45, down=6, weight=1.7,
        hint="They left a picture out in the weather {way} of here. It has weather of its own.",
        book=("Exhibition Notes", "the Curator", [
            "Landscape with Cottage. Artist unknown. Size: larger than it was last year.",
            "Visitors are asked not to touch the canvas. Visitors are asked not to climb into the canvas. Visitors are asked to come out of the canvas by five o'clock.",
            "The small figure at the window was not in the original. He waves. We have decided to wave back."]))
def painting(v, r):
    v.clear(rect=(-24, -20, 24, 22))
    G = v.level(12)
    v.base(lambda X, Z: (np.abs(X) < 24) & (Z > -19) & (Z < 9), G - 1, "dirt", v.soil(), 40)
    w, h, y = 18, 25, G + 2
    v.box(-w - 1, y - 2, -18, w + 1, y + h + 1, 0, "dark_oak_planks"); v.box(-w, y, -17, w, y + h, 0, AIR)
    dusk = r.ch(.4)
    sky = ["orange", "pink", "magenta", "purple", "blue"] if dusk else ["white", "light_blue", "light_blue", "light_blue", "blue"]
    n = noise(r, (2 * w + 1, 4), 9)
    for x in range(-w, w + 1):                                  # sky on the back and round the sides, in flat bands
        for q in range(h + 1): v.set(x, y + q, -17, f"{sky[min(4, int(q / h * 5 + .4 * math.sin(x * .5)))]}_concrete")
        v.box(x, y + h, -17, x, y + h, -1, f"{sky[4]}_concrete")
    for q in range(h + 1):
        for x in (-w, w): v.box(x, y + q, -17, x, y + q, -1, f"{sky[min(4, int(q / h * 5))]}_concrete")
    v.disk((8, y + 17, -16), 3.4, "shroomlight" if dusk else "ochre_froglight", (0, 0, 1), .5)
    for x, q in ((-9, 19), (0, 14), (13, 21)): v.box(x - 3, y + q, -16, x + 3, y + q, -16, "white_concrete"); v.box(x - 1, y + q + 1, -16, x + 2, y + q + 1, -16, "white_concrete")
    for x in range(-w + 1, w):                                  # hills, each in one flat colour
        for z, c, base, amp in ((-15, "cyan_terracotta", 9, 4), (-13, "green_concrete", 6, 3), (-11, "lime_concrete", 3, 2)):
            t = int(base + amp * math.sin(x * .23 + z) + 2 * n[x + w, (z + 15) // 2]); v.box(x, y, z - 1, x, y + max(1, t), z, c)
    v.box(-w + 1, y - 1, -10, w - 1, y - 1, -1, Mix("lime_wool*4 green_wool")); v.box(-w + 1, y - 1, -5, -4, y - 1, -3, "light_blue_stained_glass"); v.box(-w + 1, y - 2, -5, -4, y - 2, -3, "sea_lantern")
    cottage(v, 8, y, -7, "birch", "mangrove"); v.box(8, y - 1, -4, 8, y - 1, 0, "dirt_path")
    tree(v, -11, -8, "cherry", 6, y); tree(v, -4, -8, "oak", 6, y)
    for _ in range(16): x, z = r.i(-w + 2, w - 2), r.i(-9, -1); v.put(x, y, z, r.pick(["poppy", "cornflower", "allium", "oxeye_daisy"])) if v.get(x, y - 1, z) in (B("lime_wool"), B("green_wool")) else None
    gold = Mix("gold_block*6 raw_gold_block")
    for a in (0, 1, 2): v.box(-w - 3, y - 3 + a, 1, w + 3, y - 3 + a, 3 - (a == 1), gold); v.box(-w - 3, y + h + 1 + a, 1, w + 3, y + h + 1 + a, 3 - (a == 1), gold); v.box(-w - 3 + a, y - 3, 1, -w - 3 + a, y + h + 3, 3 - (a == 1), gold); v.box(w + 1 + a, y - 3, 1, w + 1 + a, y + h + 3, 3 - (a == 1), gold)
    for x in (-w - 2, 0, w + 2):
        for q in (y - 2, y + h + 2): v.ball(x, q, 3, 2, gold, rz=1.2)
    v.steps(0, 4, 0, 1, y, "oak_planks", 2); v.box(-2, y - 3, 1, 2, y - 1, 3, "oak_planks"); v.box(-2, y, 1, 2, y + 3, 4, AIR)
    v.chest(6, y, -8, "east", "rich", hoard=True); v.book(9, y, -8, "south"); v.chest(-14, y, -7, "south", "common")
    return 0, v.level(2, 0, 16), 17


@marvel("piano", "the Giant's Piano", 26, "flat", None, 10, rise=35, down=6, weight=1.6,
        hint="Walk across the white stones {way} of here. Then walk across them again, but better.",
        book=("Practice Makes", "a Very Small Pianist", [
            "It takes me four minutes to run a scale.",
            "I can do chords, if I bring the family. Grandmother is our bass.",
            "We gave a concert at midwinter. Nobody came, but a long way off, behind the hills, something clapped. Twice. Very slowly."]))
def piano(v, r):
    v.clear(24)
    G = v.level(10)
    v.base(lambda X, Z: (np.abs(X) < 19) & (Z > -21) & (Z < 14), G - 1, "dirt", v.soil(), 30)
    k = r.pick(["black_concrete", "black_concrete", "white_concrete", "red_concrete"]); y = G + 5
    for x, z in ((-15, 5), (15, 5), (0, -16)): v.cyl(x, z, 1.6, G - 1, y - 2, k); v.cyl(x, z, 2, G, G, "gold_block")
    outline = lambda X, Z: (np.abs(X) < 17) & (Z < 9) & (Z > np.where(X < -4, -18, -18 + (np.maximum(0, X + 4) / 21.0) ** 1.5 * 19))
    v.where((-17, y - 1, -20, 17, y + 4, 9), lambda X, Y, Z: outline(X, Z), k); v.where((-17, y + 1, -20, 17, y + 4, -1), lambda X, Y, Z: outline(X, Z) & outline(X + 1, Z) & outline(X - 1, Z) & outline(X, Z - 1), AIR)
    v.where((-17, y, -20, 17, y, -1), lambda X, Y, Z: outline(X, Z) & outline(X, Z - 1), Mix("stripped_spruce_wood*3 spruce_planks"))
    v.box(-16, y + 1, -1, 16, y + 4, 9, AIR); v.box(-16, y + 1, -1, 16, y + 4, -1, k)
    for i, x in enumerate(range(-14, 15, 2)): v.tube([(x, y + 1, -2), (x * .72 - 3, y + 1, -4 - (14 - i) * .85)], .35, "gold_block" if i % 3 else "iron_block", only=lambda q: is_air[q])
    # Fourteen white keys. Stand on one: the plate powers the key, and the key sounds the note block at its end.
    for i, note in enumerate((1, 3, 5, 6, 8, 10, 11, 13, 15, 17, 18, 20, 22, 23)):
        x = -14 + 2 * i
        v.box(x, y, 0, x + 1, y, 7, "smooth_quartz" if i % 2 else "white_concrete"); v.box(x, y, 8, x + 1, y, 8, f"note_block[instrument=pling,note={note},powered=false]"); v.box(x, y - 1, 8, x + 1, y - 1, 8, "glowstone")
        v.box(x, y + 1, 7, x + 1, y + 1, 7, "heavy_weighted_pressure_plate[power=0]")
        if i % 7 not in (1, 4) and i < 13: v.box(x + 1, y + 1, 0, x + 2, y + 1, 4, "polished_blackstone")
    v.box(-17, y - 1, 8, -15, y + 2, 9, k); v.box(15, y - 1, 8, 17, y + 2, 9, k); v.box(-16, y - 1, 9, 16, y, 9, k)
    # Its lid, propped open.
    v.where((-17, y + 4, -20, 17, y + 32, 0), lambda X, Y, Z: outline(X * 1.0, Z) & (np.abs((X + 17) * .8 - (Y - y - 4)) < .75), k); v.tube([(14, y + 2, -4), (12, y + 27, -7)], .5, "stripped_oak_log")
    v.box(-9, y + 5, -1, 9, y + 5, -1, k); v.box(-6, y + 6, -2, 6, y + 12, -2, "white_concrete"); v.box(0, y + 6, -2, 0, y + 12, -2, "light_gray_concrete")
    for x, q in ((-5, 7), (-3, 9), (-2, 10), (2, 8), (3, 10), (5, 11)): v.set(x, y + q, -1, "black_concrete"); v.set(x, y + q + 1, -1, "black_concrete")
    v.box(-8, G + 3, 17, 8, G + 4, 21, k); v.box(-8, G + 5, 17, 8, G + 5, 21, "red_wool"); [v.box(x, v.ground_at(x, z) - 1, z, x, G + 2, z, k) for x in (-7, 7) for z in (18, 20)]
    g = v.ground_at(-19, 6) + 1; v.box(-18, g - 1, 6, -18, y, 6, k); v.ladder(-19, 6, g, y, "west"); v.box(-19, y + 1, 5, -15, y + 3, 6, AIR); v.box(-18, y, 5, -15, y, 7, k); v.box(-18, y + 1, 5, -16, y + 3, 7, AIR)
    v.box(-15, y + 1, -1, -15, y + 2, -1, AIR)
    v.chest(-8, y + 1, -9, "south", "rich", hoard=True); v.book(-12, y + 1, -4, "south"); v.chest(-15, y + 1, -4, "east", "home")
    return -20, g, 6


@marvel("clock", "the Clock That Fell Off Time", 28, "flat", None, 13, rise=45, down=8, weight=1.5,
        hint="It is always twenty past four {way} of here. I went for an hour, and it was twenty past four.",
        book=("Winding Instructions", "the Keeper", [
            "Wind once a day. Don't ask which day.",
            "When it came down, the birds stopped in the air. Only for a moment. Then they went on, but they'd lost their place in the song.",
            "I've mended all of it except the part that makes it matter. It's very quiet. I am still, I think, thirty-four."]))
def clock(v, r):
    v.clear(26)
    G = v.level(12)
    n = np.array([0, .42, .9]); n /= np.linalg.norm(n)
    c = np.array([0, G + 13.0, 2.0]); R = 18
    up = np.array([0, n[2], -n[1]]); e = np.array([1.0, 0, 0])
    P = lambda a, d, o=0.0: tuple(c + (e * math.sin(a) + up * math.cos(a)) * d + n * o)
    v.where((-12, G - 1, -20, 12, G + 9, 4), lambda X, Y, Z: X == X, "deepslate_bricks"); v.box(-11, G, -19, 11, G + 8, 3, AIR)
    v.disk(tuple(c - n * 1.6), R, Mix("waxed_cut_copper*3 waxed_exposed_cut_copper"), tuple(n), 1.0); v.disk(tuple(c), R, Mix("smooth_quartz*7 white_concrete*2"), tuple(n), .9); v.hoop(tuple(c), R + 1, 1.7, Mix("gold_block*5 raw_gold_block"), tuple(n))
    for k in range(12): a = k * math.pi / 6; v.tube([P(a, R - 5, 1.3), P(a, R - 2, 1.3)], .9 if k % 3 == 0 else .5, "black_concrete")
    v.disk(P(0, 0, 1), 2, "gold_block", tuple(n), .8); h = math.radians(130); m = math.radians(120 + r.f(-4, 4))
    v.tube([P(h + math.pi, 3, 2), P(h, 9, 2)], .9, "polished_blackstone"); v.tube([P(m + math.pi, 4, 3.2), P(m, 14, 3.2)], .7, "polished_blackstone"); v.tube([P(m, 13, 3.2), P(m, 15, 3.2)], 1.3, "polished_blackstone")
    for _ in range(9): a, d = r.f(0, 6.28), r.f(3, R - 1); v.ball(*P(a, d, .6), r.f(.7, 1.5), AIR, only=lambda q: q == B("smooth_quartz"))
    v.where((-11, G, -19, 11, G + 8, 1), lambda X, Y, Z: (Y - c[1]) * n[1] + (Z - c[2]) * n[2] < -3.2, AIR)
    # The works. One wheel has rolled away.
    for x, y, z, q, ax in ((-5, G + 4, -14, 4, (0, 0, 1)), (1, G + 5, -13, 3, (0, 0, 1)), (6, G + 3, -14, 3.4, (0, 0, 1)), (-9, G + 3, -8, 3, (1, 0, 0))):
        v.disk((x, y, z), q, "waxed_cut_copper", ax, .5, rin=q * .55); v.disk((x, y, z), 1, "gold_block", ax, .5)
        for k in range(8): a = k * math.pi / 4; p = (x + q * math.cos(a), y + q * math.sin(a), z) if ax[2] else (x, y + q * math.sin(a), z + q * math.cos(a)); v.tube([(x, y, z), p], .4, "waxed_cut_copper")
    g = v.ground_at(19, 14); v.disk((19, g + 5, 14), 6, "waxed_exposed_cut_copper", (.4, .25, 1), .8, rin=3.6); v.disk((19, g + 5, 14), 1.4, "gold_block", (.4, .25, 1), .8)
    for k in range(6): a = k * 1.047; v.tube([(19, g + 5, 14), (19 + 5.5 * math.cos(a), g + 5 + 5.5 * math.sin(a), 14 - 2 * math.cos(a))], .5, "waxed_exposed_cut_copper")
    v.box(12, G, -12, 13, G + 2, -10, AIR); v.box(13, G - 1, -13, 15, G - 1, -9, "deepslate_bricks"); v.steps(14, -11, 1, 0, G, "deepslate_bricks")
    v.set(10, G, -8, "lantern"); v.set(-10, G, -17, "lantern"); v.set(0, G, -18, "lantern")
    v.chest(-10, G, -14, "east", "rich", hoard=True); v.chest(9, G, -17, "south", "smith"); v.book(3, G, -8, "south")
    return 23, v.level(2, 23, -11), -11


@marvel("books", "the Unreturned Books", 24, "flat", None, 11, rise=48, down=6, weight=1.6,
        hint="Someone has left their reading in a pile {way} of here. I walked round it, and it took me until lunch.",
        book=("Overdue", "Head Librarian", [
            "Dear reader. Our records show that you have borrowed six volumes and have had them for nine hundred years.",
            "The fine stands at one kingdom, two rivers and the color green. We would settle for the river.",
            "P.S. We note that people are living in Volume Two. Kindly return it with the people in."]))
def books(v, r):
    v.clear(22)
    G = v.level(11)
    v.base(lambda X, Z: np.hypot(X, Z) < 17, G - 1, "dirt", v.soil(), 48)
    y, N = G, r.i(5, 6)
    hue = r.shuffled(HUES + ["brown", "green"])
    frames = []
    for k in range(N):
        L, W, T = r.i(12, 15), r.i(9, 11), 6 if k < 2 else r.i(4, 6)
        F = Frame(0, y, 0, r.f(-14, 14) + (90 if k % 3 == 2 else 0)); c = hue[k]

        def f(put, U, H, S):
            b = (np.abs(U) < L) & (np.abs(S) < W) & (H > -.5) & (H < T + .5)
            put(b, f"{c}_concrete"); put(b & (S > -W + 1.2) & (np.abs(U) < L - .8) & (H > .5) & (H < T - .5), Mix("white_concrete*3 smooth_quartz*2 bone_block*2")); put(b & (S < -W + 1.2) & (np.abs(np.abs(U) - L * .6) < .8), "gold_block")
            put(b & (np.abs(np.abs(U) - L + 2) < .5) & (H > T - .5), "gold_block"); put(b & (S > -W + 2.5) & (S < W - 1.6) & (np.abs(U) < L - 2) & (H > .5) & (H < T - .5), AIR)
        v.solid(F, (-L - 1, -1, -W - 1), (L + 1, T + 1, W + 1), f); frames.append((y, T, F)); y += T + 1
    v.box(-1, G + 1, 4, 1, G + 3, 14, AIR); v.steps(0, 12, 0, 1, G + 1, "smooth_quartz")
    v.box(3, G + 1, -1, 3, y - 1, -1, "stripped_oak_log"); v.ladder(3, 0, G + 1, y - 1, "south"); v.box(3, y, 0, 3, y + 2, 0, AIR)
    for q, T, F in frames:
        v.set(-3, q + 1, 3, "lantern"); v.box(-5, q + 1, -4, -2, q + min(3, T - 1), -4, "bookshelf")
    # Left open at the page, with a candle to read by.
    for s in (-1, 1):
        for x in range(1, 9): v.box(s * x, y, -5, s * x, y + int(1.6 * math.sin(x * .38)), 6, "white_concrete", only=lambda q: is_air[q]) if s * x != 3 else v.box(3, y, -5, 3, y, -2, "white_concrete")
        for z in range(-3, 5, 2): v.box(s * 6, y + 2, z, s * 5, y + 2, z, "gray_carpet")
    v.cyl(-10, -5, 1.4, y, y + 5, "smooth_quartz"); v.set(-10, y + 6, -5, "shroomlight"); v.tube(curve([(5, y + 2, 6), (6, y + 1, 11), (7, y - 7, 12)]), .7, "red_wool")
    q = frames[1][0]; v.chest(-6, q + 1, 0, "east", "library"); q = frames[-1][0]; v.chest(-5, q + 1, 1, "east", "rich", hoard=True); v.book(-2, frames[2][0] + 1, 0, "east")
    return 0, v.level(2, 0, 20), 20


@marvel("boot", "the Boot", 22, "flat", None, 11, rise=45, down=6, weight=1.5,
        hint="There was an old giant who lived {way} of here. He left in a hurry, hopping.",
        book=("Household Accounts", "She Who Lives in the Shoe", [
            "Bread, eleven loaves. Broth, one cauldron. Children: I counted fourteen at breakfast and seventeen at supper.",
            "The roof leaks at the third lace. In summer the whole house smells of feet, and we've stopped wondering whose.",
            "Sometimes at night the ground shakes, evenly. Left. Left. Left."]))
def boot(v, r):
    v.clear(20)
    G = v.level(10)
    v.base(lambda X, Z: (np.abs(X - 1) < 19) & (np.abs(Z) < 10), G - 1, "dirt", v.soil(), 4)
    c = r.pick(["brown_terracotta*5 brown_concrete*2 granite", "red_terracotta*5 brown_terracotta", "green_terracotta*5 green_concrete", "black_terracotta*4 gray_terracotta*2"])
    skin, H = Mix(c), 26
    leg = lambda X, Y, Z, k=0: (((X + 8) / (8 - k)) ** 2 + (Z / (7.4 - k)) ** 2 < 1) & (Y >= G)
    foot = lambda X, Y, Z, k=0: (np.abs((X - 2) / (15.5 - k)) ** 3 + np.abs(Z / (8 - k)) ** 3 < 1) & (Y < G + 5 + 6.5 * np.sqrt(np.clip(1 - ((X + 2) / 20.0) ** 2, 0, 1)) - k) & (Y >= G)
    bx = (-18, G, -9, 19, G + H, 9)
    v.where(bx, lambda X, Y, Z: leg(X, Y, Z) | foot(X, Y, Z), skin); v.where(bx, lambda X, Y, Z: leg(X, Y, Z, 1.4) | foot(X, Y, Z, 1.4), AIR)
    v.where((-18, G - 1, -9, 19, G, 9), lambda X, Y, Z: (np.abs((X - 2) / 17) ** 3 + np.abs(Z / 8.8) ** 3 < 1) & ((X < -5) | (X > 1) | (Y > G - 1)), "dark_oak_planks")
    v.where((-18, G + H - 3, -9, 1, G + H, 9), lambda X, Y, Z: (((X + 8) / 8.7) ** 2 + (Z / 8.1) ** 2 < 1) & ~leg(X, Y, Z, 1.4), "white_wool")
    fl = [G + 1, G + 8, G + 15]
    for q in fl[1:]: v.where((-18, q - 1, -9, 1, q - 1, 9), lambda X, Y, Z: leg(X, Y, Z, 1.4), "spruce_planks")
    for k in range(5): q = G + 10 + k * 3; [v.tube([(0.2 - (k > 3) * .4, q, s * 3), (0.6, q + 2, -s * 3)], .6, "yellow_wool") for s in (-1, 1)]
    for k in range(10): v.where((-19, G + H + k, -10, 3, G + H + k, 10), lambda X, Y, Z: ((X + 8) / (10 - k)) ** 2 + (Z / (9.4 - k * .94)) ** 2 < 1, "dark_oak_planks" if k % 2 else "spruce_planks"); 
    v.box(-13, G + H, -4, -12, G + H + 9, -3, "bricks"); v.set(-12, G + H + 10, -3, "campfire")
    for x, q, z in ((-8, G + 10, 7), (-8, G + 17, 7), (-8, G + 10, -7), (-8, G + 17, -7), (-15, G + 10, 0), (8, G + 5, 7), (3, G + 5, -7), (12, G + 5, 6)): v.ball(x, q, z, 1.5, "yellow_stained_glass", only=lambda a: ~is_air[a])
    v.box(-9, G + 1, 5, -7, G + 3, 10, AIR); v.box(-9, G, 6, -7, G, 9, "dark_oak_planks"); v.steps(-8, 9, 0, 1, G + 1, "cobblestone")
    v.box(-13, G + 1, -1, -13, fl[-1] - 1, -1, "stripped_spruce_log"); v.ladder(-13, 0, G + 1, fl[-1] - 1, "south")
    for k, z in enumerate((-4, -1, 2, 4)): v.set(4 + k * 2, G + 1, z, "red_bed[facing=east,part=head]"); v.set(3 + k * 2, G + 1, z, "red_bed[facing=east,part=foot]")
    for q in fl: v.set(-5, q, -3, "lantern")
    v.set(-4, G + 1, 3, "smoker"); v.set(-4, fl[1], 2, "crafting_table"); v.set(-10, fl[1], -4, "bookshelf")
    v.chest(-7, fl[2], -4, "south", "rich", hoard=True); v.chest(-5, fl[1], 4, "north", "home"); v.book(-10, fl[2], 3, "east")
    return -8, v.level(2, -8, 17), 17


@marvel("cards", "the House of Cards", 26, "flat", None, 10, rise=48, down=6, weight=1.5,
        hint="Don't sneeze {way} of here.",
        book=("The Rules", "the Dealer", [
            "Nobody has ever won. That isn't in the rules; it is only something that I've noticed.",
            "You may leave the table whenever you wish. The table is now four miles wide.",
            "I built this out of the hand that I was dealt. I'm told that you're not supposed to do that. I am told it is very good, though."]))
def cards(v, r):
    v.clear(24)
    G = v.level(11)
    v.base(lambda X, Z: (np.abs(X) < 23) & (np.abs(Z) < 11), G - 1, "dirt", v.soil(), 46)
    T, W = 13, 7
    # Pips, five by five.
    pips = {"h": ["01010", "11111", "11111", "01110", "00100"], "d": ["00100", "01110", "11111", "01110", "00100"], "s": ["00100", "01110", "11111", "10101", "00100"], "c": ["01110", "01110", "11111", "11011", "00100"]}

    def pip(kind, at, put):
        for i, row in enumerate(pips[kind]):
            for k, on in enumerate(row):
                if on == "1": put(*at(k - 2, 2 - i), "red_concrete" if kind in "hd" else "black_concrete")
    for t in range(3):
        y = G + t * (T + 1)
        for i in range(3 - t):
            x0 = (i - (2 - t) / 2) * 14
            for s in (-1, 1):
                lean = lambda Y: x0 + s * (T - (Y - y)) * .46
                v.where((int(x0) - 9, y, -W, int(x0) + 9, y + T - 1, W), lambda X, Y, Z: np.abs(X - lean(Y)) < .75, "white_concrete")
                kind = r.pick(list("hdsc"))
                pip(kind, lambda a, b: (round(lean(y + 6 + b) + s * .3), y + 6 + b, a), v.set); v.set(round(lean(y + 11) + s * .3), y + 11, -W + 1, "red_concrete" if kind in "hd" else "black_concrete"); v.set(round(lean(y + 1) + s * .3), y + 1, W - 1, "red_concrete" if kind in "hd" else "black_concrete")
        if t < 2:
            for i in range(2 - t): x = (i - (1 - t) / 2) * 14; v.box(round(x - 10), y + T, -W, round(x + 10), y + T, W, "white_concrete"); pip(r.pick(list("hdsc")), lambda a, b: (round(x) + b, y + T, a), v.set) if t else None
    for _ in range(4):                                                       # a few that didn't stay up
        x, z = r.pick([-1, 1]) * r.i(8, 18), r.pick([-1, 1]) * r.i(14, 17); g = v.ground_at(x, z) + 1; v.box(x - 4, g, z - 3, x + 4, g, z + 3, "white_concrete"); pip(r.pick(list("hdsc")), lambda a, b: (x + b, g, z + a), v.set)
    y2 = G + T + 1; v.steps(0, 10, 0, 1, G, "gravel", 2)
    v.box(7, G, -3, 7, y2 + T, -3, "stripped_birch_log"); v.box(7, G, -2, 7, y2 + T, -2, AIR); v.ladder(7, -2, G, y2 + T, "south"); v.box(6, y2 + T + 1, -3, 8, y2 + T + 3, -1, AIR); v.box(5, y2 + T, -3, 8, y2 + T, -1, "birch_planks", only=lambda q: is_air[q])
    v.box(3, y2 + T + 1, -2, 7, y2 + T + 3, -1, AIR); v.box(-4, y2, -1, 7, y2 + 2, -1, AIR)                     # gaps to walk through
    for x in (-7, 0): v.set(x, G, 3, "lantern")
    v.chest(0, y2 + T + 1, 2, "north", "rich", hoard=True); v.chest(-7, y2, 0, "south", "common"); v.book(0, G, -3, "south"); v.box(-1, y2 + T + 1, -5, 1, y2 + T + 1, -4, "gold_block", only=lambda q: is_air[q])
    return 0, v.level(2, 0, 14), 15


@marvel("umbrella", "the Umbrella", 26, "flat", None, 12, rise=50, down=6, weight=1.4,
        hint="It never rains on one particular field {way} of here. The people under the thing are very smug about it.",
        book=("Lost Property", "Parish Clerk", [
            "Found: one umbrella. Color: several. Handle: yes. Height: we ran out of rope.",
            "Forty years now, and nobody has claimed it. Three families have moved in underneath, and there is talk of a mayor.",
            "If the owner should come back for it, we ask that he comes on a dry day."]))
def umbrella(v, r):
    v.clear(24)
    G, H, R = v.level(11), 30, 23
    v.base(lambda X, Z: np.hypot(X, Z) < 17, G - 1, "dirt", Mix("grass_block*5 moss_block"), 5)
    a, b = r.shuffled(HUES)[:2]
    y = G + H
    dome = lambda X, Y, Z, k: X ** 2 / (R - k) ** 2 + Z ** 2 / (R - k) ** 2 + ((Y - y) / (13.0 - k)) ** 2 < 1
    seg = lambda X, Z: np.floor((np.arctan2(Z, X) / np.pi + 1) * 4)
    scallop = lambda X, Z: 2.6 * np.abs(np.sin((np.arctan2(Z, X) / np.pi + 1) * 4 * np.pi))
    bx = (-R, y - 1, -R, R, y + 13, R)
    v.where(bx, lambda X, Y, Z: dome(X, Y, Z, 0) & ~dome(X, Y, Z, 1.3) & (Y >= y + scallop(X, Z)), f"{a}_wool"); v.where(bx, lambda X, Y, Z: seg(X, Z) % 2 == 0, f"{b}_wool", only=lambda q: q == B(f"{a}_wool"))
    for k in range(8):
        t = k * math.pi / 4; v.tube(curve([(0, y + 11, 0), (R * .6 * math.cos(t), y + 8.5, R * .6 * math.sin(t)), ((R - 1) * math.cos(t), y, (R - 1) * math.sin(t))]), .4, "iron_block"); v.tube([(0, y - 3, 0), (R * .55 * math.cos(t), y + 8, R * .55 * math.sin(t))], .35, "light_gray_concrete", only=lambda q: is_air[q])
        v.set(round((R - 1) * math.cos(t)), y - 1, round((R - 1) * math.sin(t)), "lantern[hanging=true]") if not v.air(round((R - 1) * math.cos(t)), y, round((R - 1) * math.sin(t))) else None
    v.tube([(0, G - 2, 0), (0, y + 15, 0)], 1, "stripped_dark_oak_wood"); v.box(0, y + 16, 0, 0, y + 18, 0, "gold_block")
    v.disk((0, y - 4, 0), 4.6, "spruce_planks", t=.5); v.box(0, G, 2, 0, y - 1, 2, AIR); v.ladder(0, 2, G, y - 4, "south"); v.box(0, y - 3, 1, 0, y - 1, 3, AIR)
    for t in np.arange(0, 6.28, .4): v.set(round(4.6 * math.cos(t)), y - 3, round(4.6 * math.sin(t)), "spruce_fence")
    cottage(v, -10, G, -5, "oak", "spruce"); cottage(v, 10, G, -5, "birch", "dark_oak"); cottage(v, 0, G, -11, "spruce", "mangrove")
    v.box(-1, G - 1, 3, 1, G - 1, 14, "dirt_path"); v.box(-10, G - 1, 0, 10, G - 1, 1, "dirt_path"); tree(v, -11, 8, "oak", 5, G); tree(v, 11, 8, "cherry", 5, G)
    v.chest(3, y - 3, 0, "west", "rich", hoard=True); v.chest(-8, G, -5, "west", "home"); v.book(3, G, 6, "west")
    return 0, v.level(2, 0, 20), 20


@marvel("cage", "the Aviary", 26, "flat", None, 11, rise=50, down=6, weight=1.4,
        hint="Somebody caught a wood {way} of here, and put it in a cage.",
        book=("Care and Feeding", "the Keeper of the Wood", [
            "It wants water on Mondays and a story on Fridays. It likes the ones with bears in.",
            "I left the door open once. In the morning there was one sapling on the wrong side of the bars. It had gone about a yard, and it looked frightened. I brought it in again.",
            "Now I leave the door open always. It has never once gone. I think about that a good deal."]))
def cage(v, r):
    v.clear(24)
    G, R, H = v.level(11), 18, 22
    v.base(lambda X, Z: np.hypot(X, Z) < R + 2, G - 1, "stone_bricks", Mix("grass_block*4 moss_block*2 podzol"), 44)
    v.cyl(0, 0, R + 2, G - 1, G, "gold_block", R - .6); bar = "gold_block"
    for k in range(24):
        a = k * math.pi / 12; x, z = R * math.cos(a), R * math.sin(a)
        v.tube(curve([(x, G, z), (x, G + H * .55, z), (x * .98, G + H, z * .98), (x * .62, G + H + 10, z * .62), (0, G + H + 14, 0)]), .4, bar if k % 2 else "waxed_cut_copper")
    for q in (8, 16, H): v.hoop((0, G + q, 0), R, .6, bar)
    v.ball(0, G + H + 15, 0, 2, bar); v.hoop((0, G + H + 20, 0), 3.4, .8, bar, (0, 0, 1))
    v.box(-2, G, R - 2, 2, G + 5, R + 2, AIR); v.tube([(3, G + 6, R + .5), (3, G, R + .5)], .4, bar); v.box(-2, G - 1, R - 2, 2, G - 1, R + 2, "stone_bricks")
    for k in range(6): v.box(3 + k, G, R + 1 + k // 2, 3 + k, G + 5, R + 1 + k // 2, "iron_bars")                             # the door, standing open
    for _ in range(9):
        a, d = r.f(0, 6.28), r.f(5.5, 13); x, z = round(d * math.cos(a)), round(d * math.sin(a))
        if abs(x) > 2 or z < 0: tree(v, x, z, r.pick(["oak", "birch", "cherry", "oak", "spruce"]), r.i(5, 10), G)
    v.box(-1, G - 1, 2, 1, G - 1, R, "dirt_path"); v.disk((0, G - 1, -2), 3, "water", t=.5)
    v.tube([(-12, G + 15, 0), (12, G + 15, 0)], .6, "stripped_oak_log"); [v.box(x, G + 16, 0, x, G + 31 - abs(x) // 2, 0, "iron_chain[axis=y]", only=lambda q: is_air[q]) for x in (-9, 9)]; v.ball(-4, G + 17, 0, 1.5, "yellow_wool"); v.ball(-2.6, G + 18.6, 0, 1, "yellow_wool"); v.set(-1, G + 18, 0, "orange_concrete"); v.tube([(-5, G + 17, 0), (-8, G + 15, 0)], .5, "yellow_wool")          # and one bird
    v.box(5, G, 0, 5, G + 15, 0, "stripped_oak_log"); v.box(5, G, 1, 5, G + 18, 1, AIR); v.ladder(5, 1, G, G + 15, "south"); v.box(4, G + 16, 0, 8, G + 18, 1, AIR); v.box(5, G + 15, 0, 9, G + 15, 0, "stripped_oak_log")
    for _ in range(60): x, z = r.i(-15, 15), r.i(-15, 15); v.put(x, G, z, r.pick(["fern", "short_grass", "lily_of_the_valley", "poppy", "red_mushroom"])) if math.hypot(x, z) < 15 and abs(x) > 1 and not v.air(x, G - 1, z) and v.get(x, G - 1, z) != B("water") else None
    v.chest(8, G + 16, 0, "west", "rich", hoard=True); v.chest(-6, G, -9, "south", "home"); v.book(4, G, 5, "west"); v.set(-4, G, 6, "lantern")
    return 0, v.level(2, 0, 23), 23


@marvel("dominoes", "the Long Dominoes", 36, "flat", None, 13, rise=30, down=6, weight=1.3,
        hint="Somebody set them up {way} of here, all in a row. Then somebody started it. Then somebody thought better of it.",
        book=("Do Not Push", "the Setter-Up", [
            "Eleven years. One slip in the ninth year, and I started again from the beginning.",
            "On the last day I placed the last one, and stood back, and a butterfly landed on the first.",
            "I ran. I got my back against the sixth. That's where I am writing this. I can't move, and I can't put down the pencil, and I'm so very happy that the rest are still up."]))
def dominoes(v, r):
    v.clear(34)
    N = 19
    A = np.linspace(0, math.pi * 1.45, N); q = 24
    pat = {1: [(0, 0)], 2: [(-1, 1), (1, -1)], 3: [(-1, 1), (0, 0), (1, -1)], 4: [(-1, 1), (1, 1), (-1, -1), (1, -1)], 5: [(-1, 1), (1, 1), (-1, -1), (1, -1), (0, 0)], 6: [(-1, 1), (1, 1), (-1, 0), (1, 0), (-1, -1), (1, -1)]}
    col, dot = r.pick([("black_concrete", "white_concrete"), ("white_concrete", "black_concrete"), ("red_concrete", "white_concrete")])
    down = r.i(5, 6)
    for k, a in enumerate(A):
        rr = q - k * .55; x, z = rr * math.cos(a) - 2, rr * math.sin(a) - 3; g = v.level(3, round(x), round(z))
        pitch = (-58 + k * 1.5 if k < down - 1 else -22 if k == down - 1 else 0)
        F = Frame(x, g - .5, z, math.degrees(a) + 90, pitch)
        w, h = 4.6, 17
        n1, n2 = r.i(1, 6), r.i(1, 6)

        def f(put, U, H, S):
            put((np.abs(U) < 1.1) & (np.abs(S) < w) & (H > -1.5) & (H < h), col); put((np.abs(U) < 1.1) & (np.abs(S) < w - .8) & (np.abs(H - h / 2) < .5), dot)
            for n, c in ((n1, h * .74), (n2, h * .25)):
                for i, j in pat[n]: put((np.abs(U) < 1.1) & (np.abs(S - i * 2.6) < .8) & (np.abs(H - c - j * 2.4) < .8), dot)
        v.solid(F, (-2, -2, -5), (2, h, 5), f)
        if k == N - 1: end = (x, g, z, a)
        if k == down: held = (round((rr) * math.cos(a) - 2 + 3 * math.cos(a + 1.57)), round(rr * math.sin(a) - 3 + 3 * math.sin(a + 1.57)))
    # The last one is thicker than the others, and has a door.
    x, g, z, a = end; x, z = round(x), round(z)
    v.box(x - 4, g - 2, z - 4, x + 4, g + 19, z + 4, col); v.box(x - 3, g, z - 3, x + 3, g + 5, z + 3, AIR); v.box(x - 3, g + 7, z - 3, x + 3, g + 12, z + 3, AIR); v.box(x, g, z + 4, x, g + 2, z + 4, AIR); v.base(lambda X, Z: (np.abs(X - x) < 2) & (Z > z + 4) & (Z < z + 8), g - 1, "dirt", v.soil(), 3)
    for i, j in pat[6]:
        for t in (4, 14): [v.box(x + s * 4, g + t + j * 2 - 1 + 2, z + i * 2, x + s * 4, g + t + j * 2 + 2, z + i * 2, dot) for s in (-1, 1)]
    v.box(x - 3, g, z - 2, x - 3, g + 6, z - 2, "stripped_oak_log"); v.ladder(x - 3, z - 1, g, g + 6, "south"); v.box(x - 3, g + 7, z - 1, x - 3, g + 8, z - 1, AIR)
    v.set(x + 2, g, z - 2, "lantern"); v.set(x + 2, g + 7, z - 2, "lantern")
    v.chest(x + 3, g + 7, z + 1, "west", "rich", hoard=True); v.chest(x + 3, g, z + 1, "west", "home"); hy = v.ground_at(*held) + 1; v.set(held[0], hy, held[1], AIR); v.book(held[0], hy, held[1], "south")
    v.set(held[0] + 1, hy, held[1], "lantern")
    return x, v.level(1, x, z + 7), z + 7


@marvel("pinwheels", "the Pinwheel Field", 32, "flat", None, 13, rise=45, down=6, weight=1.3,
        hint="A child planted something {way} of here, a long time ago, and it came up.",
        book=("What I Planted", "Wilmot, aged 7", [
            "I planted my windmill toy because it was dead. I gave it water and I said sorry to it.",
            "Now there is lots. Mother says they'll have to be told not to grow over the road.",
            "The tall one is my one. I live in the bottom of it when I'm cross."]))
def pinwheels(v, r):
    v.clear(31)
    spots = [(0, 0, 30, 11)]
    for _ in range(200):
        x, z = r.i(-24, 24), r.i(-24, 24); R = r.i(4, 7)
        if len(spots) < 13 and math.hypot(x, z) < 27 and all(math.hypot(x - a, z - b) > 9 for a, b, *_ in spots): spots.append((x, z, r.i(9, 20), R))
    for i, (x, z, h, R) in enumerate(spots):
        g = v.level(4, x, z) if i == 0 else v.ground_at(x, z) + 1; c = r.shuffled(HUES)[:4]; ph = r.f(0, 1.57)
        v.tube([(x, g - 3, z), (x, g + h, z)], 1.2 if i == 0 else .8, "white_concrete" if i % 2 else "stripped_birch_wood")
        y, zz = g + h, z + (3 if i == 0 else 2)

        def blades(X, Y, Z):
            a = (np.arctan2(Y - y, X - x) - ph) % (math.pi / 2); d = np.hypot(X - x, Y - y); return (d <= R) & (a < 1.25 * (1 - d / (R * 1.5)) + .12)
        for k in range(4):
            v.where((x - R, y - R, zz, x + R, y + R, zz), lambda X, Y, Z: blades(X, Y, Z) & (np.floor(((np.arctan2(Y - y, X - x) - ph) / (math.pi / 2)) % 4) == k), f"{c[k]}_concrete")
        v.tube([(x, y, z), (x, y, zz + 1)], .9 if i else 1.4, "gold_block"); v.set(x, y, zz + 1 + (i == 0), "shroomlight")
        if i:
            for _ in range(8): a, b = x + r.i(-4, 4), z + r.i(-4, 4); q = v.ground_at(a, b); v.put(a, q + 1, b, r.pick(["dandelion", "red_tulip", "white_tulip", "pink_tulip", "orange_tulip"])) if v.get(a, q, b) == B("grass_block") else None
    g = v.level(4)
    v.base(lambda X, Z: np.hypot(X, Z) < 7, g - 1, "dirt", v.soil(), 6)
    v.cyl(0, 0, 5.4, g, g + 5, "stripped_birch_wood"); v.cyl(0, 0, 4.2, g, g + 5, AIR); [v.cyl(0, 0, 6.4 - k * 1.2, g + 6 + k, g + 6 + k, f"{'red' if k % 2 else 'white'}_wool") for k in range(5)]
    v.box(-1, g, 4, 1, g + 2, 7, AIR); v.box(-4, g, 0, -4, g + 5, 0, "stripped_birch_log")
    v.set(-3, g, -2, "red_bed[facing=west,part=head]"); v.set(-2, g, -2, "red_bed[facing=west,part=foot]"); v.set(3, g, -1, "lantern")
    v.chest(0, g, -3, "south", "rich", hoard=True); v.chest(3, g, 1, "west", "home"); v.book(-3, g, 2, "east")
    return 0, g, 9


@marvel("organ", "the Organ at the World's End", 28, "flat", None, 12, rise=60, down=6, weight=1.6,
        hint="When the wind's {way} you can hear a chord. It has been the same chord since my grandfather's time. We all hum it. We've stopped noticing.",
        book=("The Last Chord", "Organist, First and Only", [
            "They asked for something to be played at the end of the world. So I practiced.",
            "It takes the wind from four valleys, and the low C can only be heard by cattle.",
            "The end of the world was postponed. I had already begun. It seemed rude to stop, so I've tied down the keys, and gone to see about supper."]))
def organ(v, r):
    v.clear(26)
    G = v.level(11)
    v.base(lambda X, Z: (np.abs(X) < 24) & (np.abs(Z) < 13), G - 1, "stone_bricks", Mix("polished_andesite*4 smooth_stone*2 stone_bricks"), 58)
    metal = [Mix("waxed_copper_block*4 waxed_cut_copper"), Mix("waxed_oxidized_copper*4 waxed_oxidized_cut_copper"), Mix("gold_block*6 raw_gold_block"), Mix("light_gray_concrete*3 iron_block*2")]
    m1, m2 = r.shuffled(metal)[:2]
    v.box(-22, G, -11, 22, G + 7, -3, "dark_oak_planks"); v.box(-20, G + 1, -9, 20, G + 6, -5, AIR); v.box(-22, G + 7, -11, 22, G + 7, -3, "stripped_dark_oak_wood")
    for i in range(-6, 7):                                       # the great pipes behind, the small ones in front
        h = 24 + 20 * math.cos(i * .27) ** 2 + 4 * (i % 2); x = i * 3.4
        v.cyl(round(x), -9, 1.9, G + 8, int(G + 8 + h), m1); v.cyl(round(x), -9, .9, int(G + 12 + h * .5), int(G + 8 + h), AIR); v.box(round(x) - 1, G + 11, -7, round(x) + 1, G + 12, -7, "black_concrete"); v.cyl(round(x), -9, 2.2, G + 8, G + 8, "gold_block")
    for i in range(-10, 11): h = 9 + 7 * abs(math.sin(i * .31)); v.box(i * 2, G + 8, -5, i * 2, int(G + 8 + h), -5, m2); v.set(i * 2, G + 9, -4, "stone_button[face=wall,facing=south]")
    for s in (-1, 1): v.tube(curve([(s * 20, G + 7, -4), (s * 23, G + 22, -5), (s * 19, G + 36, -8)]), 1.1, "stripped_dark_oak_wood"); v.ball(s * 22, G + 10, -3, 2, "gold_block")
    # The console: three rows of keys that can be played.
    v.box(-6, G, -2, 6, G + 2, -1, "dark_oak_planks")
    for k in range(3): v.box(-6, G + k, -2 - k + 2, 6, G + k, 0, "dark_oak_planks") if k == 0 else None
    for i, note in enumerate((6, 8, 10, 11, 13, 15, 17, 18, 20, 22, 23)):
        x = i - 5; v.set(x, G + 2, -2, f"note_block[instrument=flute,note={note},powered=false]"); v.set(x, G + 1, -2, "clay"); v.set(x, G + 2, -1, "dark_oak_planks"); v.set(x, G + 3, -2, AIR); v.set(x, G + 1, 0, AIR); v.set(x, G + 2, 0, "polished_blackstone_button[face=wall,facing=south]")
    v.box(-6, G, 0, 6, G, 0, AIR); v.box(-2, G, 3, 2, G, 3, "dark_oak_slab[type=top]")
    v.box(-15, G, -3, -13, G + 3, -3, AIR); v.box(-15, G, -4, -13, G + 3, -4, AIR); v.box(-15, G, -6, -13, G, -5, "dark_oak_planks"); v.set(-12, G + 3, -2, "wall_torch[facing=south]"); v.box(-15, G, -4, -13, G, -4, "dark_oak_stairs[facing=north]")
    for x in (-18, -6, 6, 18): v.set(x, G + 6, -7, "lantern[hanging=true]")
    v.box(-17, G + 1, -7, 17, G + 1, -7, "white_wool"); v.box(-10, G + 1, -7, -8, G + 1, -7, AIR); v.box(4, G + 1, -7, 6, G + 1, -7, AIR)
    for z in range(5, 12, 3): [v.box(s * 4, G, z, s * 12, G, z, f"dark_oak_stairs[facing={'south'}]") for s in (-1, 1)]
    v.chest(19, G + 1, -8, "west", "rich", hoard=True); v.chest(-19, G + 1, -8, "east", "library"); v.book(3, G, 3, "north")
    return 0, v.level(2, 0, 16), 17


@marvel("rocket", "the Rocket Nobody Took", 26, "flat", None, 11, rise=75, down=8, weight=1.7,
        hint="There's a tower {way} of here with a pointed hat and a window that looks straight up. They'd packed sandwiches.",
        book=("Checklist", "Mission Controller", [
            "Fuel: yes. Sandwiches: yes. Goodbyes: yes, twice.",
            "Three. Two. One. And then Hob said that he'd left the stove on. We all looked at each other.",
            "It's been standing there for sixty years. Everything is ready. The stove, it turned out, was off."]))
def rocket(v, r):
    v.clear(24)
    G = v.level(11)
    c = r.pick(["red", "orange", "blue", "lime"])
    v.base(lambda X, Z: np.hypot(X, Z) < 17, G - 1, "stone", Mix("gray_concrete*6 light_gray_concrete"), 70)
    for q in (15, 9): v.hoop((0, G - 1, 0), q, .6, "yellow_concrete")
    y, H, R = G + 5, 42, 6.0
    rad = lambda h: R * np.where(h < 6, .82 + .03 * h, np.where(h < 26, 1.0, np.sqrt(np.clip(1 - ((h - 26) / 17.0) ** 2, 0, 1))))
    bx = (-7, y, -7, 7, y + H, 7); D = lambda X, Z: np.hypot(X, Z)
    v.where(bx, lambda X, Y, Z: D(X, Z) <= rad(Y - y) + .2, Mix("white_concrete*8 smooth_quartz")); v.where(bx, lambda X, Y, Z: (D(X, Z) <= rad(Y - y) + .2) & ((Y - y > 33) | (np.abs(Y - y - 7) < 1.6) | (np.abs(Y - y - 25) < 1)), f"{c}_concrete"); v.where((-7, y + 1, -7, 7, y + 34, 7), lambda X, Y, Z: D(X, Z) <= rad(Y - y) - 1.2, AIR)
    for k in range(3):                                          # fins, and a nozzle
        a = k * 2.094 + .52
        for q in np.arange(5, 14, .5): x, z = q * math.cos(a), q * math.sin(a); v.box(round(x), int(y + 12 - (q - 5) * 1.6) - 5 if q > 11 else G + 3, round(z), round(x), int(y + 13 - (q - 5) * 1.35), round(z), f"{c}_concrete")
        v.box(round(13.5 * math.cos(a)), G, round(13.5 * math.sin(a)), round(13.5 * math.cos(a)), G + 8, round(13.5 * math.sin(a)), "iron_block")
    for q in range(4): v.cyl(0, 0, 3 + (3 - q) * .5, G + 1 + q, G + 1 + q, "polished_blackstone", 1.8 + (3 - q) * .5)
    fl = [y + 1, y + 9, y + 17, y + 26]
    for q in fl: v.where((-6, q - 1, -6, 6, q - 1, 6), lambda X, Y, Z: D(X, Z) <= rad(Y - y) - 1, "light_gray_concrete")
    v.box(-3, y + 1, 0, -3, fl[-1] - 1, 0, "iron_block"); v.ladder(-3, 1, y + 1, fl[-1] - 1, "south")
    for q in fl[1:]: [v.disk((0, q + 3, s * 6), 2, "light_blue_stained_glass", (0, 0, 1), 1.0, ) if D(0, 6) <= rad(q + 3 - y) + 1 else v.disk((0, q + 3, s * 5), 1.6, "light_blue_stained_glass", (0, 0, 1), .6) for s in (-1, 1)]
    for q in fl[1:]: v.where((-6, q, -5, 6, q + 5, 5), lambda X, Y, Z: (D(X, Z) <= rad(Y - y) - 1.2) & ~((np.abs(X + 3) < .5) & (np.abs(Z - .5) < 1)), AIR)
    v.set(0, fl[-1] + 0, -2, "red_bed[facing=north,part=head]"); v.set(0, fl[-1], -1, "red_bed[facing=north,part=foot]"); v.box(2, fl[-1], -1, 2, fl[-1], 1, "waxed_copper_bulb[lit=true]"); v.set(2, fl[1], 2, "cake"); v.set(3, fl[1], 0, "smoker"); v.set(3, fl[2], 0, "brewing_stand"); [v.set(2, q, -3, "lantern") for q in fl[:3]]
    # The gantry, with its warning light still going.
    T = y + 26
    for x in (10, 15):
        for z in (-2, 3): v.box(x, G - 1, z, x, T, z, "red_concrete")
    for q in range(G + 4, T, 5): [v.tube([(10, q, z), (15, q + 5, z)], .4, "red_concrete", only=lambda a: is_air[a]) for z in (-2, 3) if q + 5 <= T]
    v.box(10, T, -2, 15, T, 3, "iron_block"); v.box(12, G, 0, 12, T, 0, "iron_block"); v.box(12, G, 1, 12, T, 1, AIR); v.ladder(12, 1, G, T, "south")
    e = fl[2]; v.box(5, e - 1, 0, 11, e - 1, 2, "iron_block"); v.box(4, e, 0, 11, e + 2, 1, AIR); v.box(12, e, 1, 12, e + 2, 1, "ladder[facing=south]"); v.box(12, e, 2, 13, e + 2, 2, AIR); v.box(11, e - 1, 2, 13, e - 1, 2, "iron_block"); v.box(11, e, 1, 11, e + 2, 2, AIR)
    v.blinker(11, T + 1, -1, 1, casing="red_concrete")
    v.chest(2, fl[-1], 2, "west", "rich", hoard=True); v.chest(-2, fl[1], -3, "south", "home"); v.book(2, fl[2], 3, "north")
    return 12, v.level(2, 12, 18), 18
