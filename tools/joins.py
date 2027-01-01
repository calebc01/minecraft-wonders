"""Developer tool: photograph how roads meet the places they lead to.   python tools/joins.py OUT.jpg HOW_MANY UNBUILT_LAND WORLD...   (wild trees hidden)"""
import json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
W, H = 620, 400


def shot(a):
    import render
    land, path, out, n, (x, z, y), (ex, ey, ez), label = a
    far = math.hypot(ex - x, ez - z)
    if far > 46: ex, ez, ey = x + (ex - x) * 46 / far, z + (ez - z) * 46 / far, y + (ey - y) * .8          # a city's entrance is its middle; look at the gate
    mx, my, mz = (x + ex) / 2, (y + ey) / 2, (z + ez) / 2
    L = max(18, math.hypot(ex - x, ez - z)); r = None
    for m in (80, 50, 30):
        try: r = render.Scene(path, int(mx - m), int(mz - m), int(mx + m), int(mz + m)); break
        except Exception: pass
    if r is None: return None
    r.a[render.is_leaf[r.a]] = render.intern("air")
    try:
        q = render.Scene(land, int(mx - m), int(mz - m), int(mx + m), int(mz + m))
        from wonders.blocks import STATES, is_log, is_plant
        wild = np.array([any(k in t[0] for k in ("log", "bamboo", "vine", "leaf_litter", "mushroom_block", "mushroom_stem", "wood")) for t in STATES])
        r.a[(r.a == q.a) & wild[r.a]] = render.intern("air")
    except Exception as e: print("trees stay:", e)
    o, A = r.o, r.a; solid = A != render.intern("air")
    def clear(p, q):
        v = np.linspace(0, 1, 60)[:54, None]; k = np.floor(np.array(p) * (1 - v) + np.array(q) * v - np.array(o)).astype(int)
        ok = ((k >= 0) & (k < np.array(A.shape))).all(1)
        return float(1 - solid[tuple(k[ok].T)].mean()) if ok.any() else 0
    best = None
    u = math.atan2(z - ez, x - ex)
    for d in (55, -55, 80, -80, 30, -30, 105, -105):
        for h in (.45, .7, 1.0):
            t = u + math.radians(d); R = L * .55 + 11
            p = mx + R * math.cos(t), my + R * h + 4, mz + R * math.sin(t)
            s = sum(clear(p, q) for q in ((x, y + 2, z), (mx, my + 3, mz), (ex, ey + 2, ez))) - .25 * h
            if best is None or s > best[0]: best = s, p
    f = f"{out}.{n}.png"
    r.shot(f, best[1], (mx, my + 1, mz), W=W, H=H)
    return f, label


if __name__ == "__main__":
    from PIL import Image, ImageDraw, ImageFont
    out, many, worlds = sys.argv[1], int(sys.argv[2]), sys.argv[4:]
    got = {}
    for w in worlds:
        J = json.load(open(w + "/wonders.json", encoding="utf-8"))["runs"][-1]; by = {s["name"]: s for s in J["sites"]}
        for q in J["roads"]:
            for k, n in (("start", q["a"]), ("end", q["b"])):
                a = next((a for a in q["arrivals"] if a["to"] == n), None)
                if n not in by or not a: continue
                s = by[n]; what = [f"{abs(a.get('climb', 0))} {'up' if a.get('climb', 0) > 0 else 'down'}"] * bool(a.get("climb")) + [f"{a.get('bridge')}-block bridge"] * bool(a.get("bridge")) + ["drawbridge"] * ("drawbridge" in a)
                who = "villagers" if s.get("villagers") else "raiders" if s.get("illagers") else "creatures" if s.get("creatures") else "abandoned"
                got.setdefault(s["kind"], []).append((len(what) + bool(a.get("bridge")) + abs(a.get("climb", 0)) / 9, w, q[k], s["entrance"], f"{n} ({s['kind']}, {who}): " + (", ".join(what) or "level")))
    pick = []
    for v in got.values(): v.sort(key=lambda t: -t[0])
    while len(pick) < many and any(got.values()):
        for k in list(got):
            if got[k] and len(pick) < many: pick.append(got[k].pop(0 if len(pick) % 3 else len(got[k]) // 2))           # some of the grandest, some ordinary ones
    with ProcessPoolExecutor(6) as ex: R = [r for r in ex.map(shot, [(sys.argv[3], w, out, i, a, b, t) for i, (_, w, a, b, t) in enumerate(pick)]) if r]
    cols = 3; sheet = Image.new("RGB", (cols * W, -(-len(R) // cols) * (H + 26)), "white"); d = ImageDraw.Draw(sheet)
    try: font = ImageFont.truetype("arial.ttf", 16)
    except OSError: font = None
    for i, (f, t) in enumerate(R):
        x, y = i % cols * W, i // cols * (H + 26); sheet.paste(Image.open(f), (x, y + 26)); d.text((x + 6, y + 4), f"{i + 1}. {t}", fill="black", font=font); os.remove(f)
    sheet.save(out, quality=88); print(len(R), sheet.size)
