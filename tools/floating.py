"""Do the aqueducts of a finished world stand on the ground?

    python tools/floating.py WORLD [ORIGINAL_WORLD]      (the original land settles what is only a cave under a hill)

Looks down every pier, and under each spring, for masonry with open air beneath it."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from wonders.blocks import STATES, is_air, is_ground, is_plant
from wonders.gen.aqueduct import path
from wonders.voxel import Rng
from wonders.world import YMIN, Canvas, World

SPAN = 11


def column(a, top=None):
    """(top, height of the masonry, air between it and the natural ground) for one column of block ids, bottom to top."""
    solid = ~(is_air[a] | is_plant[a])
    if top is None: top = len(a) - 1 - int(np.argmax(solid[::-1]))
    k = top
    while k > 3:
        if is_ground[a[k - 2:k + 1]].all(): return top, top - k, 0      # it stands on the ground
        if not solid[k]:
            j = k
            while j > 0 and not solid[j]: j -= 1
            if k - j > 3 or STATES[a[j]][0] != "water": return top, top - k, k - j
            k = j                                                       # headroom over the channel
        k -= 1
    return top, top - k, 0


def main(world, original=None):
    w = World(world, lambda *_: 0)
    was = World(original, lambda *_: 0) if original else None
    surface = lambda x, z: (lambda c: int(c.ground()[x - c.o[0], z - c.o[2]]))(Canvas(was, Rng(0), x, z, x, z))
    with open(os.path.join(world, "wonders.json"), encoding="utf-8") as fh: J = json.load(fh)["runs"][-1]
    bad = n = 0
    for s in J["sites"]:
        q = s["info"].get("aqueduct")
        if not q: continue
        n += 1
        x, y, z = q["spring"]
        box = next(b for b in J["boxes"] if b[0] <= s["entrance"][0] <= b[2] and b[1] <= s["entrance"][2] <= b[3])
        cen = q.get("city") or [(box[0] + box[2]) // 2, (box[1] + box[3]) // 2]
        best = None
        for first in q.get("first") or "xz":
            P = path(dict(src=(x, z), dst=cen, first=first))
            rows = []
            for i in range(SPAN, len(P) - 8, SPAN):            # the middle of a pier begins every bay
                (a, b), (a2, b2) = P[i], P[i + 1]
                c = Canvas(w, Rng(0), a - 6, b - 6, a + 6, b + 6)
                g = c.ground()
                side = [g[u - c.o[0], v - c.o[2]] for u, v in ([(a, b - 6), (a, b + 6)] if b2 == b else [(a - 6, b), (a + 6, b)])]
                for o in (-1, 0, 1):
                    u, v = (a, b + o) if b2 == b else (a + o, b)
                    t, tall, gap = column(c.arr[u - c.o[0], :, v - c.o[2]])
                    if t - tall + YMIN < (surface(u, v) if was and gap else min(side)): gap = 0             # sunk into the ground, with a cave under it
                    rows.append((u, v, t, tall, gap))
            on = sum(y - q["drop"] - 1 <= r[2] + YMIN <= y + 5 for r in rows)
            if not best or on > best[0]: best = (on, rows)
        c = Canvas(w, Rng(0), x - 13, z - 13, x + 13, z + 13)
        g = c.ground()
        beside = np.mean([g[x + dx - c.o[0], z + dz - c.o[2]] for dx in range(-13, 14) for dz in range(-13, 14) if 144 < dx * dx + dz * dz <= 169])
        rim = [r[2] if r[2] and y - 1 - r[1] >= (surface(x + dx, z + dz) if was else beside - 8) else 0 for dx in range(-8, 9) for dz in range(-8, 9) if 16 < dx * dx + dz * dz <= 64 for r in [column(c.arr[x + dx - c.o[0], :, z + dz - c.o[2]], y - 1 - YMIN)]]
        air = [r for r in best[1] if r[4] > 1]
        spring = sum(v > 1 for v in rim)
        bad += bool(air or spring)
        print(f"{s['name']}: {len(best[1])} pier columns ({best[0]} on course), {len(air)} float, worst gap {max((r[4] for r in air), default=0)}, "
              f"tallest masonry {max((r[3] for r in best[1]), default=0)}; spring: {spring}/{len(rim)} columns float, worst {max(rim)}")
        for r in air[:4]: print(f"    X {r[0]} Z {r[1]}: top Y {r[2] + YMIN}, {r[4]} blocks of air under {r[3]} of masonry")
    print(f"{n} aqueducts, {bad} floating")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(*sys.argv[1:3]) else 0)
