"""Developer tool: what stands out on the horizon?   python tools/skyline.py WORLD UNBUILT_LAND

Lists every separate built thing that rises 30 blocks or more above the land round it, by the kind of place it belongs to.
"""
import collections, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def look(job):
    import wonders.world as W
    W.check_not_open = lambda *_: None                                        # it only reads, and its workers would lock each other out
    from wonders.blocks import is_air, is_leaf, is_plant
    from wonders.voxel import Rng
    path, land, name, kind, b = job
    try: c, o = (W.Canvas(W.World(p, lambda *_: 0), Rng(0), b[0], b[1], b[2], b[3]) for p in (path, land))
    except W.WorldError: return name, kind, []
    made = ~(is_air[c.arr] | is_leaf[c.arr] | is_plant[c.arr]) & (c.arr != o.arr)
    top = np.where(made.any(1), made.shape[1] - 1 - np.argmax(made[:, ::-1], 1) + W.YMIN, -999)
    up = top - ndi.maximum_filter(o.ground(), 25)                            # above the highest land within 12 blocks, so that a hillside does not count
    lab, n = ndi.label(ndi.binary_closing(up >= 30, iterations=1))
    out = [(int(up[lab == k].max()), int(top[lab == k].max()), int((lab == k).sum())) for k in range(1, n + 1) if (lab == k).sum() >= 6]
    return name, kind, sorted(out, reverse=True)


if __name__ == "__main__":
    W_, land = sys.argv[1:3]
    J = json.load(open(W_ + "/wonders.json", encoding="utf-8"))["runs"][-1]; jobs = []
    for s in J["sites"]:
        e = s["entrance"]; bx = [q for q in J["boxes"] if q[0] <= e[0] <= q[2] and q[1] <= e[2] <= q[3]]
        if bx: jobs.append((W_, land, s["name"], s["kind"], min(bx, key=lambda q: abs(q[0] + q[2] - 2 * e[0]) + abs(q[1] + q[3] - 2 * e[2]))))
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(look, jobs))
    by = collections.defaultdict(list)
    for n, k, t in R: by[k].append((n, t))
    print(os.path.basename(W_), sum(len(t) for _, _, t in R), "things over 30 high,", sum(h >= 45 for _, _, t in R for h, *_ in t), "over 45,", sum(h >= 60 for _, _, t in R for h, *_ in t), "over 60")
    for k, v in sorted(by.items(), key=lambda kv: -sum(len(t) for _, t in kv[1])):
        if any(t for _, t in v): print(f"  {k:11}{len(v):3} places", "; ".join(f"{n}: {' '.join(str(h) for h, *_ in t[:14])}" for n, t in v if t)[:330])
