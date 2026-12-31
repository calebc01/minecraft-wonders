"""Things that came down from a long way up."""
import math
import numpy as np
from ..blocks import AIR, B, is_air, is_fluid
from ..gen.scars import RIM, SCORCH
from ..voxel import Mix, noise
from .stage import Frame, curve, hills, marvel

HULL = Mix("white_concrete*8 light_gray_concrete*3 smooth_quartz*4 light_gray_terracotta*.4")
DARK = Mix("gray_concrete*4 polished_deepslate*2 black_concrete")


@marvel("starship", "the Fallen Ship", 58, "flat", None, 15, rise=50, down=20, weight=3,
        hint="A light fell {way} of here and ploughed up half a mile of country. It is still blinking.",
        book=("Translated, Roughly", "Unit 7", [
            "LOG. Descent not as planned. Ground closer than charted. Much closer.",
            "LOG. Hull open. Air: strange, but edible. The locals are made of cubes. Everything is made of cubes. I am checking my instruments.",
            "LOG. The instruments are now also cubes.",
            "LOG. Beacon lit. Help will arrive in four hundred of their years. I have started a garden."]))
def starship(v, r):
    v.clear(rect=(-56, -20, 40, 20))
    G = v.level(8, 14)
    n = noise(r, (117, 117), 8, 2)
    # The furrow: shallow where she first touched, deepest where she stopped, with earth thrown up on both sides.
    for x in range(-56, 38):
        t = (x + 56) / 94
        w, d = 5 + 5.5 * t, 1 + 8 * t ** 1.3 if x < 26 else 9 * (1 - (x - 26) / 13)
        for z in range(-19, 20):
            q = abs(z + 2 * math.sin(x * .07)) / w + n[x + 58, z + 58] * .12
            g = v.ground_at(x, z)
            if q < 1:
                y = int(min(g, G + 6) - d * (1 - q * q))
                v.box(x, y + 1, z, x, max(g, y) + 6, z, AIR); v.box(x, y - 1, z, x, y, z, SCORCH if r.ch(.55 + .4 * t) else "coarse_dirt")
            elif q < 1.75 and x > -48:
                h = int((3.2 * t + .8) * math.sin(math.pi * (1.75 - q) / .75) + n[x + 58, z + 20] * .8)
                for y in range(g + 1, g + 1 + h): v.set(x, y, z, RIM if y == g + h else "dirt")
    hills(v, [(33, z, r.i(6, 9), r.i(4, 7)) for z in (-7, 0, 7)], RIM)
    F = Frame(10, G + 1, 0, r.f(-4, 4), -4, r.f(-9, 9))
    body = lambda U, k=0: (6.4 - k) * np.sqrt(np.clip(1 - np.abs(np.where(U > 0, U / 25, U / 34)) ** 2.6, 0, 1))

    def hull(put, U, H, S):
        t = np.sqrt(S ** 2 + (H * 1.12) ** 2)
        g = noise(r, U.shape, 4)
        shell, inn = (t <= body(U)) & (U > -21 + 1.6 * g), t <= body(U) - 1.3
        put(shell, HULL)
        put(shell & (np.abs(H) < .55), DARK); put(shell & (np.abs(U % 9) < .7), DARK)
        put(shell & inn & (U < 21), AIR)
        put(inn & (H < -1.4) & (U < 20) & (U > -20), DARK); put(inn & (np.abs(H + 2) < .6) & (U > -21) & (U < 20), "light_gray_concrete")
        put(shell & (U > 13) & (U < 21) & (H > .4) & (H < 4) & ~inn, "cyan_stained_glass")                                   # the bridge windows
        put(inn & (np.abs(U - 10) < .6) & (H > -1.5) & ~((np.abs(S) < 1.1) & (H < 1.6)), "gray_concrete"); put(inn & (np.abs(U + 8) < .6) & (H > -1.5) & ~((np.abs(S) < 1.1) & (H < 1.6)), "gray_concrete")
        put((np.abs(S) > 3) & (np.abs(S) < 19 - .5 * (U + 14)) & (U > -16) & (U < 6 - .55 * np.abs(S)) & (np.abs(H + .6) < .9) & ~((S > 12) & (g > -.3)), HULL)        # wings, one of them short
        put((np.abs(S) > 4) & (np.abs(S) < 19 - .5 * (U + 14)) & (np.abs(U - 5 + .55 * np.abs(S)) < 1.1) & (np.abs(H + .6) < .9) & ~((S > 12) & (g > -.3)), "orange_concrete")
        put((np.abs(S) < .8) & (H > 3) & (H < 15) & (U < -8 - (H - 4) * .7) & (U > -19 - (H - 4) * .35), HULL); put((np.abs(S) < .8) & (H > 12) & (H < 15) & (U < -8 - (H - 4) * .7) & (U > -19 - (H - 4) * .35), "orange_concrete")
    v.solid(F, (-23, -8, -20), (27, 15, 20), hull)
    for s in (-1, 1):                                               # engines, still warm
        c = [F.at(-24, 0, s * 8), F.at(-10, 0, s * 8)]
        if s > 0: c[0] = F.at(-17, -1, 9)
        v.tube(c, 2.6, DARK); v.tube([c[0], F.at(-15, 0, s * 8)], 1.6, "magma_block"); v.ball(*c[0], 1.3, "sea_lantern")
    # The tail came off a good way back.
    T = Frame(-33, v.level(3, -33) + 1, 5, 70, 25, 40)
    v.solid(T, (-8, -6, -6), (3, 6, 6), lambda put, U, H, S: put((np.sqrt(S ** 2 + H ** 2) < 5) & (np.sqrt(S ** 2 + H ** 2) > 3.6) & (noise(r, U.shape, 4) < .45), HULL))
    for _ in range(46):
        x, z = r.i(-54, 34), r.i(-18, 18)
        y = v.down(x, G + 14, z)
        if v.air(x, y, z): v.set(x, y, z, r.pick(["light_gray_concrete", "iron_block", "waxed_copper_grate", "gray_concrete", "white_concrete", "iron_bars", "magma_block"]))
    for _ in range(9):
        x, z = r.i(-46, -14), r.i(-5, 5); y = v.down(x, G + 6, z)
        v.set(x, y - 1, z, "netherrack" if r.ch(.5) else "hay_block"); v.set(x, y, z, "campfire[lit=true,signal_fire=true]")
    # Inside: bridge, sleepers, reactor.
    at = lambda u, s, h=-1: F.cell(u, h, s)
    for u in (-5, -2, 1, 4, 7):
        for s in (-3.6, 3.6):
            x, y, z = at(u, s); y = v.down(x, y + 1, z)
            for h in range(3): v.set(x, y + h, z, "light_blue_stained_glass" if h < 2 else "sea_lantern")
    x, y, z = at(-13, 0); y = v.down(x, y + 1, z)
    v.box(x - 1, y, z - 1, x + 1, y, z + 1, "polished_deepslate"); v.box(x, y + 1, z, x, y + 3, z, "crying_obsidian")
    for i, k in ((1, 1), (-1, 1), (1, -1), (-1, -1)): v.box(x + i, y + 1, z + k, x + i, y + 3, z + k, "lightning_rod[facing=up]")
    for s in (-2, 2): v.chest(*F.at(-17, 0, s), theme="common")
    x, y, z = at(17, 0); y = v.down(x, y + 1, z); v.set(x, y, z, "respawn_anchor[charges=2]")
    for s in (-2, -1, 1, 2): c = at(18, s); v.set(c[0], v.down(*c), c[2], "waxed_copper_bulb[lit=true]")
    v.book(*F.at(14, 0, -2), "west"); v.chest(*F.at(13, 0, 2), theme="rich", hoard=True, facing="west")
    # Lights along her spine, and two more that keep their own time.
    top = max(F.cell(u, 7, 0)[1] for u in (-8, 6))
    v.box(-2, top - 2, -1, 9, top - 1, 2, "light_gray_concrete", only=lambda a: is_air[a]); v.blinker(-2, top, 0, 9, casing="gray_concrete")
    x, y, z = F.cell(0, 1, -15); v.box(x, y - 1, z, x + 4, y - 1, z + 1, "gray_concrete"); v.blinker(x, y, z, 2, casing="gray_concrete")
    # A hatch hangs open on the shallow side, with a ramp down.
    s = 1
    v.solid(F, (-1, -1.4, 3), (2, 2, 8), lambda put, U, H, S: put(U == U, AIR))
    for k in range(9): x, y, z = F.cell(0.5, -2 - k * .5, 5.5 + k); v.box(x - 1, y, z, x + 1, y, z, "gray_concrete"); v.box(x - 1, y + 1, z, x + 1, y + 3, z, AIR)
    return 0, v.level(3, 0, 24), 26


