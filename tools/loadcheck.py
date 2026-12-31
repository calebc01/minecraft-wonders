"""Developer tool: read a world's changed regions with Minecraft's own code, several at a time.

    python tools/loadcheck.py WORLD [WORLD...]      (only regions that hold something built by the last run)
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from wonders import grow

NEWEST = "26.4.1"                                           # the version whose code does the reading


def regions(world):
    d = next(p for p in (os.path.join(world, "dimensions", "minecraft", "overworld", "region"), os.path.join(world, "region")) if os.path.isdir(p))
    run = json.load(open(os.path.join(world, "wonders.json")))["runs"][-1]
    want = {(x, z) for b in run["boxes"] for x in range(b[0] >> 9, (b[2] >> 9) + 1) for z in range(b[1] >> 9, (b[3] >> 9) + 1)}
    return [f for f in (os.path.abspath(os.path.join(d, f"r.{x}.{z}.mca")) for x, z in sorted(want)) if os.path.exists(f)]


if __name__ == "__main__":
    cmd = grow.command(NEWEST); cp = cmd[cmd.index("-cp") + 1]
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Check.java")
    ok = True
    for w in sys.argv[1:]:
        fs = regions(w); ps = []
        for k in range(4):
            if fs[k::4]: ps.append(subprocess.Popen([cmd[0], "-Xmx2G", "-cp", cp, src, *fs[k::4]], cwd=tempfile.mkdtemp(prefix="wcheck-"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"))
        for p in ps:
            out = [l for l in p.communicate()[0].splitlines() if l.strip() and "WARN" not in l and not l.startswith("chunks ")]
            ok &= any("NO PROBLEMS" in l for l in out)
            print(os.path.basename(w), *out[-12:], sep="\n  ")
    sys.exit(not ok)
