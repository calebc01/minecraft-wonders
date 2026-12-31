"""Developer tool: run part of a SCRATCH world in the real engine, then report what changed and whether lights flash.

    python tools/engine.py WORLD [TICKS] [WORD...]     (WORD: only sites whose name or kind contains it)
It writes to the world it is given, so never point it at one you play.
"""
import collections, json, os, queue, re, shutil, socket, subprocess, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from wonders import grow
from wonders.blocks import STATES
from wonders.voxel import Rng
from wonders.world import World, Canvas


def blocks(world, boxes):
    w = World(world, lambda *_: 0)
    return [(lambda c: (c.arr.copy(), c.o))(Canvas(w, Rng(0), *b)) for b in boxes]


def contents(world, boxes):
    """What is in every chest, barrel, lectern and spawner of the boxes."""
    w, out = World(world, lambda *_: 0), {}
    for b in boxes:
        for cx in range(b[0] >> 4, (b[2] >> 4) + 1):
            for cz in range(b[1] >> 4, (b[3] >> 4) + 1):
                for e in w.chunk(cx, cz)["block_entities"][1][1]:
                    k = {n: repr(e[n]) for n in ("LootTable", "Items", "Book", "SpawnData") if n in e}
                    if k: out[e["id"][1], e["x"][1], e["y"][1], e["z"][1]] = k
    return out


if __name__ == "__main__":
    W = os.path.abspath(sys.argv[1]); ticks = int(sys.argv[2]) if len(sys.argv) > 2 else 2400; words = sys.argv[3:]
    if "scratch" not in W.lower() and "temp" not in W.lower(): sys.exit("Only for scratch copies.")
    run = json.load(open(os.path.join(W, "wonders.json")))["runs"][-1]
    sites = [s for s in run["sites"] if not words or any(q in s["name"] + s["kind"] + str(s["info"].get("kind")) for q in words)]
    boxes = [next(b for b in run["boxes"] if b[0] <= s["entrance"][0] <= b[2] and b[1] <= s["entrance"][2] <= b[3]) for s in sites]
    before, held = blocks(W, boxes), contents(W, boxes)
    lamps = [(s["name"], [tuple(int(v) for v in np.array(q) + o) for q in np.argwhere(np.isin(a, [i for i, (n, p) in enumerate(STATES) if n in ("redstone_lamp", "waxed_copper_bulb")]))][:6]) for s, (a, o) in zip(sites, before)]
    tmp = tempfile.mkdtemp(prefix="wengine-")
    with socket.socket() as q: q.bind(("127.0.0.1", 0)); port = q.getsockname()[1]
    open(tmp + "/server.properties", "w").write(f"server-ip=127.0.0.1\nserver-port={port}\nwhite-list=true\nmax-tick-time=-1\npause-when-empty-seconds=-1\nview-distance=3\nsimulation-distance=4\nregion-file-compression=deflate\n")
    open(tmp + "/eula.txt", "w").write("eula=true\n")                 # the user of this tool has accepted it already; see grow.py
    p = subprocess.Popen(grow.command(grow._version(W)) + ["--nogui", "--universe", os.path.dirname(W), "--world", os.path.basename(W)], cwd=tmp, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    L, log = queue.Queue(), []
    threading.Thread(target=lambda: [L.put(l) for l in p.stdout], daemon=True).start()

    def say(x): p.stdin.write(x + "\n"); p.stdin.flush()

    def until(pat, t=150):
        end, got = time.time() + t, []
        while time.time() < end:
            try: l = L.get(timeout=1)
            except queue.Empty: continue
            got.append(l); log.append(l)
            if re.search(pat, l): return got
        p.kill(); raise SystemExit("timeout waiting for " + pat + "".join(got[-15:]))
    try:
        until(r"Done \(")
        for b in boxes:
            for x in range(b[0] >> 4, (b[2] >> 4) + 1, 8): say(f"forceload add {x * 16} {b[1]} {min(x * 16 + 127, b[2])} {b[3]}")
        say("say loaded."); until("loaded\\."); time.sleep(5)

        def flashing():
            seen = collections.defaultdict(set)
            for _ in range(24):
                for name, qs in lamps:
                    for q in qs: (say(f"execute if block {q[0]} {q[1]} {q[2]} redstone_lamp[lit=true] run say LIT {q[0]} {q[1]} {q[2]}"), say(f"execute if block {q[0]} {q[1]} {q[2]} redstone_lamp[lit=false] run say DARK {q[0]} {q[1]} {q[2]}"))
                time.sleep(.13)
            say("say sampled.")
            for l in until("sampled\\."):
                m = re.search(r"(LIT|DARK) (-?\d+ -?\d+ -?\d+)", l)
                if m: seen[m[2]].add(m[1])
            return {n: f"{sum(len(seen[' '.join(map(str, q))]) == 2 for q in qs)}/{len(qs)}" for n, qs in lamps if any(' '.join(map(str, q)) in seen for q in qs)}
        print("flashing at first:", flashing())
        say(f"tick sprint {ticks}"); until(r"[Ss]print completed", 280)
        print("flashing after", ticks, "ticks:", flashing())
        say("stop"); p.wait(120)
    finally:
        if p.poll() is None: p.kill()
    shutil.rmtree(tmp, ignore_errors=True)
    for l in log:
        if re.search(r"ERROR|Exception", l): print("  LOG", l.strip()[:200])
    for s, (a, o), (b, _) in zip(sites, before, blocks(W, boxes)):
        d = collections.Counter((STATES[i][0] if i < len(STATES) else "?", STATES[k][0] if k < len(STATES) else "?") for i, k in zip(a[a != b].tolist(), b[a != b].tolist()))
        d = {f"{i}>{k}": n for (i, k), n in d.most_common(40) if i != k and not {i, k} & {"grass_block"}}
        print(s["name"], dict(list(d.items())[:9]))
    now = contents(W, boxes); lost = [k for k in held if k not in now]; other = [k for k in held if k in now and any(n not in now[k] for n in held[k] if n != "SpawnData")]
    print(f"containers, books and spawners: {len(held)} before, {len(lost)} missing after, {len(other)} emptied", lost[:5], other[:5])
