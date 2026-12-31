"""Do the railways of the strip mines join up? python tools/rails.py WORLD

Follows each line from the yard, the way a minecart would, and reports how far down it gets before a gap."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from wonders.blocks import STATES, is_air
from wonders.voxel import Rng
from wonders.world import Canvas, World
D = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}


def ends(shape):
    if shape.startswith("ascending"):
        a, b = D[shape.split("_")[1]]
        return [(a, 1, b), (-a, 0, -b)]
    return [(*D[q][:1], 0, D[q][1]) for q in shape.split("_")]


w = World(sys.argv[1], lambda *_: 0)
J = json.load(open(os.path.join(sys.argv[1], "wonders.json"), encoding="utf-8"))["runs"][-1]
for s in J["sites"]:
    if s["kind"] != "strip": continue
    x, y, z = s["entrance"]
    b = next(b for b in J["boxes"] if b[0] <= x <= b[2] and b[1] <= z <= b[3])
    c = Canvas(w, Rng(0), *b)
    R = {}
    for i, (n, p) in enumerate(STATES):
        if n in ("rail", "powered_rail"):
            for q in zip(*(c.arr == i).nonzero()): R[tuple(int(a + o) for a, o in zip(q, c.o))] = (dict(p)["shape"], n)
    at = lambda q, d: next((r for r in ((q[0] + d[0], q[1] + d[1], q[2] + d[2]), (q[0] + d[0], q[1] + d[1] - 1, q[2] + d[2])) if r in R and any((r[0] + e[0], r[2] + e[2]) == (q[0], q[2]) and r[1] + e[1] - q[1] in (0, 1) for e in ends(R[r][0]))), None)
    loose = sum(bool(is_air[c.get(a, h - 1, k)]) for a, h, k in R)
    seen, best = set(), []
    for q in R:
        if q in seen: continue
        run, todo = [], [q]; seen.add(q)
        while todo:
            p = todo.pop(); run.append(p)
            for d in ends(R[p][0]):
                n = at(p, d)
                if n and n not in seen: seen.add(n); todo.append(n)
        best.append((len(run), max(p[1] for p in run), min(p[1] for p in run)))
    best.sort(reverse=True)
    top = max((r for r in best if r[1] >= y), default=best[0])
    best.insert(0, top)
    print(f"{s['name']}: {len(R)} rails, line from the yard {best[0][0]} from y {best[0][1]} to {best[0][2]} (rim {y}, floor {s['info']['floor']}), {len(best) - 1} runs, {loose} unsupported, {s.get('villagers') and 'villagers' or s.get('illagers') and 'illagers' or 'empty'}")
