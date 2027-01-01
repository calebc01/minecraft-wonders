"""Command line entry point."""
import argparse
import json
import os
import secrets
import shutil
import sys
import time
from . import __version__
from .gen import aqueduct, roads
from . import grow as land
from . import folk, library
from .loot import Ctx, thin
from .planner import BUILD, GREAT, SPACING, Planner, Site
from .voxel import Rng
from .world import World, WorldError, check_not_open

LABEL = {"city": "City", "ruins": "Fallen city", "hold": "Dwarf-hold", "castle": "Castle", "pit": "Great pit", "nether": "Nether city", "fortress": "Fortress", "pyramid": "Pyramid", "strip": "Strip mine",
         "sky": "Sky city", "tree": "World tree", "small": "Ruin", "hut": "Hermit hut", "cave": "Cave dwelling", "carved": "Mountain city", "bones": "Bones", "lighthouse": "Lighthouse", "eyrie": "Mountain tower", "monument": "Monument", "marvel": "Marvel", "road": "Road"}
RECORD = "wonders.json"


def saves_dir():
    if sys.platform == "win32":
        return os.path.join(os.environ.get("APPDATA", ""), ".minecraft", "saves")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/minecraft/saves")
    return os.path.expanduser("~/.minecraft/saves")


def resolve(name):
    for p in (name, os.path.join(saves_dir(), name)):
        if os.path.exists(os.path.join(p, "level.dat")):
            return os.path.abspath(p)
    have = [d for d in (os.listdir(saves_dir()) if os.path.isdir(saves_dir()) else []) if os.path.exists(os.path.join(saves_dir(), d, "level.dat"))]
    raise WorldError(f"No world called {name!r}. Worlds found: {', '.join(have) or 'none'}")


def rename_level(path, name):
    """Give a copied world its own display name so the two are easy to tell apart."""
    import gzip
    from . import nbt
    f = os.path.join(path, "level.dat")
    with gzip.open(f) as fh:
        root = nbt.loads(fh.read())
    root["Data"][1]["LevelName"] = nbt.s(name)
    with gzip.open(f, "wb") as fh:
        fh.write(nbt.dumps(root))