@marvel("saucer", "the Disc Under the Ice", 40, "flat", ("snowy", "ice", "frozen", "grove", "taiga"), 13, down=26, weight=2.2,
        hint="Diggers went {way} looking for coal, and found a floor. Then they found it was a roof.",
        book=("Dig Diary", "Foreman Halvard", [
            "Tuesday. Struck metal at two fathoms. Very smooth, and very round. The lads think it is a plate.",
            "Friday. It is not a plate. It is ninety paces across, and it is warm.",
            "Sunday. A door opened. We didn't open it.",
            "Monday. The lads want to go home. I have told them that it's only a plate."]))
def saucer(v, r):
    v.clear(38)
    G = v.level(16)
    R = 25
    F = Frame(0, G - 4, 0, r.f(0, 360), r.f(10, 14), 0)
    n = noise(r, (81, 81), 9, 2)
    for x in range(-34, 35):                              # the dig
        for z in range(-34, 35):
            q = math.hypot(x, z) / 32 + n[x + 40, z + 40] * .13
            if q < 1:
                g = v.ground_at(x, z); y = int(g - 11 * min(1, (1 - q) * 2.6))
                v.box(x, y + 1, z, x, g + 3, z, AIR); v.box(x, y - 1, z, x, y, z, Mix("packed_ice*3 snow_block*3 blue_ice*.6"))

    def disc(put, U, H, S):
        d = np.hypot(U, S)
        up, dn = 5.2 * np.sqrt(np.clip(1 - (d / R) ** 2, 0, 1)), 4.4 * np.sqrt(np.clip(1 - (d / R) ** 2, 0, 1))
        dome = (d < 9.4) & (H < 4.6 + 6 * np.sqrt(np.clip(1 - (d / 9.4) ** 2, 0, 1)))
        body = (d <= R) & (H <= up) & (H >= -dn) | dome & (H > 0)
        inn = (d <= R - 5) & (H <= up - 1.3) & (H >= -1.5) | (d < 8.2) & (H > 0) & (H < 4.4 + 5 * np.sqrt(np.clip(1 - (d / 8.4) ** 2, 0, 1)))
        put(body, Mix("light_gray_concrete*3 iron_block*4 waxed_weathered_copper*.5")); put(body & (np.abs(d - 15) < .6), "gray_concrete"); put(body & (d > R - 1.6), "gray_concrete")
        put(dome & (H > 6), "lime_stained_glass"); put(inn, AIR); put(inn & (H < -.6), "gray_concrete")
        a = np.arctan2(S, U)
        put(inn & (np.abs(d - 11) < .6) & (H > -1) & ~(np.abs(((a / (np.pi / 2)) % 1) - .5) < .1), "light_gray_concrete")
        put(body & (np.abs(d - 20) < .8) & (H > 0) & ((a * 6 / np.pi) % 1 < .22), "sea_lantern")
        put(inn & (H < -.6) & (np.abs(d - 5) < .6), "lime_stained_glass"); put(inn & (H < -.6) & (d < 1.6), "sea_lantern")
    v.solid(F, (-R - 1, -7, -R - 1), (R + 1, 12, R + 1), disc)
    # Its door, on the high side, and the planks the diggers laid to it.
    d = max(((F.at(R * math.cos(a), 0, R * math.sin(a)), a) for a in np.arange(0, 6.28, .2)), key=lambda q: q[0][1])
    a = d[1]
    for q in np.arange(9, 34, .5):
        x, y, z = F.at(min(q, 27) * math.cos(a), -.5, min(q, 27) * math.sin(a)); k = q - min(q, 27)
        x, z, y = round(x + k * math.cos(math.radians(0)) * F.R[0, 0] * math.cos(a) + k * F.R[0, 2] * math.sin(a)), round(z + k * F.R[2, 0] * math.cos(a) + k * F.R[2, 2] * math.sin(a)), round(y)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1) if q > 26 else (0,):
                v.box(x + i, y + 1, z + j, x + i, y + 3, z + j, AIR)
                if q > 19: v.set(x + i, y, z + j, "spruce_planks" if q > 26 else "gray_concrete")
    ex, ey, ez = x, y + 1, z
    for u, s in ((8.8, 0), (-3, 7)):                                                  # chairs too tall for anybody
        x, y, z = F.cell(u * .7, 0, s * .7); y = v.down(x, y + 1, z); v.box(x, y, z, x, y + 1, z, "lime_concrete"); v.set(x, y + 2, z, "end_rod")
    v.chest(*F.at(0, 1, 4), theme="rich", hoard=True); v.book(*F.at(3, 1, -4), "south"); v.chest(*F.at(-14, 0, 3), theme="deep" if r.ch(.3) else "common"); v.chest(*F.at(12, 0, -8))
    x, y, z = F.cell(0, 10, 0); y += 2
    v.box(x - 1, y - 2, z - 1, x + 5, y - 1, z + 2, "gray_concrete", only=lambda q: is_air[q]); v.blinker(x - 1, y, z, 3, casing="gray_concrete")
    for k in range(4):                                                         # the diggers' camp
        t = .8 + k * .35; x, z = round(37 * math.cos(t)), round(37 * math.sin(t))
        if max(abs(x), abs(z)) > 36: continue
        g = v.ground_at(x, z) + 1
        for i in range(-2, 3): v.box(x - 2, g + 2 - abs(i), z + i, x + 2, g + 2 - abs(i), z + i, "white_wool")
        v.box(x - 2, g, z - 1, x + 2, g, z + 1, AIR); v.set(x - 1, g, z, "barrel[facing=up]"); v.set(x + 3, g, z, "campfire")
    return ex, ey, ez


