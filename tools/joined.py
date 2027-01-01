"""Developer tool: is the paving of every road unbroken, from open country right up to the place?   python tools/joined.py WORLD UNBUILT_LAND

Compares a finished world with the land it was built on, and follows the built surface outwards from the entrance. Stretches lost to
decay (grown over) are forgiven and counted apart. A gap of up to 16 blocks is listed: it may be a fallen bridge, or it may not. What it is looking for is road that was never built.

The surest test comes before the wear: build the world with the environment variable WONDERS_UNWORN=1, which lays the same roads as new.
Then every gap is a mistake.
"""
import collections, json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EARTH = ("grass_block", "dirt", "coarse_dirt", "podzol", "moss_block", "snow_block", "powder_snow", "snow", "mud", "gravel", "sand")


def paving(path, land, x0, z0, x1, z1, earth=False):
    """(made, top, ox, oz): which columns have something built that can be walked on, and the levels of all such floors."""
    import wonders.world as W
    W.check_not_open = lambda *_: None                                        # it only reads, and its workers would lock each other out
    from wonders.blocks import STATES, is_fluid, is_log
    from wonders.gen import approach
    from wonders.voxel import Rng
    c, o = (W.Canvas(W.World(p, lambda *_: 0), Rng(0), x0, z0, x1, z1) for p in (path, land))
    a = c.arr; free = approach.open_[a]
    name = np.array([not earth and STATES[i][0] in EARTH[:8] or STATES[i][0].endswith(("_wall", "_fence", "lantern")) for i in range(len(STATES))])
    f = np.zeros(a.shape, bool)
    f[:, :-2] = ~free[:, :-2] & free[:, 1:-1] & free[:, 2:] & (a != o.arr)[:, :-2] & ~is_fluid[a][:, :-2] & ~is_log[a][:, :-2] & ~name[a][:, :-2]
    f[:, :-3] |= ~free[:, :-3] & ~is_fluid[a][:, :-3] & (a != o.arr)[:, :-3] & ~name[a][:, :-3] & np.array([STATES[i][0].endswith("_slab") for i in range(len(STATES))])[a][:, 1:-2] & free[:, 2:-1]
    return f, c.o


def one(job):
    path, land, q, end, kind, e = job
    from wonders.world import WorldError
    x, z, y = q[end]; other = q["start" if end == "end" else "end"]
    for M in (95, 60, 35, 20):
        box = min(x, e[0]) - M, min(z, e[2]) - M, max(x, e[0]) + M, max(z, e[2]) + M
        try: f, o = paving(path, land, *box); break
        except WorldError: f = None
    if f is None: return None
    pts = np.argwhere(f); lo, hi = min(y, e[1]) - 45, max(y, e[1]) + 45; pts = pts[(pts[:, 1] + o[1] > lo) & (pts[:, 1] + o[1] < hi)]
    at = collections.defaultdict(list)
    for a, b, c in pts: at[int(a), int(c)].append(int(b))
    d = np.array([x - e[0], z - e[2]], float); far = math.hypot(*d) or 1
    def walk(seeds, r, lev):
        seen = set(seeds); st = list(seeds); best = 0
        while st:
            a, b, c = st.pop(); best = max(best, math.hypot(a + o[0] - e[0], c + o[2] - e[2]))
            for i in range(-r, r + 1):
                for k in range(-r, r + 1):
                    for h in at.get((a + i, c + k), ()):
                        if (a + i, h, c + k) not in seen and abs(h - b) <= lev(max(abs(i), abs(k))): seen.add((a + i, h, c + k)); st.append((a + i, h, c + k))
        return best, seen
    n = {"pit": 19, "hold": 19}.get(kind, 9)
    seeds = [(int(a), int(b), int(c)) for a, b, c in pts if max(abs(a + o[0] - e[0]), abs(c + o[2] - e[2])) <= n and abs(b + o[1] + 1 - e[1]) < 6]
    want = far + min(M, math.dist(q["start"][:2], q["end"][:2])) * .6
    a, seen = walk(seeds, 3, lambda s: s)
    if a >= want: return "joined", a - far
    f, _ = paving(path, land, *box, True)      # roadbed that has grown over counts too
    for a_, b_, c_ in np.argwhere(f):
        if lo < b_ + o[1] < hi and int(b_) not in at[int(a_), int(c_)]: at[int(a_), int(c_)].append(int(b_))
    g, near = walk(list(seen), 5, lambda s: 2 if s > 3 else s)
    if g >= want: return "decay", g - far
    b, _ = walk(list(near), 16, lambda s: 2 if s > 5 else s)
    return ("gap" if b >= want else "BROKEN"), g - far


if __name__ == "__main__":
    W, land = sys.argv[1:3]
    J = json.load(open(W + "/wonders.json", encoding="utf-8"))["runs"][-1]; by = {s["name"]: s for s in J["sites"]}
    jobs = [(W, land, q, k, by[n]["kind"], by[n]["entrance"]) for q in J["roads"] for k, n in (("start", q["a"]), ("end", q["b"])) if n in by and by[n]["kind"] != "sky"]
    with ProcessPoolExecutor(5) as ex: R = list(ex.map(one, jobs))
    print(os.path.basename(W), len(R), dict(collections.Counter(r[0] if r else "unchecked" for r in R)))
    for j, r in zip(jobs, R):
        if r and r[0] in ("gap", "BROKEN"): print("  ", r[0], j[4], next(n for n in (j[2]["a"], j[2]["b"]) if n in by and by[n]["entrance"] == j[5]), "entrance", j[5], "road ends", j[2][j[3]], "reached", round(r[1]))