def run(path, seed=None, spacing=SPACING, radius=None, only=None, protect=10, loot=1.0, spawners=True, people=1.0, dry=False, log=print):
    t0 = time.time()
    seed = secrets.randbits(48) if seed is None else seed
    w = World(path, log)
    log(f"World: {w.level['name']}  (data version {w.dv})")
    n = w.scan(protect)
    log(f"Surveyed {n:,} generated chunks in {time.time() - t0:.1f}s. Wonder seed: {seed}")
    rng = Rng(seed)
    pl = Planner(w, rng, w.level["spawn"], radius)
    rec_path = os.path.join(w.path, RECORD)
    old = []
    if os.path.exists(rec_path):                     # never build on top of an earlier run
        with open(rec_path, encoding="utf-8") as fh:
            old = json.load(fh)["runs"]
        for r in old:
            pl.boxes += [tuple(b) for b in r["boxes"]]
            pl.used |= {s["name"] for s in r["sites"]}
            pl.shown |= {s["info"]["kind"] for s in r["sites"] if s["kind"] == "marvel"}
            pl.great += [(s["entrance"][0], s["entrance"][2]) for s in r["sites"] if s["kind"] in GREAT]
    sites, lanes = pl.plan(spacing, only)
    if not sites:
        raise WorldError("Nothing fits. Add --size 3000 to generate more land first.")
    folk.fates(seed, sites, people)
    out, total, entries = [], {}, []
    for k, s in enumerate(sites):
        if dry:
            log(f"  {LABEL[s.kind]:<15}{s.name:<24} X {s.x:>6}  Z {s.z:>6}")
            continue
        ctx = Ctx(Rng([seed, k + 1], s.wear), w.dv, s, sites, loot, spawners)
        ctx.seed, w.stock, ctx.no = seed, ctx.barrel, len(entries)
        entries.append((s, ctx))
        t = time.time()
        cut = w.cut
        blocks, info = BUILD[s.kind](w, ctx, s)
        if s.kind == "city" and s.aqueduct:
            b2, info["aqueduct"] = aqueduct.build(w, ctx, s, s.style)
            blocks += b2
        if w.cut > cut: info["cut"] = w.cut - cut
        for q, v in ctx.stats.items(): total[q] = total.get(q, 0) + v
        e = s.entrance
        if s.major or s.kind == "marvel":
            log(f"  [{k + 1}/{len(sites)}] {LABEL[s.kind]:<12}{s.name:<24} X {e[0]:>6} Y {e[1]:>4} Z {e[2]:>6}   {blocks:>9,} blocks  {time.time() - t:.0f}s")
        out.append(dict(kind=s.kind, name=s.name, entrance=[int(v) for v in e], blocks=blocks, info=info, **ctx.stats))
    built = []
    for k, q in enumerate(lanes):
        a, b = q["a"], q["b"]
        if dry:
            log(f"  {'Road':<12}{a.name} to {b.name if b else 'the lowlands'}, {len(q['path'])} blocks")
            continue
        mid = q["path"][len(q["path"]) // 2]
        s = Site("road", mid[0], mid[1], None, name="the Old Road", major=False)
        ctx = Ctx(Rng([seed, 9000 + k]), w.dv, s, sites, loot, spawners)
        ctx.seed, w.stock, ctx.no = seed, ctx.barrel, len(entries)
        entries.append((s, ctx))
        blocks, info = roads.build(w, ctx, q)
        for v, n_ in ctx.stats.items(): total[v] = total.get(v, 0) + n_
        log(f"  Road        {a.name} to {b.name if b else 'the lowlands'}, {info['length']} blocks, climbs {info['climb']}, {len(info['bridges'])} bridges")
        built.append(dict(a=a.name, b=b.name if b else None, start=[int(v) for v in q["path"][0]], end=[int(v) for v in q["path"][-1]], blocks=blocks, **info))
    if dry:
        return w, sites, out
    used = {b for r in old for b in r.get("books_used", [])}
    w.stock = None
    thin(w, seed, entries)
    log("Moving people in...")
    lives = folk.populate(w, seed, entries)
    for o, (s, ctx) in zip(out, entries): o.update({q: ctx.stats[q] for q in ("chests", "barrels", "relics", "spawners")}, **getattr(s, "people", {}))
    for q in ("chests", "barrels", "relics", "spawners"): total[q] = sum(ctx.stats[q] for _, ctx in entries)
    books = library.bind(w, seed, entries, sites, used)
    for o, n_, (s, _) in zip(out, books, entries):
        o["books"] = n_
        if getattr(s, "book", None): o["book"] = s.book
        if getattr(s, "cause", None): o["cause"] = s.cause
    total["books"] = sum(books)
    log(f"Saving {len(w.dirty):,} chunks...")
    w.save()
    old.append(dict(version=__version__, seed=seed, boxes=[list(map(int, b)) for b in pl.boxes], sites=out, roads=built, books_used=sorted(used)))
    with open(rec_path, "w", encoding="utf-8") as fh:
        json.dump(dict(runs=old), fh, indent=1)
    log(f"Done in {time.time() - t0:.0f}s: {len(out)} sites, {len(built)} roads, {sum(o['blocks'] for o in out + built):,} blocks, {total['chests']} chests, {total['barrels']} barrels, "
        f"{total['relics']} named relics, {total['books']} books, {total['spawners']} spawners, {lives['villagers']} villagers, {lives['illagers']} illagers, {lives['captives']} captives, {lives['mysteries']} mysteries" + (f", {lives['creatures']} creatures of the Nether." if lives.get('creatures') else "."))
    log(f"Coordinates (spoilers!) are in {rec_path}")
    return w, sites, out


def ask_eula(accepted):
    """The game's server mode needs the player's own agreement; remember it once given."""
    f = os.path.join(os.path.expanduser("~"), ".wonders-eula-accepted")
    if accepted or os.path.exists(f): return
    print(f"Generating land uses Minecraft's built-in server mode, which needs you to accept the Minecraft EULA:\n  {land.EULA}")
    try: yes = input("Type yes if you accept it: ").strip().lower() == "yes"
    except EOFError: yes = False
    if not yes:
        raise WorldError("Not accepted, so no land was generated. Run again without --size to build on the land you already have.")
    with open(f, "w") as fh: fh.write(time.strftime("Accepted %Y-%m-%d\n"))


def main(argv=None):
    p = argparse.ArgumentParser(prog="wonders", description="Fill a Minecraft Java world with ruins, lost cities, castles and deep places.")
    p.add_argument("world", help="world folder, or the name of a world in your saves folder")
    p.add_argument("--in-place", action="store_true", help="modify the world itself (a full backup is made first) instead of a new copy")
    p.add_argument("--name", help='name for the new copy (default: "<world> Wonders")')
    p.add_argument("--seed", type=int, help="repeat a particular result; default is different every time")
    p.add_argument("--size", type=int, help="first generate a square of land this many blocks across, centred on spawn (3000 is a good start)")
    p.add_argument("--accept-eula", action="store_true", help=f"with --size: you accept the Minecraft EULA ({land.EULA}), so do not ask")
    p.add_argument("--spacing", type=int, default=SPACING, help=f"typical blocks between great sites; smaller means more of them (default {SPACING})")
    p.add_argument("--radius", type=int, help="only build within this many blocks of spawn")
    p.add_argument("--only", help="comma separated: " + ",".join(LABEL))
    p.add_argument("--protect-minutes", type=float, default=10, help="leave chunks alone where players spent longer than this (default 10)")
    p.add_argument("--loot", type=float, default=1.0, help="chest abundance multiplier")
    p.add_argument("--people", type=float, default=1.0, help="how often places are lived in, by villagers or illagers; 0 for none")
    p.add_argument("--no-spawners", action="store_true", help="no monster spawners")
    p.add_argument("--plan", action="store_true", help="only show what would be built; changes nothing")
    a = p.parse_args(argv)
    try:
        only = set(a.only.split(",")) if a.only else None
        if only and only - set(LABEL):
            raise WorldError(f"--only accepts {', '.join(LABEL)}")
        if a.spacing < 200:
            raise WorldError("--spacing must be at least 200")
        if a.size and not 500 <= a.size <= 8000:
            raise WorldError("--size must be between 500 and 8000 blocks")
        if a.size and a.plan:
            raise WorldError("--plan changes nothing, so it cannot be combined with --size")
        src = resolve(a.world)
        check_not_open(src)
        kw = dict(seed=a.seed, spacing=a.spacing, radius=a.radius, only=only, protect=a.protect_minutes, loot=a.loot, spawners=not a.no_spawners, people=a.people)
        if a.plan:
            run(src, dry=True, **kw)
            return 0
        if a.size:
            ask_eula(a.accept_eula)
            land.check(src)
        if a.in_place:
            stamp = time.strftime("%Y-%m-%d_%H-%M-%S")
            bdir = os.path.join(os.path.dirname(os.path.dirname(src)), "backups")
            os.makedirs(bdir, exist_ok=True)
            print("Backing up the world first...")
            z = shutil.make_archive(os.path.join(bdir, f"{stamp}_{os.path.basename(src)}_before-wonders"), "zip", os.path.dirname(src), os.path.basename(src))
            print(f"Backup: {z}")
            dst = src
        else:
            name = a.name or f"{os.path.basename(src)} Wonders"
            dst = os.path.join(os.path.dirname(src), name)
            k = 2
            while os.path.exists(dst):
                dst = os.path.join(os.path.dirname(src), f"{name} {k}"); k += 1
            print(f"Copying to a new world: {os.path.basename(dst)}")
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("session.lock", "DistantHorizons.sqlite*"))
            rename_level(dst, os.path.basename(dst))
        try:
            if a.size: land.grow(dst, a.size)
            run(dst, **kw)
        except BaseException:
            if dst != src:
                shutil.rmtree(dst, ignore_errors=True)       # only ever the copy made above
            raise
        return 0
    except WorldError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