@marvel("moon", "the Fallen Moon", 38, "flat", None, 15, rise=50, down=26, weight=1.6,
        hint="They say there used to be two moons. The other one is {way} of here, and it hums.",
        book=("The Lesser Moon", "Astronomer Vael", [
            "It was the smaller of the two, and followed the other about like a dog. Hardly anyone looked at it.",
            "The night it fell, it came down slowly. It chose a place where nobody was sleeping. I have always thought that was considerate.",
            "It is hollow. It shines on the inside. All that time we thought the light was only borrowed."]))
def moon(v, r):
    v.clear(36)
    G, R = v.level(14), 18
    n = noise(r, (77, 77), 7, 2)
    for x in range(-34, 35):
        for z in range(-34, 35):
            d = math.hypot(x, z) + n[x + 38, z + 38] * 3
            g = v.ground_at(x, z)
            if d < 25: y = int(g - 8 * (1 - (d / 25) ** 2)); v.box(x, y + 1, z, x, g + 4, z, AIR); v.box(x, y - 1, z, x, y, z, SCORCH)
            elif d < 33:
                for y in range(g + 1, g + 1 + int(5 * math.sin(math.pi * (d - 25) / 8) + n[x + 38, z + 38])): v.set(x, y, z, RIM)
    cy = G + 6
    rock = Mix("end_stone*5 calcite*3 diorite*2 smooth_sandstone")
    v.ball(0, cy, 0, R, rock)
    for _ in range(20):                                       # its own craters
        p = r.g.normal(size=3); p /= np.linalg.norm(p); q = r.f(2, 5)
        v.ball(p[0] * (R + q * .55), cy + p[1] * (R + q * .55), p[2] * (R + q * .55), q, AIR, only=lambda a: a != B("coarse_dirt"))
        v.ball(p[0] * (R - q * .3), cy + p[1] * (R - q * .3), p[2] * (R - q * .3), q * .6, "tuff", only=lambda a: a == B("end_stone"))
    v.ball(0, cy, 0, 11, Mix("ochre_froglight*1.3 calcite*4 smooth_quartz*3 amethyst_block*2"))
    v.ball(0, cy, 0, 9.6, AIR)
    # Split from crown to waist on the near side.
    v.where((-R, cy - 6, 2, R, cy + R + 1, R + 2), lambda X, Y, Z: np.abs(X + 2.2 * np.sin(Y * .55) + np.sin(Z * .8)) < .4 + (Y - cy + 8) * .22, AIR)
    v.box(-2, cy - 7, 8, 2, cy - 3, R + 6, AIR); v.box(-2, cy - 8, 6, 2, cy - 8, R + 3, rock)
    for z in range(24, 36): g = v.ground_at(0, z); v.box(-2, g + 1, z, 2, g + 7, z, AIR)                  # a way in through the rim, level with its door
    v.box(-2, cy - 8, R + 3, 2, cy - 8, 26, rock); v.box(-2, cy - 7, R + 3, 2, cy - 3, 26, AIR); v.steps(0, 26, 0, 1, cy - 7, rock)
    for _ in range(60):
        p = r.g.normal(size=3); p /= np.linalg.norm(p); P = [np.array([0, cy, 0]) + p * 10.5, np.array([0, cy, 0]) + p * r.f(5.5, 8.5)]
        if p[1] < -.5 or p[2] > .5: continue
        v.tube(P, .4, r.pick(["amethyst_block", "smooth_quartz", "ochre_froglight"]))
    v.disk((0, cy - 8, 0), 7, "smooth_quartz", t=.5); v.disk((0, cy - 8, 0), 2, "sea_lantern", t=.5)
    v.where((-7, cy - 7, -7, 7, cy - 4, 7), lambda X, Y, Z: X ** 2 + Z ** 2 < 45, AIR)
    v.chest(0, cy - 6, -4, theme="rich", hoard=True); v.book(4, cy - 6, 0, "west"); v.chest(-4, cy - 6, 1, "east", "crypt")
    return 0, v.level(2, 0, 35), 36


