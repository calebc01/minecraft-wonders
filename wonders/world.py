"""Opening a Java Edition save: scanning it, editing block volumes and writing it back safely."""
import glob
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy import ndimage as ndi
from . import nbt
from .blocks import (AIR, B, STATES, Table, by_name, intern_loaded, is_air, is_falling, is_fluid, is_full, is_ground, is_leaf,
                     is_log, is_plant, with_props)
from .region import Region
from .voxel import Vox

YMIN, HEIGHT, NSEC = -64, 384, 24
MIN_DATA_VERSION = 3953           # 1.21
STRONG = ("crafting_table", "furnace", "chest", "ender_chest", "enchanting_table", "hopper", "torch", "smoker",
          "blast_furnace", "anvil", "beacon", "glass", "farmland", "barrel", "lectern", "composter", "loom")
STRONG_SUF = ("_bed", "_door", "_sign", "_banner", "shulker_box", "_glass", "glass_pane", "_wool", "_concrete")
WEAK = ("wall_torch", "ladder", "rail", "scaffolding", "cobblestone_stairs")
WEAK_SUF = ("_planks", "_fence")


class WorldError(Exception):
    pass


def find_region_dir(world):
    """Overworld region folder, for both the classic and the 26.x save layout."""
    for p in ("region", os.path.join("dimensions", "minecraft", "overworld", "region")):
        d = os.path.join(world, p)
        if glob.glob(os.path.join(glob.escape(d), "r.*.mca")):
            return d
    raise WorldError(f"No Overworld region files found in {world!r}. Is this a Java Edition world folder?")


