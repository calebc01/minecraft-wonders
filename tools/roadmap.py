"""How the roads of a world would fit together: python tools/roadmap.py "World" seed [spacing] [map.png]

Plans only; nothing is written to the world. Lists the roads, then draws them over the lie of the land.
"""
import collections, sys, time
sys.path.insert(0, ".")
import numpy as np
from PIL import Image, ImageDraw
from wonders.planner import SPACING, Planner
from wonders.voxel import Rng
from wonders.world import World


def main():
    world, seed = sys.argv[1], int(sys.argv[2])
    spacing = int(sys.argv[3]) if len(sys.argv) > 3 else SPACING
    w = World(world, lambda *_: None); w.scan(10)
    pl = Planner(w, Rng(seed), w.level["spawn"], None)
    t = time.time()
    sites, lanes = pl.plan(spacing)
    name = lambda s: s.name if s else "the lowlands"
    for q in lanes: print(f"  {q['a'].kind}: {name(q['a'])} -> {q['b'].kind if q['b'] else '-'}: {name(q['b'])}, {len(q['path'])} blocks, {len(q.get('forks', []))} forks")
    met = {id(s) for q in lanes for s in (q["a"], q["b"])}
    kinds = collections.Counter("fork" if q["a"].kind == "fork" else "summit" if q["b"] is None else "great" for q in lanes)
    great = [s for s in sites if s.major and s.kind != "sky"]
    P = [q["path"][:, :2] for q in lanes]
    print(f"seed {seed}: {len(lanes)} roads {dict(kinds)}, {sum(map(len, P)):,} blocks; {sum(id(s) in met for s in great)}/{len(great)} great sites on a road, "
          f"{sum(id(s) in met for s in sites if not s.major)} lesser; planned in {time.time() - t:.0f}s")
    if len(sys.argv) > 4:
        h = w.h4.astype(float); h = np.clip((h - 50) / 110, 0, 1)
        im = np.stack([60 + 150 * h, 95 + 110 * h, 60 + 130 * h], -1); im[w.w4] = (60, 90, 150)
        im = Image.fromarray(im.astype(np.uint8).transpose(1, 0, 2)); d = ImageDraw.Draw(im)
        at = lambda x, z: (x / 4 - w.c0[0] * 4, z / 4 - w.c0[1] * 4)
        for q in lanes: d.line([at(*p) for p in q["path"][::4, :2]], fill=(255, 150, 40) if q["a"].kind == "fork" else (255, 240, 170), width=2)
        for s in sites:
            (x, z), k = at(s.x, s.z), 5 if s.major else 2
            d.ellipse((x - k, z - k, x + k, z + k), fill=(200, 30, 30) if s.major else (250, 250, 250))
        im.save(sys.argv[4])


if __name__ == "__main__": main()
