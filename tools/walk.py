"""Developer tool: walk every site like a player (2 tall, jumps 1, climbs ladders) and report what can be reached.

    python tools/walk.py WORLD [ORIGINAL_WORLD]      (the original lets it ignore vanilla chests)
"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from numba import njit
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from wonders.blocks import Table, STATES, is_air, is_plant
from wonders.world import World, Canvas, WorldError, YMIN
from wonders.voxel import Rng

OPEN = ("water", "ladder", "scaffolding", "powered_rail", "vine", "torch", "wall_torch", "rail", "cobweb", "candle", "lantern", "soul_lantern", "seagrass", "kelp", "kelp_plant", "tall_seagrass", "glow_lichen")
passable = Table(lambda i: bool(is_air.fn(i) or is_plant.fn(i)) or STATES[i][0] in OPEN or STATES[i][0].endswith(("_carpet", "_trapdoor", "_door")))
climb = Table(lambda i: STATES[i][0] in ("ladder", "vine", "water", "scaffolding") or STATES[i][0].endswith("_trapdoor"))
tallb = Table(lambda i: STATES[i][0].endswith(("_wall", "_fence")))


@njit(cache=True)
def flood(p, c, tall, sx, sy, sz):
    nx, ny, nz = p.shape
    seen = np.zeros(p.shape, np.uint8)
    st = [(sx, sy, sz)]; seen[sx, sy, sz] = 1
    while st:
        x, y, z = st.pop()
        cand = []
        if c[x, y, z] or c[x, y - 1, z]: cand += [(x, y + 1, z), (x, y - 1, z)]
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = x + dx, z + dz
            if not (0 < a < nx - 1 and 0 < b < nz - 1): continue
            if p[a, y, b] and p[a, y + 1, b]:
                k = y
                while k > 1 and p[a, k - 1, b] and not c[a, k, b] and not c[a, k - 1, b] and y - k < 4: k -= 1
                if y - k < 4: cand.append((a, k, b))
            elif y + 3 < ny and p[x, y + 2, z] and p[a, y + 1, b] and p[a, y + 2, b] and not tall[a, y, b]: cand.append((a, y + 1, b))
        for q in cand:
            if 1 < q[1] < ny - 3 and p[q[0], q[1], q[2]] and p[q[0], q[1] + 1, q[2]] and not seen[q[0], q[1], q[2]]:
                seen[q[0], q[1], q[2]] = 1; st.append(q)
    return seen


class Partial(World):
    """A world that may be smaller than the one it is compared with: land it lacks counts as empty."""
    def chunk(self, cx, cz):
        try: return super().chunk(cx, cz)
        except WorldError: return {"sections": (9, (10, []))}


def check(a):
    path, s, bx = a
    w = World(path, lambda *_: 0)
    real = w.chunk
    def chunk(cx, cz):
        try: return real(cx, cz)
        except Exception: return {"sections": (9, (10, [])), "Status": (8, "minecraft:full")}
    w.chunk = chunk
    c = Canvas(w, Rng(0), bx[0] - 16, bx[1] - 16, bx[2] + 16, bx[3] + 16)
    A = c.arr
    p, cl, t = passable[A], climb[A], tallb[A]
    x, y, z = s["entrance"]
    # Start on open ground near the entrance.
    seen = None; tries = 0
    for r in range(9 if s["kind"] in ("hold", "pit") else 0, 26):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                best = None
                if max(abs(dx), abs(dz)) != r: continue
                i, k = x + dx - c.o[0], z + dz - c.o[2]
                if not (1 < i < A.shape[0] - 2 and 1 < k < A.shape[2] - 2): continue
                for j in range(y - YMIN + 4, y - YMIN - 5, -1):
                    if p[i, j, k] and p[i, j + 1, k] and not p[i, j - 1, k] and is_air[A[i, j + 5:, k]].all(): best = (i, j, k); break
                if best and (seen is None or not seen[best]):
                    got = flood(p, cl, t, *best).astype(bool); tries += 1
                    if seen is None or got.sum() > seen.sum(): seen = got
                if seen is not None and (seen.sum() > 8000 or tries > 25): break      # else we stood on a statue or a roof
            if seen is not None and (seen.sum() > 8000 or tries > 25): break
        if seen is not None and (seen.sum() > 8000 or tries > 25): break
    if seen is None: return s["kind"], s["name"], "no start"
    names = np.array([n == "chest" for n, _ in STATES] + [False] * 500)
    ch = np.argwhere(names[A])
    old_world = [a for a in sys.argv[2:] if a != "-v"]
    if old_world:
        w0 = Partial(old_world[0], lambda *_: 0)
        old = names[Canvas(w0, Rng(0), bx[0], bx[1], bx[2], bx[3]).arr]
        dx, dz = c.o[0] - (bx[0] >> 4) * 16, c.o[2] - (bx[1] >> 4) * 16
        ch = np.array([q for q in ch.tolist() if not (0 <= q[0] + dx < old.shape[0] and 0 <= q[2] + dz < old.shape[2] and old[q[0] + dx, q[1], q[2] + dz])] or np.zeros((0, 3), int))
    ch = [q for q in ch.tolist() if bx[0] <= q[0] + c.o[0] <= bx[2] and bx[1] <= q[2] + c.o[2] <= bx[3]]
    ok = lambda q: seen[max(0, q[0] - 3):q[0] + 4, max(0, q[1] - 3):q[1] + 3, max(0, q[2] - 3):q[2] + 4].any()
    hit = [ok(q) for q in ch]
    under = [h for q, h in zip(ch, hit) if q[1] + YMIN < y - 8]
    ys = np.nonzero(seen[16:-16, :, 16:-16].any(axis=(0, 2)))[0]
    return (s["kind"] + ":" + str(s["info"].get("kind", "")), s["name"], f"lowest walkable y {ys.min() + YMIN}", f"chests {sum(hit)}/{len(hit)}", f"underground {sum(under)}/{len(under)}", *([f"unreached {[(q[0] + c.o[0], q[1] + YMIN, q[2] + c.o[2]) for q, h in zip(ch, hit) if not h]}"] if "-v" in sys.argv else []))


if __name__ == "__main__":
    for run in json.load(open(os.path.join(sys.argv[1], "wonders.json")))["runs"]:
        jobs = [(sys.argv[1], s, next(b for b in run["boxes"] if b[0] <= s["entrance"][0] <= b[2] and b[1] <= s["entrance"][2] <= b[3])) for s in run["sites"]]
        with ProcessPoolExecutor(min(5, os.cpu_count() or 1)) as ex:
            for r in ex.map(check, jobs): print(*r, sep="  ")
