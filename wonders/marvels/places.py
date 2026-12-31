"""Strange places: some grown, some built, some neither."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_fluid
from ..voxel import Mix, helix, noise
from .sky import cottage
from .stage import Frame, SEA, curve, hills, marvel, tree


@marvel("dome", "the Garden Under the Sea", 30, "sea", depth=(19, 60), rise=20, down=8, weight=1.7,
        hint="Fishermen {way} of here lower their voices over one stretch of water. There's a light down there, they say. And hens.",
        book=("Letters to the Surface, 9", "Perpetua", [
            "The roses have taken. I'm told that they shouldn't have. I read to them about bees.",
            "Whales come to the glass on Thursdays. I hold up drawings. Last week I held up a drawing of a horse, and one of them went off and brought back the others.",
            "You ask if I'm ever coming up. My dear, I only came down for the afternoon."]))
def dome(v, r):
    fl = v.level(9) - 1
    R = min(22, SEA - fl - 2)
    y = fl + 1
    v.base(lambda X, Z: np.hypot(X, Z) < R + 2, y - 1, "stone_bricks", "prismarine_bricks", 0)
    rib = "dark_prismarine"
    # One solid pour of air and glass, so that no sea is left inside.
    d = lambda X, Y, Z, k=0: X ** 2 + Z ** 2 + (Y - y) ** 2 * (R / (R - 1.0)) ** 2 <= (R + .3 - k) ** 2
    bx = (-R - 1, y, -R - 1, R + 1, y + R, R + 1)
    v.where(bx, lambda X, Y, Z: d(X, Y, Z), "glass"); v.where(bx, lambda X, Y, Z: d(X, Y, Z) & ((np.abs((np.arctan2(Z, X) * 5 / math.pi) % 1 - .5) < .07) | (np.abs((Y - y) % 7) < .5)), rib); v.where(bx, lambda X, Y, Z: d(X, Y, Z, 1.25), AIR)
    n = noise(r, (2 * R + 3, 2 * R + 3), 8)
    v.where((-R, y - 1, -R, R, y - 1, R), lambda X, Y, Z: X ** 2 + Z ** 2 < (R - 1.5) ** 2, Mix("grass_block*8 moss_block*2"))
    v.where((-R, y, -R, R, y + 2, R), lambda X, Y, Z: (X ** 2 + Z ** 2 < (R - 3) ** 2) & (Y - y < n[(X + R), (Z + R)] * 3) & (np.abs(X) > 4) & (Z < 8), "grass_block")
    cottage(v, 0, y, -8, "birch", "spruce")
    for x, z, w in ((-10, 1, "cherry"), (11, -2, "cherry"), (-8, -10, "birch")):
        if math.hypot(x, z) < R - 4: tree(v, x, z, w, 5, v.down(x, y + 4, z))
    v.box(-1, y - 1, -5, 1, y - 1, R - 5, "dirt_path"); v.disk((8, y - 1, 8), 3.4, "water", t=.5) if R > 15 else None
    for _ in range(170):
        x, z = r.i(-R, R), r.i(-R, R)
        if x * x + z * z < (R - 3) ** 2:
            h = v.down(x, y + 3, z)
            if v.air(x, h, z) and v.get(x, h - 1, z) in (B("grass_block"), B("moss_block")): v.set(x, h, z, r.pick(["short_grass", "short_grass", "poppy", "allium", "blue_orchid", "oxeye_daisy", "azure_bluet", "fern", "red_tulip", "cornflower"]))
    for k in range(5): a = k * 1.257 + .3; v.set(round((R - 4) * math.cos(a)), v.down(round((R - 4) * math.cos(a)), y + 4, round((R - 4) * math.sin(a))), round((R - 4) * math.sin(a)), "sea_lantern")
    # Down to it from a buoy: a glass shaft, sealed all the way.
    z = R - 5; t = y + int(math.sqrt(max(0, R * R - z * z))) - 3
    v.where((-2, t, z - 2, 2, SEA + 1, z + 2), lambda X, Y, Z: X == X, "glass"); v.box(-1, t, z - 1, 1, SEA + 1, z + 1, AIR); v.box(-1, y, z - 1, 1, t, z + 1, AIR)
    v.box(0, y, z - 1, 0, SEA + 1, z - 1, rib); v.ladder(0, z, y, SEA + 1, "south")
    v.disk((0, SEA + 1, z), 5, "spruce_planks", t=.5); v.box(0, SEA + 1, z, 0, SEA + 1, z, "ladder[facing=south]"); v.box(-1, SEA + 2, z - 1, 1, SEA + 5, z + 1, AIR)
    for i, k in ((-3, -3), (3, -3), (-3, 3), (3, 3)): v.box(i, SEA + 2, z + k, i, SEA + 5, z + k, "oak_fence")
    for h in range(4): v.box(-4 + h, SEA + 6 + h, z - 4 + h, 4 - h, SEA + 6 + h, z + 4 - h, "red_wool" if h % 2 else "white_wool")
    v.set(0, SEA + 10, z, "lantern"); v.set(3, SEA + 2, z, "lantern")
    v.chest(-2, y, -9, "south", "rich", hoard=True); v.book(2, y, -7, "west"); v.chest(-5, y, 5, "east", "home")
    return 0, SEA + 2, z + 3


@marvel("whirlpool", "the Stair Through the Sea", 26, "sea", depth=(13, 60), rise=12, down=10, weight=1.6,
        hint="There is a hole in the sea {way} of here. The water goes round it, and it does not go in.",
        book=("Terms of the Agreement", "the Tide", [
            "I, the Sea, undertake to stand aside at this spot, and to do so for ever, in a tidy manner.",
            "In return they will stop throwing in kings.",
            "Signed in salt. Witnessed by a crab."]))
def whirlpool(v, r):
    fl = v.level(8, q=30) - 1
    R = 11
    y = fl - 3
    v.cyl(0, 0, R + 1, y - 2, y, "prismarine_bricks")
    v.cyl(0, 0, R + 1, y + 1, SEA, Mix("light_blue_stained_glass*4 blue_stained_glass*2 cyan_stained_glass*2"), R - .6)
    v.where((-R - 1, y + 1, -R - 1, R + 1, SEA, R + 1), lambda X, Y, Z: (X ** 2 + Z ** 2 > (R - .5) ** 2) & (X ** 2 + Z ** 2 < (R + 1.4) ** 2) & (((np.arctan2(Z, X) / (2 * math.pi) * 3 + Y / 13) % 1) < .16), "white_stained_glass")
    v.cyl(0, 0, R - .4, y + 1, SEA + 3, AIR)
    for x in range(-24, 25):                                     # foam, in arms that wind in
        for z in range(-24, 25):
            d = math.hypot(x, z)
            if R + 1.4 < d < 24 and is_fluid[v.get(x, SEA, z)]:
                t = (math.atan2(z, x) / (2 * math.pi) * 3 + 1.9 * math.log(d)) % 1
                if t < .2 - d * .004: v.set(x, SEA, z, Mix("white_stained_glass*3 light_blue_stained_glass"))
    helix(v, 0, 0, R - 4.6, R - 1.4, y + 1, SEA + 1, 11, "prismarine_bricks", "prismarine_brick", "round", .1, 5, 1)
    v.where((-R - 5, SEA, -R - 5, R + 5, SEA, R + 5), lambda X, Y, Z: (np.hypot(X, Z) < R + 4) & (np.hypot(X, Z) > R - .4) & (np.abs(np.arctan2(Z, X)) > 2.5), "dark_prismarine")
    a = (((SEA + 1 - y - 1) / 11) % 1 - .1) * 2 * math.pi; x, z = (R - 3) * math.cos(a), (R - 3) * math.sin(a)
    for q in np.arange(R - 5, R + 5, .5): X, Z = round(q * math.cos(a)), round(q * math.sin(a)); v.box(X - 1, SEA, Z - 1, X + 1, SEA, Z + 1, "dark_prismarine"); v.box(X - 1, SEA + 1, Z - 1, X + 1, SEA + 4, Z + 1, AIR)
    ex, ez = round((R + 4) * math.cos(a)), round((R + 4) * math.sin(a)); v.set(ex, SEA + 1, ez, "sea_lantern")
    # At the bottom, the drowned kings.
    v.cyl(0, 0, 3, y + 1, y + 1, "dark_prismarine"); v.cyl(0, 0, 2, y + 2, y + 2, "sea_lantern", 1); v.box(0, y + 2, 0, 0, y + 2, 0, "gold_block")
    v.chest(0, y + 3, 0, "south", "rich", hoard=True)
    for k in range(5):
        b = k * 1.257 + .5; x, z = round(5 * math.cos(b)), round(5 * math.sin(b)); v.box(x, y + 1, z, x, y + 3, z, "prismarine_wall"); v.set(x, y + 4, z, f"skeleton_skull[rotation={(int(4 - b * 16 / 6.283)) % 16}]"); v.set(x, y + 3, z, "gold_block")
    v.book(-2, y + 1, 4, "south")
    v.ctx.spawner(v, 0, y - 1, 0, "crypt", .5)
    return ex, SEA + 1, ez


@marvel("crystals", "the Crystal Crown", 32, "flat", None, 15, rise=60, down=24, weight=1.7,
        hint="The ground {way} of here is growing teeth. Purple ones. They sing when it rains.",
        book=("Prospector's Last Page", "Sal Thunk", [
            "I tapped the first one with a hammer, to see. It said a note. Then all the others said it too.",
            "By evening they'd learnt the whole of the song that I whistle. By morning they had written a second verse.",
            "They're bigger than they were on Monday. I've put the hammer away. I have started to say good night to them."]))
def crystals(v, r):
    v.clear(30)
    G = v.level(12)
    hue, glow, edge = r.pick([("amethyst_block", "pearlescent_froglight", "purple_stained_glass"), ("light_blue_stained_glass", "sea_lantern", "packed_ice"), ("pink_stained_glass", "pearlescent_froglight", "pink_concrete"), ("lime_stained_glass", "verdant_froglight", "emerald_block")])
    body = Mix(f"{hue}*7 {edge}*2")
    big = [(0, 0, r.i(36, 44), 0, 5)] + [(r.f(6, 10), a, r.i(16, 30), r.f(16, 34), r.f(2.4, 3.8)) for a in np.arange(0, 6.2, .9)] + [(r.f(14, 23), r.f(0, 6.28), r.i(5, 14), r.f(18, 50), r.f(1.2, 2.2)) for _ in range(17)]
    v.where((-22, G - 1, -22, 22, G + 1, 22), lambda X, Y, Z: (np.hypot(X, Z) < 20) & (Y <= G - 1), Mix("calcite*4 smooth_basalt*3 tuff*2"), only=lambda a: ~is_air[a])
    for d, a, L, lean, w in big:
        x, z = d * math.cos(a), d * math.sin(a)
        F = Frame(x, v.ground_at(round(x), round(z)) - 2, z)
        up = np.array([math.sin(math.radians(lean)) * math.cos(a), math.cos(math.radians(lean)), math.sin(math.radians(lean)) * math.sin(a)])
        e = np.cross(up, [0, 0, 1.0]); e /= np.linalg.norm(e); F.R = np.stack([e, up, np.cross(e, up)], 1); tw = r.f(0, 1)

        def prism(put, U, H, S):
            t = np.arctan2(S, U) + tw; k = np.pi / 3
            q = np.hypot(U, S) * np.cos((t % k) - k / 2)                                            # six flat sides
            cap = np.clip((L - H) / (w * 1.9), 0, 1)
            put(q < w * cap, body); put((q < w * cap) & (q < w * .4), glow if L > 12 else hue)
        v.solid(F, (-w * 1.2, -4, -w * 1.2), (w * 1.2, L, w * 1.2), prism)
    # Beneath the crown: a hollow lined with more of them.
    cy = G - 13
    v.ball(0, cy, 0, 13, "smooth_basalt", ry=9); v.ball(0, cy, 0, 11.8, "calcite", ry=7.8); v.ball(0, cy, 0, 10.6, Mix("amethyst_block*9 budding_amethyst"), ry=6.6); v.ball(0, cy, 0, 9.4, AIR, ry=5.4)
    for _ in range(70):
        p = r.g.normal(size=3); p /= np.linalg.norm(p); q = np.array([0, cy, 0]) + p * (9.4, 5.4, 9.4)
        v.tube([q, q - p * r.f(1, 3.4)], .4, r.pick(["amethyst_block", glow, edge]), only=lambda a: is_air[a])
    v.where((-9, cy - 5, -9, 9, cy - 2, 9), lambda X, Y, Z: X ** 2 + Z ** 2 < 40, AIR); v.disk((0, cy - 5, 0), 6.6, "calcite", t=.6)
    v.chest(0, cy - 4, -3, "south", "rich", hoard=True); v.book(-3, cy - 4, 0, "east"); v.chest(3, cy - 4, 1, "west", "crypt")
    z = 6
    v.box(-1, cy - 4, 4, 1, cy - 2, 8, AIR); lx = 12
    for k in range(26):                                               # a rough stair in, cut by the prospector
        y, zz = cy - 4 + k, 5 + k
        if y > v.ground_at(0, min(zz, 31)) + 1: break
        v.box(-1, y, zz, 1, y + 3, zz, AIR); v.box(-1, y - 1, zz, 1, y - 1, zz, "smooth_basalt"); ez, ey = zz, y
        if k % 6 == 3: v.set(-1, y, zz, "lantern")
    return 0, ey, min(31, ez + 1)


@marvel("mushrooms", "the Parliament of Mushrooms", 34, "flat", ("forest", "swamp", "mushroom", "taiga", "jungle", "plains", "meadow", "grove"), 13, rise=55, down=8, weight=1.6,
        hint="Mushrooms {way} of here, taller than the church. Don't walk through the middle of the ring. Or do, and write and tell me.",
        book=("Minutes of the Meeting", "Clerk to the Ring", [
            "Present: everyone. Absent: also everyone; it is all one mushroom, underneath.",
            "Item one. That the small wet ones with legs be allowed to live in the big fellow. Carried.",
            "Item two. That we go on growing. Carried. Item three. Next meeting: two hundred years from now. Please bring rain."]))
def mushrooms(v, r):
    v.clear(32)
    G = v.level(10)
    H = r.i(27, 33)
    stem = Mix("mushroom_stem*6 white_terracotta*.6")

    def shroom(x, z, h, R, cap, lean=0.0, gill="shroomlight"):
        g = v.ground_at(round(x), round(z)) + 1
        a = r.f(0, 6.28)
        C = curve([(x, g - 3, z), (x + lean * .2 * math.cos(a), g + h * .4, z + lean * .2 * math.sin(a)), (x + lean * math.cos(a), g + h, z + lean * math.sin(a))])
        v.tube(C, lambda t: max(1, R * (.24 - .1 * math.sin(t * 2.4)) + .6 * (t < .12)), stem)
        cx, cy, cz = C[-1]; t = R * .62
        bx = (cx - R - 1, cy - 2, cz - R - 1, cx + R + 1, cy + t + 1, cz + R + 1)
        o = lambda X, Y, Z, k: ((X - cx) ** 2 + (Z - cz) ** 2) / (R + .3 - k) ** 2 + (Y - cy + 1) ** 2 / (t + .3 - k) ** 2 <= 1
        dots = noise(r, (int(2 * R + 6), int(2 * R + 6)), 3)
        v.where(bx, lambda X, Y, Z: o(X, Y, Z, 0) & ~o(X, Y, Z, 1.7) & (Y > cy - 2), cap)
        v.where(bx, lambda X, Y, Z: o(X, Y, Z, 0) & ~o(X, Y, Z, 1.2) & (Y > cy) & (dots[(X - round(cx - R - 1)).clip(0, dots.shape[0] - 1).astype(int), (Z - round(cz - R - 1)).clip(0, dots.shape[1] - 1).astype(int)] > .5), "white_wool" if cap != "brown_mushroom_block" else "mushroom_stem")
        v.where(bx, lambda X, Y, Z: o(X, Y, Z, 1.5) & (np.abs(Y - cy) < .6), Mix("mushroom_stem*5 white_terracotta"))
        v.where(bx, lambda X, Y, Z: (np.abs(np.hypot(X - cx, Z - cz) - R * .72) < .6) & (np.abs(Y - cy + 1) < .6) & ((np.arctan2(Z - cz, X - cx) * 4 / math.pi) % 1 < .3), gill, only=lambda q: is_air[q])
        return round(cx), int(round(cy)), round(cz), g
    cx, cy, cz, g = shroom(0, 0, H, 17, "red_mushroom_block")
    for k in range(7):
        a = k * .9 + r.f(-.2, .2); d = r.f(17, 27); shroom(d * math.cos(a), d * math.sin(a), r.i(8, 20), r.f(5, 8.5), r.pick(["brown_mushroom_block", "red_mushroom_block", "warped_wart_block", "nether_wart_block"]), r.f(0, 3))
    # The big fellow is hollow, and somebody lives under his hat.
    v.cyl(0, 0, 4.6, g - 1, cy - 1, stem); v.cyl(0, 0, 3.4, g, cy + 1, AIR); v.cyl(0, 0, 3.4, g - 1, g - 1, "spruce_planks")
    helix(v, 0, 0, 1, 3.4, g, cy + 1, 7, "birch_planks", "birch", "round", .3, 4, 1); v.box(0, g, 0, 0, cy + 1, 0, "stripped_birch_log")
    v.box(-1, g, 3, 1, g + 2, 6, AIR); v.box(-1, g - 1, 4, 1, g - 1, 7, "spruce_planks"); v.set(2, g + 2, 6, "lantern"); v.box(2, g + 1, 6, 2, g + 1, 6, "birch_fence"); v.box(2, g, 6, 2, g, 6, "birch_fence")
    y = cy + 1
    v.where((-15, y, -15, 15, y + 5, 15), lambda X, Y, Z: ((X / 14.2) ** 2 + (Z / 14.2) ** 2 + ((Y - cy) / 8.4) ** 2 < 1) & (X ** 2 + Z ** 2 > 14), AIR)
    for q in range(6): a = q * 1.047; v.ball(15.6 * math.cos(a), y + 2, 15.6 * math.sin(a), 1.5, "yellow_stained_glass", only=lambda z: ~is_air[z])
    for x, z, b in ((-9, 0, "red_bed[facing=west,part=head]"), (-8, 0, "red_bed[facing=west,part=foot]"), (0, -9, "bookshelf"), (1, -9, "bookshelf"), (6, 6, "crafting_table"), (7, 5, "smoker"), (5, 0, "lantern"), (-5, -5, "lantern"), (-5, 6, "lantern"), (8, -3, "barrel[facing=up]"), (8, -4, "barrel[facing=up]")): v.set(x, y, z, b)
    v.set(0, y + 1, -9, "bookshelf"); v.chest(-6, y, 8, "north", "rich", hoard=True); v.chest(-1, y, -9, "south", "home"); v.book(3, y, -8, "south")
    for _ in range(80):
        x, z = r.i(-30, 30), r.i(-30, 30); h = v.ground_at(x, z)
        if v.air(x, h + 1, z) and x * x + z * z > 60: v.set(x, h, z, "mycelium"); v.set(x, h + 1, z, r.pick(["red_mushroom", "brown_mushroom", "brown_mushroom", "crimson_fungus"]))
    return 0, g, 12


@marvel("globe", "the Snow Globe", 26, "flat", None, 10, rise=45, down=6, weight=1.6,
        hint="It is always the eve of something {way} of here, inside the glass. Nobody has ever seen who shakes it.",
        book=("Weather Report", "Mayor of the Globe", [
            "Today: snow. Tomorrow: snow. Outlook: round.",
            "About once in a lifetime the whole world turns upside down, and then turns back again. We nail down the furniture and say no more about it.",
            "A visitor asked me what's beyond the edge of the sky. I said, 'You are.' He went quite pale."]))
def globe(v, r):
    v.clear(22)
    G = v.level(11)
    R = 17
    y = G + 6
    v.base(lambda X, Z: np.hypot(X, Z) < 17, G - 1, "stone_bricks", "stone_bricks", 40)
    w = r.pick(["dark_oak", "mangrove", "spruce"])
    for k in range(6): v.cyl(0, 0, 16.4 - k * .5 + (1 if k in (0, 4) else 0), G + k, G + k, f"{w}_planks" if k not in (0, 4) else "gold_block" if k == 4 else f"stripped_{w}_wood")
    cy = y + 9
    v.ball(0, cy, 0, R, "glass"); v.ball(0, cy, 0, R - 1.3, AIR)
    v.where((-R, y - 1, -R, R, y + 8, R), lambda X, Y, Z: (X ** 2 + Z ** 2 + (Y - cy) ** 2 <= (R - 1) ** 2) & (Y <= y + np.maximum(0, 6.5 - np.hypot(X + 7, Z + 6) * .8)), Mix("snow_block"))
    top = lambda x, z: v.down(x, y + 9, z)
    v.cyl(0, 0, 14.5, y - 1, y - 1, "snow_block")
    cottage(v, 5, y + 1, -3, "spruce", "dark_oak"); cottage(v, -5, y + 1, 6, "spruce", "mangrove", "north")
    for x in range(0, 11):                                       # snow on the roofs
        for z in range(-7, 1): h = v.down(x, y + 10, z); v.set(x, h, z, "snow[layers=2]") if h > y + 3 and v.get(x, h - 1, z) == B("dark_oak_planks") else None
    x, z = -7, -6; h = top(x, z)                                                 # a church on the hill
    v.box(x - 2, h, z - 3, x + 2, h + 4, z + 3, "white_terracotta"); v.box(x - 1, h, z - 2, x + 1, h + 3, z + 2, AIR); v.box(x, h, z + 3, x, h + 1, z + 3, AIR); v.box(x - 1, h + 5, z - 3, x + 1, h + 5, z + 3, "dark_oak_planks"); v.box(x, h + 6, z - 3, x, h + 6, z + 3, "dark_oak_planks")
    v.box(x - 1, h + 5, z + 1, x + 1, h + 8, z + 3, "white_terracotta"); v.set(x, h + 7, z + 3, "bell[attachment=floor,facing=south]"); v.set(x, h + 9, z + 2, "dark_oak_fence"); v.set(x, h + 3, z, "lantern[hanging=true]")
    for x, z in ((10, 4), (3, 9), (-12, 1), (1, -11), (11, -8), (-3, -13)):
        if math.hypot(x, z) > 13: continue
        h = top(x, z); v.box(x, h, z, x, h + 1, z, "spruce_log")
        for k in range(4): v.cyl(x, z, 2.2 - k * .6, h + 1 + k, h + 1 + k, "spruce_leaves[persistent=true]")
        v.set(x, h + 5, z, "sea_lantern" if r.ch(.4) else "spruce_leaves[persistent=true]")
    v.disk((3, y, 3), 2.6, "ice", t=.5); v.box(0, y + 1, 0, 0, y + 3, 0, "spruce_fence"); v.set(0, y + 4, 0, "lantern")
    for _ in range(40):                                          # flakes that never land
        p = r.g.normal(size=3); p = p / np.linalg.norm(p) * r.f(5, 15); q = (round(p[0]), round(cy + p[1]), round(p[2]))
        if q[1] > y + 9 and v.air(*q): v.set(*q, "end_rod" if r.ch(.25) else "snow_block" if r.ch(.2) else AIR)
    # Up through the stand.
    v.box(-1, G, 11, 1, G + 2, 18, AIR); v.box(0, G, 12, 0, y + 1, 12, AIR); v.box(0, G, 11, 0, y - 1, 11, f"{w}_planks"); v.ladder(0, 12, G, y - 1, "south"); v.set(0, y - 1, 12, "ladder[facing=south]"); v.set(1, G + 2, 14, "lantern[hanging=true]") if not v.air(1, G + 3, 14) else None
    v.box(-1, y, 11, 1, y + 2, 13, AIR); v.box(0, y - 1, 11, 0, y - 1, 11, "snow_block")
    v.chest(-7, v.down(-7, y + 8, -8), -8, "south", "rich", hoard=True); v.book(6, y + 1, -4, "south"); v.chest(-6, y + 1, 7, "north", "home")
    return 0, G, 20


@marvel("hive", "the Golden Hive", 24, "flat", ("plains", "forest", "meadow", "jungle", "savanna", "cherry", "swamp"), 11, rise=50, down=6, weight=1.4,
        hint="Follow the bees {way}. All the bees go {way}. I've never seen one come back empty-handed, or in a hurry.",
        book=("The Queen's Speech", "taken down by a Beekeeper", [
            "MY DEARS. The flowers were good this year. Thank them.",
            "The house is now so large that some of you have never met. Introduce yourselves. Dance.",
            "There's a person living on the fourth comb. It is slow and has no wings, but it hums while it works. It may stay."]))
def hive(v, r):
    v.clear(20)
    G = v.level(9)
    H, R = 34, 13
    v.base(lambda X, Z: np.hypot(X, Z) < 12, G - 1, "dirt", "honeycomb_block", 40)
    prof = lambda h: R * np.sqrt(np.clip(np.sin(np.pi * np.clip((h + 5) / (H + 5), 0, 1) ** .8), 0, 1)) * (1 - .1 * (h % 5 < 1))
    skin = Mix("honeycomb_block*5 waxed_cut_copper*.8 yellow_terracotta*2 orange_terracotta")
    v.where((-14, G, -14, 14, G + H, 14), lambda X, Y, Z: np.hypot(X, Z) < prof(Y - G) + .4, skin); v.where((-14, G, -14, 14, G + H, 14), lambda X, Y, Z: np.hypot(X, Z) < prof(Y - G) - 1.3, AIR)
    # Windows of comb: hexagons of amber.
    v.where((-14, G + 3, -14, 14, G + H - 4, 14), lambda X, Y, Z: (np.hypot(X, Z) > prof(Y - G) - 1.6) & (np.hypot((np.arctan2(Z, X) * 10 / math.pi + (np.floor((Y - G) / 5) % 2) * .5) % 1 - .5, ((Y - G) % 5 - 2.5) / 5) < .27), "orange_stained_glass", only=lambda q: q > AIR)
    fl = [G, G + 7, G + 14, G + 21]
    for n, y in enumerate(fl):
        q = float(prof(y - G)) - 1.2
        if n: v.cyl(0, 0, q, y - 1, y - 1, Mix("honeycomb_block*3 waxed_cut_copper"))
        for k in range(3):                                     # vats of honey standing in hexagons of wax
            a = n * .8 + k * 2.09 + .9; x, z = (q - 3) * math.cos(a), (q - 3) * math.sin(a)
            v.cyl(round(x), round(z), 2, y, y + 1, "honeycomb_block"); v.cyl(round(x), round(z), 1, y + 1 if k else y, y + 1, "honey_block" if k else "orange_stained_glass")
    helix(v, 0, 0, 1.4, 3.6, G, fl[-1], 7, "waxed_cut_copper", "waxed_cut_copper", "round", .25, 4, 1); v.box(0, G, 0, 0, G + H - 4, 0, "stripped_oak_log")
    for y in range(G + 4, G + H - 5, 5): v.set(0, y, 0, "shroomlight")
    v.box(-1, G, 6, 1, G + 2, 15, AIR); v.box(-1, G - 1, 6, 1, G - 1, 15, "honeycomb_block")
    for _ in range(26):
        a, h = r.f(0, 6.28), r.i(4, H - 8); q = float(prof(h)) + 1; x, z = round(q * math.cos(a)), round(q * math.sin(a))
        if v.air(x, G + h, z): v.set(x, G + h, z, f"bee_nest[honey_level=5,facing={'east' if abs(x) > abs(z) and x > 0 else 'west' if abs(x) > abs(z) else 'south' if z > 0 else 'north'}]")
    for _ in range(150):
        x, z = r.i(-22, 22), r.i(-22, 22); h = v.ground_at(x, z)
        if v.air(x, h + 1, z) and v.get(x, h, z) == B("grass_block"): v.set(x, h + 1, z, r.pick(["poppy", "dandelion", "cornflower", "allium", "oxeye_daisy", "orange_tulip", "azure_bluet"]))
    v.chest(-4, fl[-1], 0, "east", "rich", hoard=True); v.chest(5, fl[1], 0, "west", "home"); v.book(4, fl[2], 1, "west")
    return 0, v.level(1, 0, 17), 17


@marvel("web", "the Spinner's Loom", 34, "flat", ("forest", "taiga", "swamp", "jungle", "savanna", "badlands", "plains"), 13, rise=55, down=8, weight=1.5,
        hint="If the trees {way} of here are holding hands, turn round. Those aren't hands.",
        book=("Knitting for Eight", "She Who Waits", [
            "Cast on four hundred. Purl to the nearest oak. Do not look down; it spoils the tension.",
            "Guests will drop in. Wrap them warmly.",
            "I should like it known that I have only ever eaten people who were rude about my work."]))
def web(v, r):
    v.clear(32)
    G = v.level(12)
    bark = Mix("dark_oak_wood*5 spruce_wood*2")
    n = 5
    tops = []
    for k in range(n):                                          # five dead trees around an empty middle
        a = k * 2 * math.pi / n + r.f(-.15, .15); d = r.f(20, 24); x, z = d * math.cos(a), d * math.sin(a); g = v.ground_at(round(x), round(z)); h = r.i(26, 34)
        C = curve([(x, g - 3, z), (x * 1.03, g + h * .5, z * 1.03), (x * .86, g + h, z * .86)]); v.tube(C, lambda t: 2.6 - 1.7 * t, bark); tops.append((C, a))
        for _ in range(6):
            q = C[r.i(len(C) // 3, len(C) - 2)]; b = r.f(0, 6.28); L = r.f(5, 9); v.tube(curve([q, q + (math.cos(b) * L * .5, 2, math.sin(b) * L * .5), q + (math.cos(b) * L, r.f(1, 6), math.sin(b) * L)]), .6, bark)
        for b in np.arange(0, 6, 1.5): v.tube([(x, g + 2, z), (x + 5 * math.cos(b), g - 1, z + 5 * math.sin(b))], .9, bark)
    y = G + 19
    silk = Mix("white_wool*5 cobweb*3 white_concrete")
    rim = [C[int(len(C) * .72)] for C, _ in tops]
    c = np.array([0, y - 3, 0.])
    spoke = []
    for k in range(n):
        spoke += [rim[k], (rim[k] + rim[(k + 1) % n]) / 2 * .86]
    for q in spoke: v.tube([c, q], .5, silk, only=lambda a: is_air[a])
    for t in np.arange(.16, .99, .115):
        for k in range(len(spoke)): v.tube([c + (spoke[k] - c) * t, c + (spoke[(k + 1) % len(spoke)] - c) * (t + .06)], .4, silk if t > .3 else "white_wool", only=lambda a: is_air[a])
    v.disk((0, y - 3, 0), 4, "white_wool", t=.6)
    # She is at home.
    b = y + 1
    fur = Mix("black_wool*5 gray_wool brown_wool*.5")
    v.ball(-5, b + 3, 0, 5.4, fur, ry=4.4); v.ball(2, b + 1, 0, 3.2, fur, ry=2.6); v.disk((-5, b + 7, 0), 2.2, "red_concrete", t=.8)
    for i, k in ((4.6, 1), (4.6, -1), (4.2, 2.1), (4.2, -2.1)): v.set(round(i), b + 2, round(k), "shroomlight"); v.set(round(i) + 0, b + 1, round(k), "red_concrete")
    for s in (-1, 1):
        for i, (dx, L) in enumerate(((3, 11), (1.5, 10), (0, 10), (-2, 12))): v.tube(curve([(dx * .5 + 1, b + 1, s * 2), (dx + (i < 2) * 2 - (i > 2) * 2, b + 7, s * L * .5), (dx * 2 + (i < 2) * 3 - (i > 1) * 3, b - 3, s * L)]), .7, "black_wool")
        v.tube([(4, b, s), (5.5, b - 2, s * .8)], .4, "white_concrete")
    # Guests, wrapped warmly.
    for k in range(7):
        a, d = r.f(0, 6.28), r.f(6, 14); x, z = round(d * math.cos(a)), round(d * math.sin(a)); yy = next((h for h in range(y + 8, G + 6, -1) if v.get(x, h, z) in (B("white_wool"), B("cobweb"))), y - 4)
        q = yy - r.i(3, 8); v.box(x, q + 2, z, x, yy, z, "white_wool"); v.ball(x, q, z, 1.3, "white_wool", ry=2.3)
        if k < 2: v.box(x, q - 3, z, x, q - 1, z, AIR); v.chest(x, q, z, "south", "common")
    for _ in range(60): x, z = r.i(-26, 26), r.i(-26, 26); h = v.ground_at(x, z) + 1; v.put(x, h, z, r.pick(["cobweb", "cobweb", "bone_block", "coarse_dirt"]))
    # A ladder of silk up to the middle, for anyone who would like to meet her.
    g = v.ground_at(0, 5)
    v.box(0, g, 4, 0, y - 3, 4, "white_wool"); v.ladder(0, 5, g + 1, y - 3, "south")
    v.where((-6, y - 2, -2, 0, y - 1, 2), lambda X, Y, Z: X == X, AIR, only=lambda a: a == B("cobweb"))
    v.chest(0, y - 2, -3, "south", "rich", hoard=True); v.book(2, g, 9, "south"); v.ctx.spawner(v, 0, y - 4, 0, "jungle")
    return 0, v.level(1, 0, 28), 28


@marvel("volcano", "the Smith's Mountain", 42, "flat", None, 14, rise=60, down=22, weight=1.5,
        hint="The hill {way} of here is new. It was not there when I was a girl. It clears its throat at night.",
        book=("Forge Rules", "the Smith Below", [
            "1. The fire was here first. Be civil.\n2. No whistling. It thinks that you are calling it.",
            "3. Quench away from the edge.\n4. When the mountain says that it is finished for the day, so are you.",
            "I lit it with one match. I've been apologizing ever since."]))
def volcano(v, r):
    v.clear(41)
    G, H, R = v.level(20), r.i(36, 42), 39
    n, m = noise(r, (85, 85), 10, 3), noise(r, (85, 85), 4)
    rock = Mix("basalt*3 blackstone*4 smooth_basalt*3 tuff*2 cobbled_deepslate*2")
    lava_y = G + H - 13
    for x in range(-41, 42):
        for z in range(-41, 42):
            d = math.hypot(x, z) * (1 + .1 * n[x + 42, z + 42]); g = v.ground_at(x, z)
            if d > R: continue
            h = G + H * (1 - d / R) ** 1.45 * 1.28 + 2.2 * n[x + 42, z + 42] + m[x + 42, z + 42]
            h = int(min(h, G + H + 1.6 * m[x + 42, z + 42]))
            if h <= g: continue
            v.box(x, g - 1, z, x, h, z, rock)
            t = (math.atan2(z, x) * 5 / math.pi + n[x + 42, z + 42] * 1.1) % 2
            if t < .17 + .1 * m[x + 42, z + 42] and d > 9: v.set(x, h, z, "magma_block")
            elif d > R * .72 and r.ch(.5): v.set(x, h, z, r.pick(["coarse_dirt", "gravel", "tuff"]))
    v.where((-14, lava_y - 4, -14, 14, G + H + 6, 14), lambda X, Y, Z: np.hypot(X, Z) < 6.2 + np.maximum(0, Y - lava_y) * .28, AIR); v.cyl(0, 0, 8.5, lava_y - 6, lava_y - 1, "blackstone", 5.4, only=lambda q: True); v.cyl(0, 0, 5.6, lava_y - 4, lava_y, "lava"); v.cyl(0, 0, 8, lava_y - 7, lava_y - 5, "obsidian")
    # The forge, in under the mountain, with a fall of fire down its back wall.
    f = G - 1
    v.ball(0, f + 6, 0, 15, "polished_blackstone_bricks", ry=10); v.ball(0, f + 6, 0, 13.6, AIR, ry=8.6)
    v.disk((0, f, 0), 13, Mix("polished_blackstone_bricks*4 cracked_polished_blackstone_bricks*2 blackstone"), t=.6); v.where((-13, f - 5, -13, 13, f - 1, 13), lambda X, Y, Z: np.hypot(X, Z) < 13, "blackstone", only=lambda q: is_air[q])
    v.where((-14, f + 1, -14, 14, f + 3, 14), lambda X, Y, Z: np.hypot(X, Z) < 12.4, AIR)
    v.hoop((0, f, 0), 9, .5, "lava"); v.where((-11, f - 1, -11, 11, f - 1, 11), lambda X, Y, Z: X == X, "blackstone")
    for a in (0, 1, 2, 3): dx, dz = ((1, 0), (0, 1), (-1, 0), (0, -1))[a]; v.box(dx * 8 - abs(dz), f, dz * 8 - abs(dx), dx * 10 + abs(dz), f, dz * 10 + abs(dx), "polished_blackstone")
    for k in range(8): a = k * math.pi / 4 + .39; v.box(round(11 * math.cos(a)), f + 1, round(11 * math.sin(a)), round(11 * math.cos(a)), f + 11, round(11 * math.sin(a)), "polished_basalt[axis=y]")
    v.box(-1, f + 1, -1, 1, f + 1, 1, "polished_blackstone"); v.box(-1, f + 2, 0, 1, f + 2, 0, "iron_block"); v.box(-2, f + 3, 0, 2, f + 3, 0, "iron_block"); v.set(-3, f + 3, 0, "iron_block")            # an anvil for a big man
    for x, z, b in ((5, -4, "anvil"), (-5, -4, "blast_furnace[lit=true,facing=south]"), (-4, -5, "blast_furnace[lit=true,facing=south]"), (5, 3, "smithing_table"), (-5, 4, "water_cauldron[level=3]"), (4, 5, "grindstone[face=floor]")): v.set(x, f + 1, z, b)
    v.set(0, f + 14, 0, "shroomlight"); v.box(0, f + 9, 0, 0, f + 13, 0, "iron_chain[axis=y]"); v.set(0, f + 8, 0, "lantern[hanging=true]")
    v.chest(0, f + 1, -6, "south", "rich", hoard=True); v.chest(6, f + 1, 0, "west", "smith"); v.chest(-6, f + 1, 1, "east", "smith"); v.book(3, f + 1, -5, "south")
    out = next((z for z in range(14, 41) if v.ground_at(0, z) >= f - 2 and v.air(0, f + 4, z)), 40)
    v.box(-3, f, 11, 3, f + 5, out, "polished_blackstone_bricks", only=lambda q: ~is_air[q]); v.box(-2, f + 1, 10, 2, f + 4, 41, AIR); v.box(-2, f, 10, 2, f, 41, "polished_blackstone_bricks")
    v.box(-4, f, out - 1, 4, f + 7, out, "polished_blackstone_bricks"); v.box(-2, f + 1, out - 1, 2, f + 5, out, AIR)
    for z in range(13, out, 6): v.set(-2, f + 1, z, "lantern")
    # A path up to the rim.
    a = .8
    for k in range(700):
        a += .02; d = 34 - k * .039
        if d < 9: break
        x, z = round(d * math.cos(a)), round(d * math.sin(a))
        if abs(x) < 5 and z > 10: continue
        y = max(h for h in range(G - 8, G + H + 4) if not v.air(x, h, z)) if v.air(x, G + H + 4, z) else None
        if y: v.box(x - 1, y + 1, z - 1, x + 1, y + 3, z + 1, AIR); v.set(x, y, z, "gravel" if r.ch(.5) else "tuff")
    return 0, f + 1, min(41, out + 1)


@marvel("army", "the Clay Regiment", 32, "flat", None, 13, rise=16, down=20, weight=1.5,
        hint="A farmer dug a well {way} of here and found a face. He dug a bit more, and found that it was in a queue.",
        book=("Orders of the Day", "General, Clay", [
            "Stand here until you are relieved.",
            "It has been noted that you have not been relieved.",
            "It has been noted that you are still standing. The Emperor is dead, the Empire is dust, and you've never once fidgeted. I'm so very proud. At ease.",
            "I said at ease."]))
def army(v, r):
    v.clear(30)
    G = v.level(14, q=35)
    f = G - 11
    n = noise(r, (65, 65), 6, 2)
    for x in range(-29, 30):                               # an excavation, stepping down
        for z in range(-22, 23):
            q = min(29 - abs(x), 22 - abs(z)) + n[x + 32, z + 32] * .8; g = v.ground_at(x, z)
            y = f if q > 6 else f + 4 if q > 3.6 else f + 8 if q > 1.2 else None
            if y is not None and y < g + 1: v.box(x, y, z, x, g + 1, z, AIR); v.box(x, y - 2, z, x, y - 1, z, Mix("packed_mud*4 coarse_dirt*3 mud_bricks*2 terracotta"))
            elif y is not None: v.box(x, g, z, x, y - 1, z, "packed_mud")
    v.box(-23, f - 1, -16, 23, f - 1, 16, Mix("mud_bricks*5 packed_mud*3 terracotta"))
    clays = ["terracotta", "white_terracotta", "light_gray_terracotta", "brown_terracotta", "orange_terracotta"]
    for i, x in enumerate(range(-19, 20, 3)):
        for k, z in enumerate(range(-13, 14, 3)):
            if abs(x) < 3 and abs(z) < 5 or abs(z) == 1 and k == 4 or z == -1 or r.ch(.06): continue
            c, h = r.pick(clays), v.down(x, f + 2, z)
            if r.ch(.09): v.box(x, h, z, x + 1, h, z, c); v.set(x + 2, h, z, "decorated_pot"); continue                     # one that has fallen on parade
            v.set(x, h, z, c); v.set(x, h + 1, z, r.pick(clays)); v.set(x, h + 2, z, r.pick(["skeleton_skull[rotation=12]"]) if r.ch(.04) else r.pick(["carved_pumpkin[facing=east]"]) if r.ch(.03) else c)
            if r.ch(.45): v.box(x + 0, h, z + 1, x, h + 3, z + 1, r.pick(["oak_fence", "bamboo_fence"]))
            elif r.ch(.5): v.set(x, h + 3, z, r.pick(["mud_brick_slab", "stone_button[face=floor]", "cut_sandstone_slab"]))
    # The general, on horseback, four times the size of anyone.
    m = Mix("terracotta*3 orange_terracotta*2 brown_terracotta")
    for i in (-3, 3):
        for k in (-1, 1): v.box(i, f, k, i, f + 3, k, m)
    v.box(-4, f + 4, -1, 4, f + 6, 1, m); v.box(4, f + 6, 0, 5, f + 9, 0, m); v.box(5, f + 8, -1, 7, f + 9, 1, m); v.box(-5, f + 3, 0, -5, f + 6, 0, "black_terracotta"); v.box(-1, f + 7, -2, 1, f + 11, 2, "red_terracotta"); v.box(-1, f + 12, -1, 1, f + 14, 1, "white_terracotta"); v.box(-1, f + 15, -1, 1, f + 15, 1, "gold_block"); v.box(1, f + 9, 3, 8, f + 9, 3, "stripped_oak_log[axis=x]"); v.box(-1, f + 4, -2, 0, f + 6, -2, "red_terracotta"); v.box(-1, f + 4, 2, 0, f + 6, 2, "red_terracotta")
    # Behind them, the door they were guarding.
    v.box(-31, f - 1, -6, -22, f + 6, 6, "mud_bricks"); v.box(-30, f, -5, -23, f + 4, 5, AIR); v.box(-24, f, -1, -21, f + 2, 1, AIR); v.box(-22, f, -2, -22, f + 4, 2, "gold_block"); v.box(-22, f, -1, -22, f + 2, 1, AIR)
    v.box(-29, f, -1, -27, f, 1, "gold_block"); v.box(-28, f + 1, 0, -28, f + 1, 0, "red_terracotta"); v.chest(-29, f + 1, 0, "east", "rich", hoard=True); v.chest(-26, f, -5, "south", "crypt"); v.book(-26, f, 4, "north"); v.set(-24, f, 5, "soul_lantern"); v.set(-24, f, -5, "soul_lantern")
    for _ in range(12): x, z = r.i(-22, 22), r.pick([-15, 15, -10, 11]); v.ctx.suspicious(v, x, f - 1, z)
    for k in range(3):                                              # a stair down for the well-digger
        h = f + 4 * k
    v.steps(15, 14, 1, 0, f, "mud_bricks")
    return 30, v.level(1, 30, 14), 14
