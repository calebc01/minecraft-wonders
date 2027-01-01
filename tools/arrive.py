"""Developer tool: does every road lead all the way in?   python tools/arrive.py WORLD...

Walks each road's last stretch like a player, from 40 blocks out, and sees whether the entrance of the place can be reached without
jumping up more than one block. Also measures the gap left between the end of the paving and the entrance, across and up or down.
"""
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from walk import flood, passable, climb, tallb
from wonders.voxel import Rng
from wonders.world import Canvas, World


def end(a):
    path, q, s, k = a
    (x, z, y), (i, g, j) = q["start" if k == 0 else "end"], s["entrance"]
    out = s["kind"], s["name"], math.hypot(x - i, z - j), g - y
    import wonders.world
    wonders.world.check_not_open = lambda *_: None                            # it only reads, and its workers would lock each other out
    w = World(path, lambda *_: 0)
    for m in (30, 12, 2):
        try: c = Canvas(w, Rng(0), min(x, i) - m, min(z, j) - m, max(x, i) + m, max(z, j) + m); break
        except Exception: c = None
    if c is None: return *out, None
    A, o = c.arr, c.o
    p = passable[A]
    for r in range(4):
        for dy in range(6, -7, -1):
            for dx in range(-r, r + 1):
                for dz in range(-r, r + 1):
                    a, b, d = x + dx - o[0], y + dy - o[1], z + dz - o[2]
                    if max(abs(dx), abs(dz)) != r or not (1 < a < p.shape[0] - 2 and 1 < d < p.shape[2] - 2): continue
                    if p[a, b, d] and p[a, b + 1, d] and not p[a, b - 1, d]:
                        f = flood(p, climb[A], tallb[A], a, b, d)
                        u, v, t = i - o[0], g - o[1], j - o[2]
                        n = {"hold": 19, "pit": 19, "small": 7, "city": 8, "nether": 8}.get(s["kind"], 3)      # a stairwell is a hole with a pavement round it, and a city's middle is a fountain or a statue
                        if f[max(0, u - n):u + n + 1, max(0, v - 3):v + 4, max(0, t - n):t + n + 1].any(): return *out, True
    return *out, False


if __name__ == "__main__":
    for W in sys.argv[1:]:
        J = json.load(open(W + "/wonders.json", encoding="utf-8"))["runs"][-1]
        by = {s["name"]: s for s in J["sites"]}
        jobs = [(W, q, by[n], k) for q in J["roads"] for k, n in enumerate((q["a"], q["b"])) if n in by]
        with ProcessPoolExecutor(5) as ex: got = list(ex.map(end, jobs))
        print(os.path.basename(W), len(got), "arrivals, not walkable:", sum(g[4] is False for g in got), " unchecked:", sum(g[4] is None for g in got))
        for g in sorted(got, key=lambda g: (g[0], g[1])): print(f"  {g[0]:10} {g[1]:28} gap {g[2]:5.0f} across {g[3]:+4.0f} up   {'ok' if g[4] else 'NO' if g[4] is False else '?'}")
