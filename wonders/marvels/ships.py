"""Ships: broken, buried, bottled, frozen, seized and flying."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_fluid
from ..voxel import Mix, noise
from .stage import Frame, SEA, curve, hills, marvel

WOODS = (("spruce_planks", "dark_oak_planks", "stripped_spruce_log"), ("oak_planks", "spruce_planks", "stripped_oak_log"), ("dark_oak_planks", "stripped_dark_oak_log", "spruce_log"), ("mangrove_planks", "dark_oak_planks", "stripped_dark_oak_log"))


@marvel("galleon", "the Wreck of the Morning Star", 44, "shallow", depth=(4, 15), rise=60, weight=2.5,
        hint="At low water you can see two halves of one ship {way} of here, and they are not speaking to each other.",
        book=("The Morning Star, Lost", "her last Bosun", [
            "She broke her back at four in the morning. I have heard oak complain, but I never before heard it scream.",
            "The stern stayed where it was and the bow went on without us, still making four knots. The captain saluted it.",
            "The strongbox is aft, under his cabin. He went back for it. We could see his lamp moving about below for quite some time.\n\nIt went out very slowly."]))
def galleon(v, r):
    v.flood, W = SEA, r.pick(WOODS)
    y, L = SEA - 1, r.i(60, 68)
    bed = lambda x: v.level(4, x, 0)
    yaw = r.f(-12, 12)
    ys = max(bed(-16) + 7, y + 2)
    A = v.ship(Frame(-6, ys, 3, yaw, r.f(5, 9), r.f(-9, -4)), L, 9, 9, W, "white_wool", cut=(-1, .06), torn=.42, snapped=(1,), ragged=.09)
    yb = max(bed(20) + 6, y + 1)
    C = v.ship(Frame(8, yb, -5, yaw - r.f(14, 24), r.f(-13, -7), r.f(12, 20)), L, 9, 9, W, "white_wool", cut=(.16, 1), torn=.5, ragged=.09)
    # Her mainmast lies across the gap, dragging its rigging.
    p, q = A.at(3, 4, -4), (r.i(8, 14), y + 1, 26)
    v.tube([p, q], 1.1, W[2])
    P = np.linspace(p, q, 9)
    for k in (3, 5, 7): v.tube([P[k] + (-5, 0, 2), P[k] + (5, 1, -2)], .4, W[2]); v.solid(Frame(*P[k]), (-4, -5, -1), (4, 0, 1), lambda put, U, H, S: put((np.abs(S) < .7) & (noise(r, U.shape, 4) > -.1), "white_wool"))
    for _ in range(26):                                     # what floats, and what did not
        x, z = r.i(-34, 34), r.i(-34, 34)
        if r.ch(.5): v.put(x, SEA + 1, z, r.pick(["spruce_slab", "spruce_trapdoor[half=bottom]", "oak_slab"])) if is_fluid[v.get(x, SEA, z)] else None
        else: v.set(x, v.down(x, SEA, z), z, r.pick(["spruce_planks", "barrel[facing=up]", "stripped_spruce_log[axis=x]", "cobblestone"]))
    v.chest(*A.at(-24, 1.5, 2), theme="rich", hoard=True)
    v.chest(*A.at(-14, -3, -2), theme="common"); v.chest(*C.at(20, 1, 0), theme="common")
    v.book(*A.at(-20, 5.6, 0), "east")
    for u in (-28, -18): v.set(*A.cell(u, 7, 7), "lantern")
    v.ladder_side = None
    return 0, SEA + 1, 34


@marvel("sandship", "the Ship in the Sand", 42, "flat", ("desert", "badlands"), 12, down=16, weight=1.6,
        hint="There is a ship {way} of here, with her sails set. The sea is a very long way off. I know how that sounds.",
        book=("Log of the Patience", "Capt. O. Merrow", [
            "Day 1. The sea went out this morning as usual.",
            "Day 2. It has not come back. The mate suggests that we wait.",
            "Day 90. Sand as high as the gunports. The crew have asked leave to walk home, and I granted it. A captain does not leave a ship that has not sunk.",
            "Day 400. A bird! It turned out to be a hat."]))
def sandship(v, r):
    soil = v.soil()
    v.clear(36)
    G, L = v.level(12), 62
    F = v.ship(Frame(0, G + 3, 0, r.f(-10, 10), r.f(2, 6), r.pick([-1, 1]) * r.f(9, 14)), L, 9, 8, WOODS[1], r.pick(["white_wool", "red_wool", "light_gray_wool"]), torn=r.f(.3, .42), snapped=(2,))
    lean = 1 if F.R[1, 2] > 0 else -1
    v.solid(F, (4, -6, -9), (11, -1, 9), lambda put, U, H, S: put((S * lean > 2) & ((U - 7.5) ** 2 / 9 + (H + 3.5) ** 2 / 6 < 1 + .5 * noise(r, U.shape, 3)), AIR))      # stove in on the high side
    hills(v, [(r.i(-26, 24), lean * -r.i(9, 13), r.i(8, 13), r.i(3, 6)) for _ in range(5)] + [(r.i(-28, 28), lean * r.i(13, 17), r.i(6, 9), r.i(2, 3)) for _ in range(3)], soil if "sand" in soil else "sand")
    v.solid(F, (-28, -7, -8), (24, -4, 8), lambda put, U, H, S: put(noise(r, U.shape, 7) + .5 > (H + 7) * .5, "sand"))
    x, y, z = F.cell(26, -2, 0)
    v.chest(*F.at(-25, 1.5, 0), theme="rich", hoard=True); v.chest(*F.at(-8, -2, 3)); v.chest(*F.at(22, 2, 0), theme="common")
    v.book(*F.at(-21, 5.6, 1), "east")
    for u, h, s in ((-10, 3, 0), (-24, 3.5, 3)): v.put(*F.cell(u, h, s), "lantern[hanging=true]")
    for k in range(7): v.put(*F.cell(-4 + k, 0, 8), "skeleton_skull[rotation=3]") if k == 3 else None
    return 0, v.level(3, 0, 30), 32


@marvel("iceship", "the Wave That Froze", 42, "flat", ("snowy", "ice", "frozen", "grove"), 12, down=10, weight=2.2,
        hint="Everyone {way} of here will tell you about the great wave. It has been about to break for three hundred years.",
        book=("The Cold Snap", "Ingrid, Ship's Cook", [
            "I was carrying the soup when the wave rose up. The biggest one that I have ever seen. I thought: well, there goes the soup.",
            "Then came the cold. I don't mean weather. It arrived all at once, like a door being shut.",
            "So we climbed out and walked down the front of it. Everyone lived. The soup is still up there, if you want it, on its way out of the pot."]))
def iceship(v, r):
    v.clear(40)
    G = v.level(16)
    H = r.i(27, 33)
    n = noise(r, (85, 85), 9, 2)
    ice = Mix("packed_ice*7 blue_ice*3 light_blue_stained_glass*1.2")
    for x in range(-40, 41):
        e = max(0, 1 - (abs(x) / 41) ** 2.4)
        top = H * e ** .7 + 2 * n[x + 42, 0]
        for z in range(-36, 27):
            g = v.ground_at(x, z)
            if z < 6: hi = top * (max(0, (z + 36) / 42)) ** 1.9                # the long back of it
            else: hi = 0
            y1 = int(G + hi + n[x + 42, z + 42] * (1.6 if hi > 3 else 0))
            if hi > .6: v.box(x, g - 1, z, x, y1, z, ice)
        # The face: hollow below, and curling over at the top.
        for h in np.arange(0, top + 1, .5):
            t = h / max(1, top)
            z1 = 6 - 9 * math.sin(math.pi * min(1, t * 1.15)) + (13 * max(0, t - .62) / .38 if e > .25 else 0)
            y = int(G + h)
            if z1 < 6: v.box(x, y, int(z1), x, y, 9, AIR)
            else: v.box(x, y, 2, x, y, int(z1), ice)
        z1 = 19 if e > .3 else 0
        if z1:
            for k in range(r.i(0, 7)):
                y = int(G + top) - k
                v.set(x, y, 18 + (k < 3), Mix("packed_ice*2 blue_ice snow_block"))
            v.box(x, int(G + top) + 1, 6, x, int(G + top) + 1, 18, "snow_block") if r.ch(.8) else None
    F = v.ship(Frame(2, G + H + 1, -5, 90 + r.f(-14, 14), -r.f(18, 25), r.f(-8, 8)), 46, 7, 6, WOODS[0], "light_blue_wool", masts=(-.3, .22), torn=.25)
    v.where((-26, G + H - 14, -30, 26, G + H + 3, 14), lambda X, Y, Z: (Y < G + H - 3 + n[(X + 42).clip(0, 84), (Z + 42).clip(0, 84)] * 2 - np.maximum(0, -Z - 4) * .9) & (np.abs(X - 2) > 5) & (np.abs(X - 2) < 9) & (Z > -26), "packed_ice", only=lambda a: is_air[a])
    v.book(*F.at(-13, 5.4, 0), "north")
    c = F.cell(5, 1, 2); y = v.down(*c); v.set(c[0], y, c[2], "campfire[lit=false]"); v.set(c[0], y + 1, c[2], "cauldron")
    x, y, z = F.cell(-1, 1, 0); e = min(x - 12, -14)         # a shaft up through the ice from the hollow of the wave, and a plank across to her deck
    v.box(e, y - 1, z - 1, x + 1, y - 1, z + 1, "spruce_planks"); v.box(e, y, z - 1, x + 1, y + 2, z + 1, AIR); v.box(e - 1, G, z, e + 1, G + 2, 9, AIR); v.box(e - 1, G - 1, z, e + 1, G - 1, 9, "packed_ice"); v.steps(e, 9, 0, 1, G, "packed_ice"); v.box(e, G, z, e, y + 1, z, AIR); v.ladder(e, z, G, y - 1, "south", "packed_ice"); v.set(e + 1, G, z, "lantern"); v.chest(x + 1, y, z, "west", "rich", hoard=True)
    return 0, v.level(3, 0, 32), 34


@marvel("bottle", "the Ship in the Bottle", 44, "flat", None, 8, down=10, weight=1.6,
        hint="Somebody has left a bottle on the ground {way} of here. You could keep a cathedral in it. They have kept a ship.",
        book=("How I Got It In There", "the Bottler", [
            "Everybody asks. Nobody listens to the answer.",
            "You do not put the ship in the bottle. You build the bottle around the ship, one quiet afternoon at a time, and then you act surprised.",
            "The hard part was the sea. It kept asking when it could go home."]))
def bottle(v, r):
    v.clear(38)
    G, R = v.level(12), 13
    cy = G + R - 3
    v.base(lambda X, Z: (np.abs(X + 6) < 27) & (np.abs(Z) < 7 + r.f(0, 2)), G - 1, "dirt", v.soil(), 4)
    rad = lambda X: np.where(X < 14, R, np.where(X < 23, R - (X - 14) * .95, 4.6))
    glass = Mix("glass*30 light_blue_stained_glass*2 white_stained_glass")
    bx = (-32, cy - R - 1, -R - 1, 35, cy + R + 1, R + 1)
    d = lambda Y, Z: np.sqrt((Y - cy) ** 2 + Z ** 2)
    v.where(bx, lambda X, Y, Z: (d(Y, Z) <= rad(X) + .3) & (X >= -31), glass)
    v.where(bx, lambda X, Y, Z: (d(Y, Z) <= rad(X) - .9) & (X > -30) & (X < 35), AIR)
    sea = cy - 5
    v.where(bx, lambda X, Y, Z: (d(Y, Z) <= rad(X) - .9) & (X > -30) & (X < 20) & (Y <= sea), "water")
    v.where(bx, lambda X, Y, Z: (d(Y, Z) <= rad(X) - .9) & (X > -30) & (X < 20) & (Y <= sea - 4 + np.sin(X * .4) + np.cos(Z * .5)), Mix("sand*6 gravel prismarine*.4"))
    v.where((29, cy - 6, -6, 38, cy + 6, 6), lambda X, Y, Z: (d(Y, Z) <= np.where(X > 34, 5.8, 3.9)) & (X >= 30), Mix("stripped_oak_wood*5 stripped_birch_wood*2 mud_bricks"))
    v.where((28, cy - 7, -7, 30, cy + 7, 7), lambda X, Y, Z: (d(Y, Z) <= 6.2) & (d(Y, Z) > 3.7), glass)            # the lip
    v.flood = sea
    F = v.ship(Frame(-9, sea + 2, 0, 0, 0, 0), 34, 5, 5, r.pick(WOODS), r.pick(["white_wool", "red_wool", "yellow_wool"]), masts=(-.3, .3), torn=0, tall=.68, castle=True, ports=False)
    # In through a hole someone has bored in the cork, and along a jetty.
    v.box(20, cy - 3, -1, 40, cy - 3, 1, "spruce_planks"); v.box(20, cy - 2, 0, 38, cy, 0, AIR); v.box(20, cy - 2, -1, 29, cy, 1, AIR)
    v.box(20, sea + 1, -1, 20, cy - 3, 1, "spruce_planks")
    for k in range(cy - 3 - sea): v.box(19 - k, sea + 1, -1, 19 - k, max(sea + 1, cy - 4 - k), 1, "spruce_planks") if 19 - k > 7 else None
    v.box(8, sea + 1, -1, 19, sea + 1, 1, "spruce_planks", only=lambda a: is_air[a] | is_fluid[a])
    for y in range(min(G - 2, v.ground_at(39, 0)), cy - 2): v.set(38, y, 0, "stripped_oak_wood"); v.set(39, y, 0, "ladder[facing=east]")
    v.box(39, cy - 2, 0, 39, cy, 0, AIR)
    v.chest(*F.at(-13, 1.5, 0), theme="rich", hoard=True); v.chest(*F.at(-3, -1.5, 1)); v.book(*F.at(-10, 5.6, 0), "east")
    for x in (-24, -8, 8): v.set(x, cy + R - 2, 0, "end_rod[facing=down]")
    g = v.ground_at(40, 0) + 1; v.box(39, g, -1, 41, g + 2, 1, AIR); v.set(39, g, 0, "ladder[facing=east]")
    for k in range(1, 3): v.set(39, g + k, 0, "ladder[facing=east]")
    return 41, g, 0


@marvel("kraken", "the Grasp of Old Hafgufa", 40, "sea", depth=(9, 45), rise=60, weight=1.6,
        hint="If you sail {way}, keep to the shallows. A ship out there is being held. That is the only word for it.",
        book=("Message, in a Jar", "J. Pell, Purser", [
            "To whoever finds this: the reef is not a reef.",
            "It has had hold of us for eleven days now, and it has not pulled us down. I believe that it is lonely.",
            "We have begun to read to it in the evenings. It likes the one about the whale. When we stop, it squeezes."]))
def kraken(v, r):
    v.flood = SEA
    F = v.ship(Frame(0, SEA + 7, 0, r.f(-8, 8), r.f(10, 15), r.f(-14, 14)), 48, 7, 7, WOODS[2], r.pick(["light_gray_wool", "white_wool"]), masts=(-.32, .1, .5), torn=.4, snapped=(1,))
    skin, cup = Mix("purple_terracotta*3 magenta_terracotta*2 purple_concrete*2 crimson_hyphae*2"), "pink_concrete"
    # The head, just under the surface, looking up.
    hx, hz = 0, 24
    fl = v.level(4, hx, hz)
    cy = max(fl + 6, SEA - 7)
    v.ball(hx, cy, hz, 10, skin, ry=8, rz=9)
    v.ball(hx, cy + 4, hz + 6, 7, skin, ry=9, rz=7)
    for s in (-1, 1):
        v.ball(hx + s * 7, cy + 4, hz - 4, 3, "yellow_concrete"); v.ball(hx + s * 7.6, cy + 4.6, hz - 5.2, 2, "shroomlight"); v.box(hx + s * 8, cy + 3, hz - 7, hx + s * 8, cy + 7, hz - 6, "black_concrete")
    arms = [(-20, 14, -14, -9), (-10, 18, -6, -12), (12, 17, 8, -11), (22, 12, 18, -9), (-24, -13, -17, 8), (4, -20, 2, 10), (19, -16, 14, 9)]
    for n, (x, z, tx, tz) in enumerate(arms):
        b = v.down(x, SEA - 1, z)
        top = SEA + r.i(17, 31)
        s = 1 if z > 0 else -1
        # Up out of the sea, over the ship and down across her deck, or waving free.
        if n % 3 == 2: P = [(hx + (x - hx) * .3, cy - 4, hz - 6), (x, b + 1, z), (x + 3, SEA + 8, z + s * 4), (x - 3, top, z + s * 1), (x + 4, top + 5, z - s * 5), (x + 9, top + 1, z - s * 6), (x + 7, top - 3, z - s * 3)]
        else: P = [(hx + (x - hx) * .3, cy - 4, hz - 6), (x, b + 1, z), (x, SEA + 7, z + s * 4), ((x + tx) / 2, SEA + 19, z * .55), (tx, SEA + 15, tz * .1), (tx, SEA + 6, tz), (tx + 3, SEA - 2, tz * 1.1), (tx + 5, SEA - 5, tz * .3)]
        C = curve(P)
        fat = lambda t: 2.7 - 2.1 * t
        v.tube(C, fat, skin)
        for k in range(8, len(C) - 6, 5):                       # suckers, on the inside of the curl
            d = C[k + 1] - C[k - 1]; d /= np.linalg.norm(d) + 1e-9
            c2 = C[min(len(C) - 1, k + 8)] + C[max(0, k - 8)] - 2 * C[k]
            m = c2 / (np.linalg.norm(c2) + 1e-9) * fat(k / len(C))
            q = tuple(int(round(w)) for w in C[k] + m)
            if v.inside(*q): v.set(*q, cup)
    v.chest(*F.at(-19, 1.5, 0), theme="rich", hoard=True); v.chest(*F.at(-4, -2, 0)); v.book(*F.at(-15, 5.6, 0), "east")
    v.set(*F.cell(-20, 7, 5), "lantern")
    return 0, SEA + 1, 37


@marvel("airship", "the Airship Contrary Mary", 36, "flat", None, 12, rise=95, weight=1.8,
        hint="Look up when you go {way}. Someone has tied a boat to the sky and gone in to have lunch.",
        book=("Flight Notes", "Aeronaut Quill", [
            "Rules aboard. No smoking. No sparks. No leaning. No asking what the balloon is filled with.",
            "It's filled with sighs. We collected them from the villages in exchange for turnips. They lift much better than smoke.",
            "Moored her here to look for more. But everyone round here seems happy, so I may be some time."]))
def airship(v, r):
    v.clear(14)
    G = v.level(7)
    H = r.i(34, 42)
    a, b = r.pick([("red_wool", "white_wool"), ("blue_wool", "yellow_wool"), ("cyan_wool", "white_wool"), ("purple_wool", "orange_wool")])
    # A mooring tower of timber.
    v.base(lambda X, Z: (np.abs(X) < 5) & (np.abs(Z - 14) < 5), G - 1, "cobblestone", "spruce_planks", H)
    for x, z in ((-3, 11), (3, 11), (-3, 17), (3, 17)): v.box(x, G, z, x, G + H, z, "spruce_log")
    for y in range(G + 5, G + H - 2, 6):
        for q in ((-3, 11, 3, 11), (-3, 17, 3, 17), (-3, 11, -3, 17), (3, 11, 3, 17)): v.box(q[0], y, q[1], q[2], y, q[3], "spruce_planks")
        v.line((-3, y - 5, 17), (3, y, 17), "spruce_fence"); v.line((-3, y - 5, 11), (3, y, 11), "spruce_fence")
    v.box(-4, G + H, 10, 4, G + H, 18, "spruce_planks"); v.shell(-4, G + H + 1, 10, 4, G + H + 1, 18, "spruce_fence")
    v.box(0, G, 15, 0, G + H + 1, 15, "spruce_log"); v.ladder(0, 14, G, G + H, "north")
    v.box(0, G + H + 1, 15, 0, G + H + 1, 15, "lantern")
    y = G + H + 1
    F = v.ship(Frame(0, y + .4, 0, 0, 0, 0), 38, 5.5, 5, r.pick(WOODS), None, masts=(), rig=False, tall=1)
    v.box(-1, y - 1, 5, 1, y - 1, 10, "spruce_planks"); v.box(-1, y, 4, 1, y + 3, 10, AIR)
    # The balloon, striped, with a net of ropes down to the rail.
    cy = y + 21
    v.where((-29, cy - 11, -12, 29, cy + 11, 12), lambda X, Y, Z: ((X / 27.5) ** 2 + (Y - cy) ** 2 / 100 + Z ** 2 / 110 <= 1) & ((X / 26) ** 2 + (Y - cy) ** 2 / 78 + Z ** 2 / 87 > 1), a)
    ang = lambda Y, Z: np.floor((np.arctan2(Z, Y - cy) / np.pi + 1) * 6)
    v.where((-29, cy - 11, -12, 29, cy + 11, 12), lambda X, Y, Z: (ang(Y, Z) % 2 == 0) & (X == X), b, only=lambda q: q == B(a))
    for x in range(-18, 19, 6):
        for s in (-1, 1): v.tube([F.at(x * .9, 1.6, s * 5), (x, cy - 9 * math.sqrt(1 - (x / 28) ** 2) + 1, s * 4)], .4, "spruce_fence", only=lambda q: is_air[q])
    for t in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):                              # tail fins
        for k in range(8): v.box(-27 + k - (8 - k), cy + t[1] * (4 + k), t[2] * (4 + k), -21, cy + t[1] * (4 + k), t[2] * (4 + k), b)
    for s in (-1, 1):                                                           # propellers
        c = F.at(-13, 1, s * 8); v.tube([F.at(-13, 1, s * 5), c], .4, "waxed_copper_block"); v.disk(c, 3.4, "stripped_oak_log", (1, 0, 0), .5, only=lambda q: is_air[q])
        for k in range(-2, 3): v.set(round(c[0]), round(c[1]) + k, round(c[2]) + (1 if k > 0 else -1 if k < 0 else 0), AIR)
    c = F.cell(2, 1, 0); v.set(c[0], v.down(*c), c[2], "blast_furnace[lit=true,facing=east]"); v.box(c[0], y + 2, 0, c[0], cy - 10, 0, "iron_chain[axis=y]", only=lambda q: is_air[q])
    v.tube([F.at(17, -1, 0), (22, G + 4, -10)], .4, "iron_chain[axis=y]", only=lambda q: is_air[q])
    v.chest(*F.at(-14, 1.5, 0), theme="rich", hoard=True); v.chest(*F.at(4, -2, 1)); v.chest(*F.at(1, -2, -1), theme="library"); v.book(*F.at(-11, 5.6, 2), "east")
    for u, s in ((-16, 4), (-16, -4), (12, 3), (12, -3)): v.set(*F.cell(u, 7.4 if u < 0 else 3, s), "lantern")
    return 0, G, 24