@marvel("robot", "the Sleeping Automaton", 36, "flat", ("forest", "taiga", "jungle", "plains", "meadow", "savanna", "swamp", "grove"), 12, rise=60, down=8, weight=2,
        hint="It sits {way} of here with moss in its lap. One of its eyes is still going. I waved. I don't know why I waved.",
        book=("Maintenance Record", "Apprentice Fenn", [
            "Oiled the left knee. Swept the chest. Removed one (1) family of squirrels.",
            "The master says it was built to guard us from something, and that it did. He won't say what. He looks at the sky.",
            "It sat down on the last day of the war and it has not got up. I still oil the knee. I'd want somebody to."]))
def robot(v, r):
    v.clear(32)
    G = v.level(10)
    skin = Mix("waxed_oxidized_copper*5 waxed_weathered_copper*4 waxed_exposed_copper*1.5 waxed_oxidized_cut_copper*2 mossy_cobblestone*.8")
    joint, plate = Mix("polished_deepslate*3 deepslate_tiles*2"), Mix("waxed_weathered_cut_copper*3 waxed_exposed_cut_copper*2")
    B_ = Frame(0, G, -8, 90, r.f(-3, 3), r.f(-4, 4))             # u forward (+z), h up
    v.block(B_, (-5, -1, -7), (6, 5, 7), joint)                      # hips
    v.solid(B_, (-6, 6, -9), (7, 25, 9), lambda put, U, H, S: (put(np.abs(S) < 6.5 + (H - 6) * .14, skin), put((np.abs(S) < 5 + (H - 6) * .14) & (np.abs(U) < 4.6) & (H > 7.5) & (H < 23.6), AIR), put((np.abs(S) < 5 + (H - 6) * .14) & (np.abs(U) < 4.6) & (np.abs(H - 15.5) < .6), "waxed_cut_copper"), put((np.abs(U - 7) < 1) & ((np.abs(H - 12) < .6) | (np.abs(H - 20) < .6)), plate)))
    v.disk(B_.at(6.6, 16, 0), 3.6, "waxed_copper_bulb[lit=true]", (0, 0, 1), .8); v.disk(B_.at(7, 16, 0), 2.4, "orange_stained_glass", (0, 0, 1), .8)
    H_ = Frame(*B_.at(2, 27, 0), 90 + r.f(-10, 10), -14, r.f(-6, 6))                 # the head, bowed
    v.block(H_, (-2, -3, -2), (2, 1, 2), joint)
    v.solid(H_, (-5, 1, -6), (6, 11, 6), lambda put, U, H, S: (put(~((np.abs(S) > 4.6) & (H > 9)), skin), put((U < 4) & (U > -4) & (np.abs(S) < 4.6) & (H > 2.4) & (H < 9.4), AIR), put((U > 4.4) & (H < 4) & (np.round(S) % 2 == 0), joint)))
    for s in (-3, 3): v.disk(H_.at(6, 7, s), 1.7, joint, (0, 0, 1), .8); v.disk(H_.at(6.4, 7, s), 1, "gray_stained_glass" if s < 0 else "sea_lantern", (0, 0, 1), .8)
    v.rod(H_, (0, 11, 0), (0, 16, 0), .4, "lightning_rod[facing=up]"); v.ball(*H_.at(-3, 11, -4), 1.4, "azalea_leaves[persistent=true]")
    for s in (-1, 1):
        k = B_.at(20 if s > 0 else 9, 3 if s > 0 else 12, s * 6)                   # one leg out straight, the other knee drawn up
        v.tube([B_.at(4, 3, s * 5), k], 3, skin); v.ball(*k, 3.4, joint)
        f = B_.at(33 if s > 0 else 15, 2, s * 7)
        v.tube([k, f], 2.7, skin); Q = Frame(*f, 90, 0, 0); v.block(Q, (-3, -2, -3), (4, 6 if s > 0 else 1, 3), plate)
        e, h = B_.at(2 if s > 0 else 8, 13, s * 13), B_.at(6 if s > 0 else 12, 3 if s > 0 else 15, s * (15 if s > 0 else 8))
        v.ball(*B_.at(0, 22, s * 10), 3.8, plate); v.tube([B_.at(0, 22, s * 10), e], 2, skin); v.ball(*e, 2.5, joint); v.tube([e, h], 2, skin); v.ball(*h, 2.8, plate)
        for t in (-2, 0, 2): v.tube([h, (h[0] + t, h[1] - (2 if s > 0 else 1), h[2] + 5)], .8, joint)
    # A door in its side, two floors of works, and the ladder up into its head.
    x, y, z = B_.cell(-2, 7, 0)
    fl = B_.cell(0, 8, 0)[1]
    v.box(-1, fl, -16, 1, fl + 2, -8, AIR); v.box(-1, fl - 1, -16, 1, fl - 1, -10, plate)
    v.steps(0, -17, 0, -1, fl, "mossy_cobblestone")
    for q in ((-4, 11), (4, 12), (-3, 19)):                                                   # gears
        c = B_.at(-3, q[1], q[0]); v.disk(c, 2.6, "waxed_cut_copper", (0, 0, 1), .5); v.set(*(round(w) for w in c), "gold_block")
    top = H_.cell(0, 5, 0)[1]
    lx, lz = 3, round(B_.o[2]) + 1
    v.box(lx + 1, fl, lz, lx + 1, top, lz, joint); v.ladder(lx, lz, fl, top, "west")
    for y in (B_.cell(0, 16, 0)[1],): v.chest(-3, y + 1, lz + 1, "east", "common"); v.set(0, y + 3, lz, "lantern")
    v.set(0, fl + 5, lz + 2, "lantern"); v.chest(-3, fl + 1, lz + 2, "east", "mine")
    c = H_.at(0, 4, -2); v.chest(*c, theme="rich", hoard=True); v.book(*H_.at(2, 4, 1), "north")
    # An eye that has not gone out.
    x, y, z = H_.cell(4, 12, -2); y += 1; v.box(x - 1, y - 1, z, x + 5, y - 1, z + 1, "deepslate_tiles"); v.blinker(x - 1, y, z, 3, casing="deepslate_tiles")
    v.skirt(0, 0, 18, G + 1); v.skirt(-7, 22, 6, G)
    for _ in range(130):
        x, z = r.i(-18, 18), r.i(-20, 30); y = v.down(x, G + 44, z, 60)
        if y > G + 1 and v.air(x, y, z): v.set(x, y, z, r.wpick({"moss_carpet": 6, "azalea": 1, "fern": 1, "oak_leaves[persistent=true]": 1.5}) if y > G else "fern")
    for _ in range(90):
        x, y, z = r.i(-18, 18), r.i(G + 6, G + 32), r.i(-20, 24)
        if not v.air(x, y, z) and v.air(x, y, z + 1):
            for k in range(r.i(2, 7)):
                if v.air(x, y - k, z + 1): v.set(x, y - k, z + 1, "vine[north=true]")
                else: break
    return 0, v.level(3, 14, 32), 33
