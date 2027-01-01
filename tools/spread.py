"""How well are the enemies of a finished world spread over the places they hold?   python tools/spread.py WORLD...

For each place: how many there are, how far they stand from the middle of them all on average, how many blocks they cover from side
to side and from top to bottom, and the most that one player could stumble on at once (enemies within 16 blocks of any one of them).
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alive

FOES = set("pillager vindicator evoker witch illusioner ravager breeze piglin piglin_brute hoglin wither_skeleton blaze magma_cube".split())


def foes(W):
    import glob
    from wonders import nbt
    from wonders.region import Region
    d = next(p for p in (W + "/dimensions/minecraft/overworld/entities", W + "/entities") if os.path.isdir(p))
    for f in glob.glob(d + "/*.mca"):
        if os.path.getsize(f) < 8192: continue
        r = Region(f)
        for i in r.indices():
            for e in nbt.loads(r.read(i))["Entities"][1][1]:
                if e["id"][1][10:] in FOES and nbt.get(e, "PersistenceRequired", default=0): yield [float(v) for v in e["Pos"][1][1]]


if __name__ == "__main__":
    for W in sys.argv[1:]:
        P = np.array(list(foes(W)))
        sites = json.load(open(W + "/wonders.json", encoding="utf-8"))["runs"][-1]["sites"]
        print(os.path.basename(W), len(P), "enemies")
        at = np.array([s["entrance"] for s in sites], float)
        owner = np.hypot(P[:, None, 0] - at[None, :, 0], P[:, None, 2] - at[None, :, 2])
        held = [k for k, s in enumerate(sites) if s.get("illagers", 0) > 5 or s.get("creatures")]
        for k in held:
            Q = P[(owner[:, k] < 200) & (owner[:, held].argmin(1) == held.index(k))]
            if not len(Q): continue
            d = np.hypot(*(Q - Q.mean(0))[:, [0, 2]].T)
            pair = np.linalg.norm(Q[:, None] - Q[None], axis=2)
            w = np.ptp(Q, axis=0)
            print(f"  {sites[k]['kind']:9} {sites[k]['name']:24} {len(Q):3}  mean distance {d.mean():5.1f}  covers {w[0]:.0f} x {w[2]:.0f}, {w[1]:.0f} high  most at once {(pair < 16).sum(1).max()}")