def check_not_open(world):
    """Minecraft locks session.lock while a world is open; refuse to touch it then."""
    p = os.path.join(world, "session.lock")
    if not os.path.exists(p):
        return
    try:
        with open(p, "r+b") as fh:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.lockf(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise WorldError("This world is open in Minecraft. Save and quit to title, then run this again.")


def read_level(world):
    import gzip
    with gzip.open(os.path.join(world, "level.dat")) as fh:
        root = nbt.loads(fh.read())
    data = nbt.get(root, "Data")
    dv = nbt.get(data, "DataVersion", default=0)
    name = nbt.get(data, "LevelName", default=os.path.basename(world))
    seed = nbt.get(data, "WorldGenSettings", "seed", default=0)
    pts = []
    for path in (("spawn", "pos"),):
        p = nbt.get(data, *path)
        if p is not None:
            pts.append((int(p[0]), int(p[2])))
    if nbt.get(data, "SpawnX") is not None:
        pts.append((nbt.get(data, "SpawnX"), nbt.get(data, "SpawnZ")))
    spawn = pts[0] if pts else (0, 0)

    def player(pl):
        pos = nbt.get(pl, "Pos")
        if pos and nbt.get(pl, "Dimension", default="minecraft:overworld") == "minecraft:overworld":
            pts.append((int(pos[1][0]), int(pos[1][2])))
        r = nbt.get(pl, "respawn", "pos")
        if r is not None and nbt.get(pl, "respawn", "dimension", default="minecraft:overworld") == "minecraft:overworld":
            pts.append((int(r[0]), int(r[2])))
        if nbt.get(pl, "SpawnX") is not None:
            pts.append((nbt.get(pl, "SpawnX"), nbt.get(pl, "SpawnZ")))
    if nbt.get(data, "Player"):
        player(nbt.get(data, "Player"))
    for f in glob.glob(os.path.join(glob.escape(world), "playerdata", "*.dat")) + \
            glob.glob(os.path.join(glob.escape(world), "players", "data", "*.dat")):
        try:
            with gzip.open(f) as fh:
                player(nbt.loads(fh.read()))
        except Exception as e:
            raise WorldError(f"Could not read player file {f}: {e}")
    return dict(data_version=dv, name=name if isinstance(name, str) else "World", seed=seed, spawn=spawn, points=pts)


# Newer versions (26.x) renamed a few chunk keys and write property-less block states as bare strings.
def chunk_status(c):
    return nbt.get(c, "status", default=nbt.get(c, "Status"))


def is_full_chunk(c):
    return chunk_status(c) in ("minecraft:full", "full")


def state_of(e):
    """(name, props dict) of a palette entry in either encoding."""
    if isinstance(e, str):
        return e.removeprefix("minecraft:"), {}
    if "" in e:
        return e[""][1].removeprefix("minecraft:"), {}
    name = (e.get("Name") or e["id"])[1].removeprefix("minecraft:")
    pr = e.get("Properties") or e.get("properties")
    return name, {k: v[1] for k, v in pr[1].items()} if pr else {}


def make_palette(states, new):
    if not new:
        return nbt.lst(nbt.COMPOUND, [{"Name": nbt.s(n), **({"Properties": nbt.d({p: nbt.s(v) for p, v in pr})} if pr else {})}
                                      for n, pr in states])
    if not any(pr for _, pr in states):
        return nbt.lst(nbt.STRING, [n for n, _ in states])
    return nbt.lst(nbt.COMPOUND, [{"id": nbt.s(n), "properties": nbt.d({p: nbt.s(v) for p, v in pr})} if pr
                                  else {"": nbt.s(n)} for n, pr in states])


def unpack(longs, bits, n):
    per = 64 // bits
    a = np.asarray(longs).astype(np.uint64)
    sh = (np.arange(per, dtype=np.uint64) * np.uint64(bits))
    return ((a[:, None] >> sh) & np.uint64((1 << bits) - 1)).reshape(-1)[:n]


def pack(vals, bits):
    per = 64 // bits
    n = -(-len(vals) // per)
    v = np.zeros(n * per, np.uint64)
    v[:len(vals)] = vals
    sh = (np.arange(per, dtype=np.uint64) * np.uint64(bits))
    return np.bitwise_or.reduce(v.reshape(n, per) << sh, axis=1)


def _scan_region(path):
    r = Region(path)
    out = []
    for i in r.indices():
        cx, cz = r.rx * 32 + i % 32, r.rz * 32 + i // 32
        try:
            c = nbt.loads(r.read(i))
        except Exception:
            continue
        hm = nbt.get(c, "Heightmaps", default={})
        if not is_full_chunk(c) or "OCEAN_FLOOR" not in hm:
            continue
        if nbt.get(c, "yPos") != YMIN // 16:
            continue
        of = unpack(hm["OCEAN_FLOOR"][1], 9, 256).astype(np.int16).reshape(16, 16) + YMIN - 1
        nl = unpack(hm.get("MOTION_BLOCKING_NO_LEAVES", hm["OCEAN_FLOOR"])[1], 9, 256).astype(np.int16).reshape(16, 16) + YMIN - 1
        q = of.reshape(4, 4, 4, 4)                       # [z4, z, x4, x]
        h4 = q.min(axis=(1, 3)).T
        w4 = ((nl > of) & (nl <= 63)).reshape(4, 4, 4, 4).mean(axis=(1, 3)).T > .5
        st = nbt.get(c, "structures", "starts", default={})
        boxes, mine = [], False
        for name, (_, s) in st.items():
            kids = nbt.get(s, "Children")
            for ch in (kids[1] if kids else []):
                bb = nbt.get(ch, "BB")
                if bb is not None and "mineshaft" not in name:
                    boxes.append((name, *map(int, bb)))
        refs = nbt.get(c, "structures", "References", default={})
        any_ref = any(len(v[1]) for v in refs.values())
        prot = np.zeros(NSEC, bool)
        # A chest still holding its loot table was never opened: the game's own (a dungeon's, say), not a player's.
        chests, sealed = set(), set()
        for e in nbt.get(c, "block_entities", default=(0, []))[1]:
            e = e[1] if isinstance(e, tuple) else e
            if nbt.get(e, "id", default="").split(":")[-1] == "chest":
                (sealed if "LootTable" in e else chests).add((nbt.get(e, "y") - YMIN) // 16)
        biome = None
        for s in nbt.get(c, "sections", default=(0, []))[1]:
            k = nbt.get(s, "Y", default=-99) - YMIN // 16
            if not 0 <= k < NSEC:
                continue
            for e in nbt.get(s, "block_states", "palette", default=(0, []))[1]:
                n = state_of(e)[0]
                if any_ref:
                    # Inside a vanilla structure these blocks are expected; its box is protected anyway.
                    continue
                if n == "chest" and k in sealed and k not in chests: continue
                if n in STRONG or n.endswith(STRONG_SUF) or n in WEAK or n.endswith(WEAK_SUF):
                    prot[k] = True
            if biome is None and k >= (int(np.median(h4)) - YMIN) // 16:
                bp = nbt.get(s, "biomes", "palette")
                if bp:
                    biome = bp[1][0].split(":")[-1]
        out.append((cx, cz, h4, w4, prot, nbt.get(c, "InhabitedTime", default=0), biome or "plains", boxes))
    return out


class World:
    def __init__(self, path, log=print):
        self.path = os.path.abspath(path)
        self.log = log
        if not os.path.exists(os.path.join(self.path, "level.dat")):
            raise WorldError(f"{path!r} has no level.dat, so it is not a Java Edition world folder.")
        check_not_open(self.path)
        self.level = read_level(self.path)
        self.dv = self.level["data_version"]
        if self.dv < MIN_DATA_VERSION:
            raise WorldError("This world was last saved by a version older than 1.21. "
                             "Open it once in Minecraft 1.21 or newer, then try again.")
        self.rdir = find_region_dir(self.path)
        self.regions, self.chunks, self.dirty = {}, {}, set()
        self.mobs = {}                                   # creatures to add: chunk -> [entity tags]
        self.stock = None                                # fills plain barrels: (x, y, z) -> block entity tags

    # -- survey -----------------------------------------------------------
    def scan(self, protect_minutes=10, jobs=None):
        files = [f for f in glob.glob(os.path.join(glob.escape(self.rdir), "r.*.mca")) if os.path.getsize(f) > 8192]
        recs = []
        jobs = jobs or min(12, os.cpu_count() or 1)
        if jobs > 1 and len(files) > 2:
            with ProcessPoolExecutor(jobs) as ex:
                for k, r in enumerate(ex.map(_scan_region, files)):
                    recs += r
        else:
            for f in files:
                recs += _scan_region(f)
        if not recs:
            raise WorldError("No fully generated chunks found. Explore the world a little first.")
        cx = np.array([r[0] for r in recs]); cz = np.array([r[1] for r in recs])
        self.c0 = (int(cx.min()) - 2, int(cz.min()) - 2)
        n = (int(cx.max()) - self.c0[0] + 3, int(cz.max()) - self.c0[1] + 3)
        self.full = np.zeros(n, bool)
        self.cut = 0                                    # blocks that generators wanted inside protected places and did not get
        self.h4 = np.zeros((n[0] * 4, n[1] * 4), np.int16)
        self.w4 = np.zeros((n[0] * 4, n[1] * 4), bool)
        self.prot = np.zeros((*n, NSEC), bool)
        self.biome = {}
        ix, iz = cx - self.c0[0], cz - self.c0[1]
        for a, b, r in zip(ix, iz, recs):
            self.full[a, b] = True
            self.h4[a * 4:a * 4 + 4, b * 4:b * 4 + 4] = r[2]
            self.w4[a * 4:a * 4 + 4, b * 4:b * 4 + 4] = r[3]
            self.prot[a, b] |= r[4]
            if r[5] > protect_minutes * 1200:
                self.prot[a, b] = True
            self.biome[(int(a), int(b))] = r[6]
        nb = 0
        # Player-made and long-inhabited areas get a one-chunk halo; vanilla structures their own boxes.
        self.prot = ndi.binary_dilation(self.prot, np.ones((3, 3, 3), bool))
        for px, pz in self.level["points"]:
            a, b = (px >> 4) - self.c0[0], (pz >> 4) - self.c0[1]
            if -4 < a < n[0] + 4 and -4 < b < n[1] + 4:
                self.prot[max(0, a - 3):max(0, a + 4), max(0, b - 3):max(0, b + 4)] = True
        for r in recs:
            for _, x0, y0, z0, x1, y1, z1 in r[7]:
                nb += 1
                a0, b0 = max(0, (x0 - 4 >> 4) - self.c0[0]), max(0, (z0 - 4 >> 4) - self.c0[1])
                a1, b1 = (x1 + 4 >> 4) - self.c0[0], (z1 + 4 >> 4) - self.c0[1]
                k0, k1 = max(0, (y0 - 6 - YMIN) >> 4), max(0, (y1 + 6 - YMIN) >> 4)
                if a1 >= 0 and b1 >= 0:
                    self.prot[a0:a1 + 1, b0:b1 + 1, k0:k1 + 1] = True
        return len(recs)

    # -- chunks -----------------------------------------------------------
    def chunk(self, cx, cz):
        k = (cx, cz)
        if k not in self.chunks:
            rk = (cx >> 5, cz >> 5)
            if rk not in self.regions:
                p = os.path.join(self.rdir, f"r.{rk[0]}.{rk[1]}.mca")
                self.regions[rk] = Region(p) if os.path.exists(p) else None
            r = self.regions[rk]
            raw = r.read((cx & 31) + (cz & 31) * 32) if r else None
            c = nbt.loads(raw) if raw else None
            if c is None or not is_full_chunk(c):
                raise WorldError(f"chunk {cx},{cz} is not generated")
            self.chunks[k] = c
        return self.chunks[k]

    def _save_mobs(self):
        """Creatures live in files of their own, beside the chunks."""
        ents, pois, i = {}, {}, lambda k: (k[0] & 31) + (k[1] & 31) * 32
        for k, mobs in self.mobs.items():
            rk = (k[0] >> 5, k[1] >> 5)
            if rk not in ents: ents[rk] = Region(os.path.join(_side(self.rdir, "entities"), f"r.{rk[0]}.{rk[1]}.mca"))
            raw = ents[rk].read(i(k))
            c = nbt.loads(raw) if raw else {"DataVersion": nbt.i(self.dv), "Position": (nbt.INTS, np.array(k, ">i4"))}
            c["Entities"] = nbt.lst(nbt.COMPOUND, nbt.get(c, "Entities", default=(0, []))[1] + mobs)
            ents[rk].write(i(k), nbt.dumps(c))
        # Have the game look for beds, bells and workplaces afresh wherever it kept a list from before.
        for k in {(a + dx, b + dz) for a, b in self.mobs for dx in range(-4, 5) for dz in range(-4, 5)} & self.dirty:
            rk = (k[0] >> 5, k[1] >> 5)
            p = os.path.join(os.path.dirname(self.rdir), "poi", f"r.{rk[0]}.{rk[1]}.mca")
            if rk not in pois: pois[rk] = Region(p) if os.path.exists(p) else None
            raw = pois[rk].read(i(k)) if pois[rk] else None
            if not raw: continue
            c = nbt.loads(raw)
            for s in nbt.get(c, "Sections", default={}).values(): s[1]["Valid"] = nbt.b(0)
            pois[rk].write(i(k), nbt.dumps(c))
        for r in [*ents.values(), *filter(None, pois.values())]: r.save()
        self.mobs = {}

    def save(self):
        """Write every modified chunk. Each region file is replaced atomically."""
        check_not_open(self.path)
        for (cx, cz) in self.dirty:
            self.regions[(cx >> 5, cz >> 5)].write((cx & 31) + (cz & 31) * 32, nbt.dumps(self.chunks[(cx, cz)]))
        for r in self.regions.values():
            if r:
                r.save()
        self._save_mobs()
        n = len(self.dirty)
        self.dirty.clear()
        self.regions.clear()
        self.chunks.clear()
        return n


def _side(rdir, name):
    d = os.path.join(os.path.dirname(rdir), name)
    os.makedirs(d, exist_ok=True)
    return d


BE_ID = {"chest": "chest", "trapped_chest": "trapped_chest", "barrel": "barrel", "spawner": "mob_spawner",
         "lectern": "lectern", "furnace": "furnace", "blast_furnace": "blast_furnace", "smoker": "smoker",
         "brewing_stand": "brewing_stand", "enchanting_table": "enchanting_table", "decorated_pot": "decorated_pot",
         "suspicious_gravel": "brushable_block", "suspicious_sand": "brushable_block", "campfire": "campfire",
         "soul_campfire": "campfire", "bell": "bell", "hopper": "hopper", "dispenser": "dispenser",
         "chiseled_bookshelf": "chiseled_bookshelf", "conduit": "conduit", "beehive": "beehive", "bee_nest": "beehive", "ender_chest": "ender_chest"}


def be_id(name):
    if name.endswith(("_skull", "_head")):
        return "skull"
    if name.endswith("_banner"):
        return "banner"
    if name.endswith("_bed"):
        return "bed"
    if name.endswith("_sign"):
        return "sign"
    return BE_ID.get(name)


_has_be = Table(lambda i: be_id(STATES[i][0]) is not None)
_is_wall = by_name(".*_wall")
_is_fence = by_name(".*_fence")
_is_pane = by_name(".*glass_pane|iron_bars|copper_bars")
_is_conn = Table(lambda i: bool(_is_wall.fn(i) or _is_fence.fn(i) or _is_pane.fn(i)))
_is_stairs = by_name(".*_stairs")
_is_gate = by_name(".*_fence_gate")
_is_torchlike = by_name("torch|wall_torch|redstone_wire|lantern|rail|lever")
_DIRS = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}
_NEEDS_TICK = ("water", "lava")


class Canvas(Vox):
    """An editable window onto the world, always whole chunks."""

    def __init__(self, world, rng, x0, z0, x1, z1):
        cx0, cz0, cx1, cz1 = x0 >> 4, z0 >> 4, x1 >> 4, z1 >> 4
        self.w, self.cr = world, (cx0, cz0, cx1, cz1)
        a = np.full(((cx1 - cx0 + 1) * 16, HEIGHT, (cz1 - cz0 + 1) * 16), AIR, np.uint16)
        for cx in range(cx0, cx1 + 1):
            for cz in range(cz0, cz1 + 1):
                c = world.chunk(cx, cz)
                for s in nbt.get(c, "sections")[1]:
                    k = nbt.get(s, "Y") - YMIN // 16
                    if not 0 <= k < NSEC or "block_states" not in s:
                        continue
                    pal = nbt.get(s, "block_states", "palette")[1]
                    ids = np.array([intern_loaded(n, pr) for n, pr in map(state_of, pal)], np.uint16)
                    if len(ids) == 1:
                        cube = ids[0]
                    else:
                        bits = max(4, (len(ids) - 1).bit_length())
                        cube = ids[unpack(nbt.get(s, "block_states", "data"), bits, 4096)].reshape(16, 16, 16).transpose(2, 0, 1)
                    x, z = (cx - cx0) * 16, (cz - cz0) * 16
                    a[x:x + 16, k * 16:k * 16 + 16, z:z + 16] = cube
        super().__init__(rng, cx0 * 16, YMIN, cz0 * 16, cx1 * 16 + 15, YMIN + HEIGHT - 1, cz1 * 16 + 15, a)
        self.orig = a.copy()

    def ground(self):
        """Top y of natural terrain per column (ignores plants, trees and water)."""
        g = is_ground[self.orig]
        return (HEIGHT - 1 - np.argmax(g[:, ::-1], axis=1)).astype(np.int32) + YMIN

    def clear_plants(self, mask, ground):
        """Remove trees and plants above ground inside the 2D mask, plus leaves this orphans nearby."""
        ylo = max(0, int(ground[mask].min()) - YMIN) if mask.any() else 0
        a = self.arr[:, ylo:]
        above = (np.arange(ylo, HEIGHT)[None, :, None] + YMIN) > ground[:, None, :]
        log, leaf = is_log[a] & above, is_leaf[a] & above
        green = log | leaf | (is_plant[a] & above)
        m3 = mask[:, None, :]
        cut = green & m3
        near = ndi.binary_dilation(mask, iterations=9) & ~mask
        kept = ndi.binary_dilation((log & ~m3).any(axis=1), iterations=4)
        cut |= leaf & (near & ~kept)[:, None, :]
        a[cut] = AIR

    # -- committing ---------------------------------------------------------
    def _seal(self):
        """Stop natural water, lava and gravel from pouring into freshly carved space."""
        a, o = self.arr, self.orig
        new = a != o
        hole = new & is_air[a]
        near = np.zeros_like(hole)
        near[1:] |= hole[:-1]; near[:-1] |= hole[1:]
        near[:, :, 1:] |= hole[:, :, :-1]; near[:, :, :-1] |= hole[:, :, 1:]
        near[:, 1:] |= hole[:, :-1]                           # fluid sitting on top of a hole
        deep = np.broadcast_to((np.arange(HEIGHT)[None, :, None] + YMIN) < 4, a.shape)
        m = near & ~new & is_fluid[a]
        a[m & deep] = B("deepslate"); a[m & ~deep] = B("stone")
        m = np.zeros_like(hole)
        m[:, 1:] = hole[:, :-1]
        m &= ~new & is_falling[a]
        for i in np.unique(a[m]).tolist():
            n = STATES[i][0]
            to = "red_sandstone" if n == "red_sand" else "sandstone" if "sand" in n else "stone"
            a[m & (a == i)] = B(to)
        # Plants whose footing was changed.
        for _ in range(3):
            m = np.zeros_like(hole)
            m[:, 1:] = (a != o)[:, :-1]
            m &= (a == o) & (is_plant[a] | _is_torchlike[a])
            if not m.any():
                break
            a[m] = AIR

    def _connect(self):
        """Give fences, walls, panes and stairs the connection states the game would have."""
        a = self.arr
        new = a != self.orig
        near = ndi.binary_dilation(new)
        P = np.argwhere(near & _is_conn[a])
        if len(P):
            pad = np.pad(a, 1, constant_values=AIR)
            Q = P + 1
            me = a[tuple(P.T)]
            kinds = [_is_wall, _is_fence, _is_pane]
            conn = {}
            for d, (dx, dy, dz) in _DIRS.items():
                nb = pad[Q[:, 0] + dx, Q[:, 1], Q[:, 2] + dz]
                ok = is_full[nb].copy()
                ok &= ~(is_leaf[nb])
                for t in kinds:
                    same = t[me] & t[nb]
                    ok |= same
                wp = (_is_wall[me] & _is_pane[nb]) | (_is_pane[me] & _is_wall[nb])
                ok |= wp | (_is_gate[nb] & ~_is_pane[me])
                conn[d] = ok
            up_id = pad[Q[:, 0], Q[:, 1] + 1, Q[:, 2]]
            key = {tuple(p): k for k, p in enumerate(P.tolist())}
            order = np.argsort(-P[:, 1])
            above_full = is_full[up_id] | by_solid_top[up_id]
            w_up = np.zeros(len(P), bool)
            for k in order.tolist():
                i = int(me[k])
                x, y, z = P[k]
                c = {d: bool(conn[d][k]) for d in _DIRS}
                if _is_wall[i]:
                    ab = key.get((x, y + 1, z))
                    aw = ab is not None and _is_wall[int(me[ab])]
                    props = {}
                    for d in _DIRS:
                        tall = above_full[k] or (aw and conn[d][ab])
                        props[d] = ("tall" if tall else "low") if c[d] else "none"
                    ns, ew = c["north"] and c["south"], c["east"] and c["west"]
                    n = sum(c.values())
                    straight = (n == 2 and (ns or ew)) or n == 4
                    up = not straight or (aw and w_up[ab]) or (not aw and not above_full[k] and up_id[k] != AIR)
                    w_up[k] = up
                    a[x, y, z] = with_props(i, up="true" if up else "false", **props)
                else:
                    a[x, y, z] = with_props(i, **{d: "true" if c[d] else "false" for d in _DIRS})
        S = np.argwhere(new & _is_stairs[a])
        st = {tuple(p): dict(STATES[int(a[tuple(p)])][1]) for p in S.tolist()}
        CCW = {"north": "west", "west": "south", "south": "east", "east": "north"}
        upd = {}
        for (x, y, z), p in st.items():
            f, h = p["facing"], p["half"]
            dx, _, dz = _DIRS[f]

            def nb(sx, sz):
                q = st.get((x + sx, y, z + sz))
                return q if q and q["half"] == h else None

            def can(face):
                ex, _, ez = _DIRS[face]
                q = nb(ex, ez)
                return not q or q["facing"] != f
            shape = "straight"
            q = nb(dx, dz)
            opp = {"north": "south", "south": "north", "east": "west", "west": "east"}
            if q and (q["facing"] in "north south") != (f in "north south") and can(opp[q["facing"]]):
                shape = "outer_left" if q["facing"] == CCW[f] else "outer_right"
            else:
                q = nb(-dx, -dz)
                if q and (q["facing"] in "north south") != (f in "north south") and can(q["facing"]):
                    shape = "inner_left" if q["facing"] == CCW[f] else "inner_right"
            if shape != p["shape"]:
                upd[(x, y, z)] = shape
        for k, shape in upd.items():
            a[k] = with_props(int(a[k]), shape=shape)

    def commit(self):
        """Merge this window's edits into the world's chunks (in memory). Returns blocks changed."""
        self.arr[self.arr == 0] = AIR
        self._seal()
        self._connect()
        a, o = self.arr, self.orig
        # Hard guarantee: whatever a generator did, protected sections stay exactly as they were.
        w = self.w
        for cx in range(self.cr[0], self.cr[2] + 1):
            for cz in range(self.cr[1], self.cr[3] + 1):
                x, z = (cx - self.cr[0]) * 16, (cz - self.cr[1]) * 16
                for k in np.nonzero(w.prot[cx - w.c0[0], cz - w.c0[1]])[0].tolist():
                    sl = np.s_[x:x + 16, k * 16:k * 16 + 16, z:z + 16]
                    w.cut += int((a[sl] != o[sl]).sum())
                    a[sl] = o[sl]
        diff = a != o
        cx0, cz0, cx1, cz1 = self.cr
        by_chunk = {}
        for (x, y, z), v in self.be.items():
            if not diff[x - self.o[0], y - YMIN, z - self.o[2]] or not _has_be[self.get(x, y, z)]:
                continue
            by_chunk.setdefault((x >> 4, z >> 4), {})[(x, y, z)] = v
        ticks = {}
        for (x, y, z), v in self.ticks.items():
            if STATES[self.get(x, y, z)][0] == v:
                ticks.setdefault((x >> 4, z >> 4), []).append((x, y, z, v))
        for cx in range(cx0, cx1 + 1):
            for cz in range(cz0, cz1 + 1):
                x, z = (cx - cx0) * 16, (cz - cz0) * 16
                d = diff[x:x + 16, :, z:z + 16]
                if not d.any() and (cx, cz) not in by_chunk:
                    continue
                self._commit_chunk(cx, cz, a[x:x + 16, :, z:z + 16], d, by_chunk.get((cx, cz), {}),
                                   ticks.get((cx, cz), []))
        self.orig = a.copy()
        self.be, self.ticks = {}, {}
        return int(diff.sum())

    def _commit_chunk(self, cx, cz, a, d, bes, ticks):
        w = self.w
        c = w.chunk(cx, cz)
        secs = nbt.get(c, "sections")[1]
        by_y = {nbt.get(s, "Y"): s for s in secs}
        for k in np.nonzero(d.reshape(16, NSEC, 16, 16).any(axis=(0, 2, 3)))[0].tolist():
            cube = a[:, k * 16:k * 16 + 16].transpose(1, 2, 0).reshape(-1)
            u, inv = np.unique(cube, return_inverse=True)
            pal = []
            for i in u.tolist():
                name, props = STATES[i]
                if name == "iron_chain" and w.dv < 4554:
                    name = "chain"
                pal.append((name if ":" in name else "minecraft:" + name, props))
            bs = {"palette": make_palette(pal, "status" in c)}
            if len(u) > 1:
                bs["data"] = (nbt.LONGS, pack(inv.astype(np.uint64), max(4, (len(u) - 1).bit_length())))
            by_y[k + YMIN // 16]["block_states"] = nbt.d(bs)
        # The game rebuilds lighting and heightmaps for any chunk that arrives without them.
        for s in secs:
            s.pop("BlockLight", None); s.pop("SkyLight", None)
        nbt.get(c, "sections")[1][:] = [s for s in secs if "block_states" in s]
        c["isLightOn"] = nbt.b(0)
        c["Heightmaps"] = nbt.d({})
        ox, oz = cx * 16, cz * 16

        def touched(e):
            x, y, z = e["x"][1] - ox, e["y"][1] - YMIN, e["z"][1] - oz
            return 0 <= x < 16 and 0 <= z < 16 and 0 <= y < HEIGHT and (d[x, y, z] or (x + ox, y + YMIN, z + oz) in bes)
        old = [e for e in (nbt.get(c, "block_entities", default=(0, []))[1]) if not touched(e)]
        for x, y, z in np.argwhere(d & _has_be[a]).tolist():
            p = (x + ox, y + YMIN, z + oz)
            if "status" in c and STATES[int(a[x, y, z])][0].endswith("_bed"): continue      # 26.x beds are plain blocks
            e = {"id": nbt.s("minecraft:" + be_id(STATES[int(a[x, y, z])][0])), "x": nbt.i(p[0]), "y": nbt.i(p[1]),
                 "z": nbt.i(p[2]), "keepPacked": nbt.b(0)}
            if p not in bes and w.stock and STATES[int(a[x, y, z])][0] == "barrel":
                e.update(w.stock(*p))
            e.update(bes.get(p) or {})
            old.append(e)
        c["block_entities"] = nbt.lst(nbt.COMPOUND, old)
        for key in ("block_ticks", "fluid_ticks"):
            t = nbt.get(c, key, default=(0, []))[1]
            keep = [e for e in t if not touched(e)]
            keep += [{"i": nbt.s("minecraft:" + f), "x": nbt.i(x), "y": nbt.i(y), "z": nbt.i(z), "t": nbt.i(5),
                      "p": nbt.i(0)} for x, y, z, f in ticks if (f in ("water", "lava")) == (key == "fluid_ticks")]
            c[key] = nbt.lst(nbt.COMPOUND, keep)
        w.dirty.add((cx, cz))


by_solid_top = Table(lambda i: STATES[i][0].endswith(("_slab", "_stairs")) and ("type", "top") not in STATES[i][1])
