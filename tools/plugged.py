"""Developer tool: do the walls of strip mines stand open wherever the pit broke into a cave?

    python tools/plugged.py WORLD ORIGINAL_WORLD

Counts the cells of natural caves (dry, and flooded) that touched the dug-out pit, and how many are now stopped up with something solid.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from wonders.blocks import STATES, is_air, is_fluid
from wonders.voxel import Rng
from wonders.world import World, Canvas, YMIN

if __name__ == "__main__":
    new, old = World(sys.argv[1], lambda *_: 0), World(sys.argv[2], lambda *_: 0)
    for run in json.load(open(os.path.join(sys.argv[1], "wonders.json")))["runs"]:
        for s in run["sites"]:
            if s["kind"] != "strip": continue
            x, y, z = s["entrance"]
            bx = next(b for b in run["boxes"] if b[0] <= x <= b[2] and b[1] <= z <= b[3])
            A, O = (Canvas(w, Rng(0), *bx) for w in (new, old))
            g = O.ground()
            a, o = A.arr, O.arr
            deep = np.arange(a.shape[1])[None, :, None] + YMIN < np.minimum(g, y)[:, None, :] - 3
            pit = is_air[a] & ~is_air[o] & ~is_fluid[o] & deep
            near = np.zeros_like(pit)
            near[1:] |= pit[:-1]; near[:-1] |= pit[1:]; near[:, :, 1:] |= pit[:, :, :-1]; near[:, :, :-1] |= pit[:, :, 1:]
            shut = ~is_air[a] & ~is_fluid[a]
            out = []
            for name, m in (("dry", is_air[o]), ("flooded", is_fluid[o])):
                m = m & near & deep
                names = {}
                for i in a[m & shut].tolist(): names[STATES[i][0]] = names.get(STATES[i][0], 0) + 1
                out.append(f"{name} {int(m.sum())}, stopped up {int((m & shut).sum())} {dict(sorted(names.items(), key=lambda q: -q[1])[:7])}")
            print(s["name"], *out, sep="  ")
