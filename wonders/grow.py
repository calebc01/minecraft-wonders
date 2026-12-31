"""Generates more land by running the installed game's own server mode, so nobody has to fly around first.

The land is exactly what the game would have made: same version, same seed, same code. Nothing is downloaded.
"""
import glob
import gzip
import json
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from . import nbt
from .world import World, WorldError

EULA = "https://aka.ms/MinecraftEULA"
TILE = 16                                     # chunks along a tile: 16 x 16 is the most one forceload command takes
AHEAD = 4                                     # tiles in the works at once
BATCH = 20000                                 # chunks to make before starting the server afresh


def game_dir():
    from .cli import saves_dir
    return os.path.dirname(saves_dir())


def _allowed(lib):
    name = {"win32": "windows", "darwin": "osx"}.get(sys.platform, "linux")
    ok = "rules" not in lib
    for r in lib.get("rules", []):
        if r.get("os", {}).get("name", name) == name and "features" not in r:
            ok = r["action"] == "allow"
    return ok


def find_java(component, major):
    exe = "java.exe" if sys.platform == "win32" else "java"
    roots = [os.path.join(game_dir(), "runtime")]
    if sys.platform == "win32":
        roots += glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Packages", "Microsoft.4297127D64EC6_*", "LocalCache", "Local", "runtime"))
        roots.append(os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Minecraft Launcher", "runtime"))
    for r in roots:
        hit = glob.glob(os.path.join(glob.escape(r), component, "**", "bin", exe), recursive=True)
        if hit: return hit[0]
    own = shutil.which("java")
    if own:
        m = re.search(r'version "(\d+)', subprocess.run([own, "-version"], capture_output=True, text=True).stderr)
        if m and int(m[1]) >= major: return own
    raise WorldError(f"Could not find the game's Java {major}. Start this version of Minecraft once from the launcher, then try again.")


def command(version):
    """The java command line for the server inside the installed client."""
    base = os.path.join(game_dir(), "versions", version, version)
    if not os.path.exists(base + ".jar"):
        raise WorldError(f"This world was last opened in Minecraft {version}, which is not installed. Open the world once in a version you have, then try again.")
    with open(base + ".json", encoding="utf-8") as fh:
        meta = json.load(fh)
    cp = [base + ".jar"]
    for lib in meta["libraries"]:
        art = lib.get("downloads", {}).get("artifact")
        if art and _allowed(lib):
            p = os.path.join(game_dir(), "libraries", *art["path"].split("/"))
            if os.path.exists(p): cp.append(p)
    j = meta["javaVersion"]
    return [find_java(j["component"], j["majorVersion"]), "-Xms1G", "-Xmx6G", "-XX:+ExitOnOutOfMemoryError", "-cp", os.pathsep.join(cp), "net.minecraft.server.Main"]


def tiles_for(w, size, centre):
    """Tiles of the square that still hold ungenerated chunks, nearest first."""
    h = size // 2
    a0, b0, a1, b1 = (centre[0] - h) >> 4, (centre[1] - h) >> 4, (centre[0] + h - 1) >> 4, (centre[1] + h - 1) >> 4
    out = []
    for a in range(a0, a1 + 1, TILE):
        for b in range(b0, b1 + 1, TILE):
            c, d = min(a + TILE - 1, a1), min(b + TILE - 1, b1)
            i0, j0, i1, j1 = a - w.c0[0], b - w.c0[1], c - w.c0[0], d - w.c0[1]
            inside = i0 >= 0 and j0 >= 0 and i1 < w.full.shape[0] and j1 < w.full.shape[1]
            if not (inside and w.full[i0:i1 + 1, j0:j1 + 1].all()): out.append((a, b, c, d))
    mx, mz = centre[0] / 16, centre[1] / 16
    return sorted(out, key=lambda t: max(abs((t[0] + t[2]) / 2 - mx), abs((t[1] + t[3]) / 2 - mz)))


def check(path):
    """Fail early, before anything is copied, if the right game version is not here."""
    command(_version(path))


def _version(path):
    with gzip.open(os.path.join(path, "level.dat")) as fh:
        return nbt.loads(fh.read())["Data"][1]["Version"][1]["Name"][1]


def grow(path, size, log=print):
    """Generate every missing chunk of a size x size block square around spawn. Only call once the EULA is accepted."""
    w = World(path, lambda *_: None)
    w.scan()
    todo = tiles_for(w, size, w.level["spawn"])
    if not todo:
        log(f"The {size:,} x {size:,} blocks around spawn are already generated.")
        return
    version = _version(path)
    area = lambda ts: sum((c - a + 1) * (d - b + 1) for a, b, c, d in ts)
    chunks = area(todo)
    log(f"Generating {chunks:,} chunks of new land with Minecraft {version}. The computer will be busy.")
    batches = [[]]                            # the server's memory fills up as it goes, so each batch gets a fresh one
    for t in todo:
        if area(batches[-1]) >= BATCH: batches.append([])
        batches[-1].append(t)
    t0, before = time.time(), 0
    for ts in batches:
        _batch(path, command(version), ts, before, chunks, t0, log)
        before += area(ts)
    log(f"  New land ready in {time.time() - t0:.0f}s.")


def _batch(path, cmd, todo, before, chunks, t0, log):
    """Make the land of these tiles with one run of the server; *before* of all the *chunks* were made by earlier ones."""
    keep = {}                                 # a server drops the single-player's data from level.dat, so put it back after
    for f in ("level.dat", "level.dat_old"):
        p = os.path.join(path, f)
        if os.path.exists(p):
            with open(p, "rb") as fh: keep[p] = fh.read()
    tmp = tempfile.mkdtemp(prefix="wonders-server-")
    stray = os.path.join(os.path.dirname(path), "usercache.json")        # the server drops one beside the world
    had_stray = os.path.exists(stray)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    props = {"server-ip": "127.0.0.1", "server-port": port, "white-list": "true", "enforce-whitelist": "true", "max-players": 1,
             "view-distance": 3, "simulation-distance": 3, "max-tick-time": -1, "pause-when-empty-seconds": -1,
             "region-file-compression": "deflate", "sync-chunk-writes": "false", "enable-rcon": "false", "enable-query": "false"}
    with open(os.path.join(tmp, "server.properties"), "w") as fh:
        fh.writelines(f"{k}={v}\n" for k, v in props.items())
    with open(os.path.join(tmp, "eula.txt"), "w") as fh:
        fh.write("eula=true\n")
    proc = subprocess.Popen(cmd + ["--nogui", "--universe", os.path.dirname(path), "--world", os.path.basename(path)], cwd=tmp,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    lines, tail = queue.Queue(), []

    def pump():
        for ln in proc.stdout: lines.put(ln.rstrip())
        lines.put(None)
    threading.Thread(target=pump, daemon=True).start()

    def say(c):
        try: proc.stdin.write(c + "\n"); proc.stdin.flush()
        except OSError: pass                  # it died; wait_for reports why

    def wait_for(pat, limit):
        end = time.time() + limit
        while True:
            try: ln = lines.get(timeout=max(.1, end - time.time()))
            except queue.Empty: ln = ""
            if ln is None or time.time() > end:
                raise WorldError("Minecraft stopped while generating land. Its last words:\n  " + "\n  ".join(tail[-12:]))
            if ln:
                tail.append(ln); del tail[:-40]
                if re.search(pat, ln): return ln
    done_ok = False
    try:
        wait_for(r"Done \(", 300)
        say("tick freeze")                    # nothing needs to move while the land is made
        last = time.time(); made = saved = 0
        waiting, nxt, ask = {}, 0, 0
        while waiting or nxt < len(todo):
            while len(waiting) < AHEAD and nxt < len(todo):
                a, b, c, d = todo[nxt]
                say(f"forceload add {a * 16} {b * 16} {c * 16} {d * 16}")
                waiting[nxt] = [((a + i) * 16, (b + j) * 16) for i in range(c - a + 1) for j in range(d - b + 1)
                                if (i in (0, 8, c - a) and j in (0, 8, d - b)) or (i % 5 == 2 and j % 5 == 2)]
                nxt += 1
            ask += 1
            for k, pts in waiting.items():
                say("execute " + " ".join(f"if loaded {x} 0 {z}" for x, z in pts) + f" run say ready-{ask}-{k}.")
            say(f"say asked-{ask}.")
            ready = []
            while True:
                ln = wait_for(rf"(ready-{ask}-\d+|asked-{ask})\.", 600)
                m = re.search(rf"ready-{ask}-(\d+)\.", ln)
                if not m: break
                ready.append(int(m[1]))
            for k in ready:
                a, b, c, d = todo[k]; del waiting[k]
                say(f"forceload remove {a * 16} {b * 16} {c * 16} {d * 16}")
                made += (c - a + 1) * (d - b + 1)
            if not ready: time.sleep(.1)
            if made - saved > 8000:            # keep the backlog of unsaved land, and memory, in check
                saved = made; say("save-all flush"); wait_for(r"Saved the game", 1800)
            if not made: continue
            if time.time() - last > 15:
                last = time.time(); all_ = before + made; left = (last - t0) / all_ * (chunks - all_)
                log(f"  {all_ / chunks:4.0%}  about {left / 60:.0f} min left" if left > 90 else f"  {all_ / chunks:4.0%}  about {left:.0f} s left")
        say("tick unfreeze")
        say("stop")
        log("  Writing it to disk...")
        proc.wait()
        done_ok = proc.returncode == 0
        if not done_ok: raise WorldError("Minecraft did not save the new land cleanly.")
    finally:
        if proc.poll() is None:
            say("stop")
            try: proc.wait(300)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()
        for p, b in keep.items():
            with open(p, "wb") as fh: fh.write(b)
        shutil.rmtree(tmp, ignore_errors=True)
        if not had_stray and os.path.exists(stray): os.remove(stray)
