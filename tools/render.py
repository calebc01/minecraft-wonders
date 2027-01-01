"""Developer tool: ray-traced pictures of any spot in a world, using textures from your own game jar.

    python tools/render.py WORLD out.png --eye X Y Z --look X Y Z [--range 120] [--lamp 1]
Needs numba and Pillow in addition to the main requirements.
"""
import argparse, glob, io, math, os, re, sys, zipfile
import numpy as np
from numba import njit, prange
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from wonders import nbt
from wonders.blocks import STATES, is_air, is_full, is_plant, intern, is_leaf
from wonders.world import World, Canvas, YMIN, chunk_status, is_full_chunk
from wonders.voxel import Rng

GLOW = {"lava": 15, "sea_lantern": 15, "glowstone": 15, "lantern": 15, "shroomlight": 15, "soul_lantern": 10, "campfire": 15,
        "magma_block": 3, "candle": 8, "torch": 14, "wall_torch": 14, "blast_furnace": 0, "ochre_froglight": 15}
TINT = {"grass": (124, 189, 107), "leaves": (89, 174, 48), "water": (63, 118, 228), "vine": (89, 174, 48), "fern": (124, 189, 107)}


class Tex:
    def __init__(self, jar):
        self.z = zipfile.ZipFile(jar)
        self.names = {n[len("assets/minecraft/textures/block/"):-4] for n in self.z.namelist() if n.startswith("assets/minecraft/textures/block/") and n.endswith(".png")}
        self.imgs, self.ix = [np.full((16, 16, 4), 255, np.uint8)], {}

    def find(self, name, top):
        n = re.sub(r"^waxed_", "", name)
        n = re.sub(r"_(bed|wall_banner|banner)$", "_wool", n)
        n = re.sub(r"^(\w*torch)$", lambda m: m[1].replace("wall_", ""), n)
        if name.endswith("hyphae"): n = n.replace("hyphae", "stem")
        n = {"water": "water_still", "lava": "lava_still", "magma_block": "magma", "snow": "snow", "cut_copper": "cut_copper"}.get(n, n)
        c = []
        base = re.sub(r"_(stairs|slab|wall_sign|wall|fence|fence_gate|carpet|pane|button)$", "", n)
        for b in (n, base, base + "s", base + "_planks", base + "_block", base.replace("smooth_", "") , base.replace("_block", ""), base + "_wool",
                  n.replace("_wood", "_log")):
            if b.startswith("smooth_") and b[7:] in ("sandstone", "quartz", "red_sandstone"): b2 = b[7:]; c += [("quartz_block_bottom" if "quartz" in b else b2 + "_top")]
            c += ([b + "_top", b] if top else [b + "_side", b, b + "_front", b + "_top", b + "_bottom", b + "_side0"])
        for b in c:
            if b in self.names: return b
        return {"wheat": "wheat_stage7", "carrots": "carrots_stage3", "potatoes": "potatoes_stage3", "beetroots": "beetroots_stage3", "cocoa": "cocoa_stage2", "bubble_column": "water_still", "chest": "oak_planks", "decorated_pot": "terracotta", "skeleton_skull": "bone_block_side", "spawner": "spawner", "grass_block": "grass_block_top",
                "iron_bars": "iron_bars", "campfire": "campfire_log_lit", "waxed_copper_bulb": "copper_bulb_lit", "redstone_wire": "redstone_dust_dot", "farmland": "farmland_moist", "bell": "gold_block", "dragon_egg": "obsidian", "honey_block": "honey_block_top", "suspicious_gravel": "gravel"}.get(n)

    def get(self, name, top):
        k = (name, top)
        if k not in self.ix:
            f = self.find(name, top)
            if f is None:
                im = np.zeros((16, 16, 4), np.uint8) + np.array([200, 80, 200, 255], np.uint8)
            else:
                im = np.array(Image.open(io.BytesIO(self.z.read(f"assets/minecraft/textures/block/{f}.png"))).convert("RGBA"))[:16, :16].copy()
                for t, col in TINT.items():
                    if t in name and name not in ("cherry_leaves", "azalea_leaves", "flowering_azalea_leaves") and not (name == "grass_block" and not top):
                        im[..., :3] = im[..., :3] * (np.array(col) / 255)
                        break
            self.ix[k] = len(self.imgs); self.imgs.append(im)
        return self.ix[k]


def boxes(i):
    n, p = STATES[i]; p = dict(p)
    if n.endswith("_slab"): return {"bottom": [(0, 0, 0, 1, .5, 1)], "top": [(0, .5, 0, 1, 1, 1)]}.get(p["type"], [(0, 0, 0, 1, 1, 1)])
    if n.endswith("_stairs"):
        lo = p["half"] == "bottom"; a, b = (.5, 1) if lo else (0, .5)
        q = {"north": (0, a, 0, 1, b, .5), "south": (0, a, .5, 1, b, 1), "west": (0, a, 0, .5, b, 1), "east": (.5, a, 0, 1, b, 1)}[p["facing"]]
        return [(0, 0, 0, 1, .5, 1) if lo else (0, .5, 0, 1, 1, 1), q]
    if n.endswith(("_wall", "_fence", "_pane", "_bars")) :
        w = .25 if n.endswith("_wall") else .125 if n.endswith("_fence") else .0625
        o = [(.5 - w, 0, .5 - w, .5 + w, 1, .5 + w)]
        t = min(w, .19)
        if p.get("north") not in (None, "none", "false"): o.append((.5 - t, 0, 0, .5 + t, .9, .5))
        if p.get("south") not in (None, "none", "false"): o.append((.5 - t, 0, .5, .5 + t, .9, 1))
        if p.get("west") not in (None, "none", "false"): o.append((0, 0, .5 - t, .5, .9, .5 + t))
        if p.get("east") not in (None, "none", "false"): o.append((.5, 0, .5 - t, 1, .9, .5 + t))
        return o
    if n.endswith("_wall_sign"): return [{"north": (0, .28, .88, 1, .78, 1), "south": (0, .28, 0, 1, .78, .12), "west": (.88, .28, 0, 1, .78, 1), "east": (0, .28, 0, .12, .78, 1)}[p["facing"]]]
    if n.endswith("carpet") or n in ("rail", "snow", "leaf_litter"): return [(0, 0, 0, 1, .07, 1)]
    if n in ("iron_chain", "chain", "lightning_rod", "pointed_dripstone") or "torch" in n: return [(.42, 0, .42, .58, 1, .58)]
    if n.endswith("lantern") and n != "sea_lantern": return [(.3, .1, .3, .7, .6, .7)]
    if n == "candle": return [(.35, 0, .35, .65, .4, .65)]
    if "skull" in n: return [(.25, 0, .25, .75, .5, .75)]
    if n == "chest": return [(.06, 0, .06, .94, .88, .94)]
    if n == "vine" or n == "ladder" or n == "glow_lichen":
        f = p.get("facing") and {"north": "south", "south": "north", "east": "west", "west": "east"}[p["facing"]]
        for d, q in (("north", (0, 0, 0, 1, 1, .06)), ("south", (0, 0, .94, 1, 1, 1)), ("west", (0, 0, 0, .06, 1, 1)), ("east", (.94, 0, 0, 1, 1, 1))):
            if p.get(d) == "true" or f == d: return [q]
    if is_plant[i] and n not in ("pumpkin", "melon"): return [(.1, 0, .49, .9, .9, .51), (.49, 0, .1, .51, .9, .9)]
    if n == "water": return [(0, 0, 0, 1, .9, 1)]
    if n in ("lectern", "decorated_pot", "cauldron", "water_cauldron", "enchanting_table", "campfire") or "anvil" in n: return [(.1, 0, .1, .9, .8, .9)]
    return [(0, 0, 0, 1, 1, 1)]


@njit(cache=True)
def march(a, bx, nb, tex, imgs, alpha_ok, ox, oy, oz, dx, dy, dz, maxd):
    """First opaque hit: (t, face, id, u, v, water depth)."""
    nx, ny, nz = a.shape
    x, y, z = int(np.floor(ox)), int(np.floor(oy)), int(np.floor(oz))
    sx, sy, sz = (1 if dx > 0 else -1), (1 if dy > 0 else -1), (1 if dz > 0 else -1)
    ix, iy, iz = 1 / dx if dx else 1e30, 1 / dy if dy else 1e30, 1 / dz if dz else 1e30
    tx = ((x + (sx > 0)) - ox) * ix; ty = ((y + (sy > 0)) - oy) * iy; tz = ((z + (sz > 0)) - oz) * iz
    t = 0.0; wet = 0.0
    while t < maxd:
        if 0 <= x < nx and 0 <= y < ny and 0 <= z < nz:
            i = a[x, y, z]
            k = nb[i]
            if k > 0:
                best = 1e30; bf = 0
                for q in range(k):
                    b = bx[i, q]
                    t0, t1, f = -1e30, 1e30, 0
                    l, h = (x + b[0] - ox) * ix, (x + b[3] - ox) * ix
                    if l > h: l, h = h, l
                    if l > t0: t0 = l; f = 0
                    t1 = min(t1, h)
                    l, h = (y + b[1] - oy) * iy, (y + b[4] - oy) * iy
                    if l > h: l, h = h, l
                    if l > t0: t0 = l; f = 1
                    t1 = min(t1, h)
                    l, h = (z + b[2] - oz) * iz, (z + b[5] - oz) * iz
                    if l > h: l, h = h, l
                    if l > t0: t0 = l; f = 2
                    t1 = min(t1, h)
                    if t0 <= t1 and t1 > 1e-4 and t0 > 1e-4 and t0 < best:
                        hx, hy, hz = ox + dx * t0 - x, oy + dy * t0 - y, oz + dz * t0 - z
                        u, v = (hz, hy) if f == 0 else ((hx, hz) if f == 1 else (hx, hy))
                        im = tex[i, 1 if f == 1 else 0]
                        px = min(15, max(0, int(u * 16))); py = min(15, max(0, int((1 - v) * 16)))
                        if alpha_ok[i] or imgs[im, py, px, 3] > 60:
                            best = t0; bf = f
                if best < 1e29:
                    return best, bf, i, x, y, z
        if tx < ty and tx < tz: x += sx; t = tx; tx += abs(ix)
        elif ty < tz: y += sy; t = ty; ty += abs(iy)
        else: z += sz; t = tz; tz += abs(iz)
        if (x < -1 and sx < 0) or (x > nx and sx > 0) or (z < -1 and sz < 0) or (z > nz and sz > 0) or (y < -1 and sy < 0) or (y > ny and sy > 0): break
    return -1.0, 0, 0, 0, 0, 0


@njit(parallel=True, cache=True)
def shade(a, bx, nb, tex, imgs, alpha_ok, light, sky, glow, eye, F, R, U, W, H, fov, maxd, lamp, out):
    sun = np.array([.45, .75, .48])
    for j in prange(H):
        for i in range(W):
            u, v = (2 * (i + .5) / W - 1) * fov * W / H, (1 - 2 * (j + .5) / H) * fov
            d = F + R * u + U * v
            d = d / np.sqrt((d * d).sum())
            t, f, b, x, y, z = march(a, bx, nb, tex, imgs, alpha_ok, eye[0], eye[1], eye[2], d[0], d[1], d[2], maxd)
            s0, s1, s2 = 150 - 60 * d[1], 185 - 40 * d[1], 235.0
            if t < 0:
                out[j, i, 0], out[j, i, 1], out[j, i, 2] = (s0, s1, s2) if lamp == 0 else (4, 4, 6)
                continue
            p = eye + d * t
            hx, hy, hz = p[0] - x, p[1] - y, p[2] - z
            uu, vv = (hz, hy) if f == 0 else ((hx, hz) if f == 1 else (hx, hy))
            im = imgs[tex[b, 1 if f == 1 else 0], min(15, max(0, int((1 - vv) * 16))), min(15, max(0, int(uu * 16)))]
            n = np.zeros(3); n[f] = -1.0 if d[f] > 0 else 1.0
            q = p + n * .51 if nb[b] == 1 and bx[b, 0, 4] == 1 else p + n * .1
            lx, ly, lz = min(a.shape[0] - 1, max(0, int(q[0]))), min(a.shape[1] - 1, max(0, int(q[1]))), min(a.shape[2] - 1, max(0, int(q[2])))
            L = max(light[lx, ly, lz], glow[b]) / 15.0
            face = 1.0 if f == 1 and n[1] > 0 else (.55 if f == 1 else (.8 if f == 2 else .68))
            amb = sky[lx, ly, lz] / 15.0
            s = 0.0
            nd = (n * sun).sum()
            if amb > .3 and nd > 0:
                tt, _, _, _, _, _ = march(a, bx, nb, tex, imgs, alpha_ok, p[0] + n[0] * .02, p[1] + n[1] * .02, p[2] + n[2] * .02, sun[0], sun[1], sun[2], 160.0)
                if tt < 0: s = nd
            day = amb * (.42 * face + .62 * s) if lamp < 2 else 0.0
            torch = (L ** 1.6) * 1.05 * face
            head = lamp * .5 * face / (1 + (t / 40) ** 2)
            fog = np.exp(-t / maxd * 1.1) if lamp == 0 else 1.0
            c0 = im[0] * min(1.25, day + torch + head); c1 = im[1] * min(1.25, day + torch * .86 + head); c2 = im[2] * min(1.25, day * 1.04 + torch * .66 + head)
            if glow[b] > 9: c0, c1, c2 = im[0] * 1.1, im[1] * 1.1, im[2] * 1.1
            out[j, i, 0] = c0 * fog + s0 * (1 - fog); out[j, i, 1] = c1 * fog + s1 * (1 - fog); out[j, i, 2] = c2 * fog + s2 * (1 - fog)


@njit(cache=True)
def spread(light, opaque, it):
    nx, ny, nz = light.shape
    for lv in range(15, 1, -1):
        for x in range(nx):
            for y in range(ny):
                for z in range(nz):
                    if light[x, y, z] == lv:
                        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                            p, q, r = x + dx, y + dy, z + dz
                            if 0 <= p < nx and 0 <= q < ny and 0 <= r < nz and not opaque[p, q, r] and light[p, q, r] < lv - 1: light[p, q, r] = lv - 1


class Scene:
    def __init__(self, world, x0, z0, x1, z1, jar=None):
        jar = jar or max(glob.glob(os.path.join(os.environ["APPDATA"], ".minecraft/versions/*/*.jar")), key=os.path.getmtime)
        w = World(world, print)
        real = w.chunk
        def chunk(cx, cz):
            try: return real(cx, cz)
            except Exception: return {"sections": (9, (10, [])), "Status": (8, "minecraft:full")}
        w.chunk = chunk
        c = Canvas(w, Rng(0), int(x0), int(z0), int(x1), int(z1))
        self.a, self.o = c.arr, np.array(c.o, float)
        n = len(STATES)
        self.T = Tex(jar)
        used = np.zeros(n, bool); used[np.unique(self.a)] = True
        self.bx, self.nb = np.zeros((n, 5, 6), np.float64), np.zeros(n, np.int64)
        self.tex, self.aok, self.glow = np.zeros((n, 2), np.int64), np.zeros(n, bool), np.zeros(n, np.float64)
        for i in range(n):
            if not used[i] or is_air[i] or i == 0: continue
            q = boxes(i); self.nb[i] = len(q); self.bx[i, :len(q)] = q
            nm = STATES[i][0]
            self.tex[i] = self.T.get(nm, False), self.T.get(nm, True)
            self.aok[i] = is_full[i] and not nm.endswith("glass") or nm in ("water", "lava") or nm.endswith(("_slab", "_stairs", "_wall", "_fence"))
            self.glow[i] = GLOW.get(nm, 0) if dict(STATES[i][1]).get("lit", "true") == "true" else 0
        op = is_full[self.a] & ~is_leaf[self.a]
        self.light = self.glow[self.a].astype(np.int8); spread(self.light, op, 0)
        self.sky = np.where(np.flip(np.cumsum(np.flip(op, 1), 1), 1) == 0, 15, 0).astype(np.int8); spread(self.sky, op, 0)
        self.imgs = np.stack(self.T.imgs)

    def shot(self, out, eye, look, W=960, H=600, fov=70, rng=240, lamp=0, ss=2):
        e = np.array(eye, float) - self.o; F = np.array(look, float) - np.array(eye, float); F /= np.linalg.norm(F)
        R = np.cross(F, [0, 1, 0.0001]); R /= np.linalg.norm(R); U = np.cross(R, F)
        im = np.zeros((H * ss, W * ss, 3), np.float64)
        shade(self.a, self.bx, self.nb, self.tex, self.imgs, self.aok, self.light, self.sky, self.glow, e, F, R, U, W * ss, H * ss, math.tan(math.radians(fov / 2)), float(rng), float(lamp), im)
        im = im.reshape(H, ss, W, ss, 3).mean((1, 3))
        Image.fromarray((np.clip(im / 255, 0, 1) ** (.6 if lamp else .85) * 255).astype(np.uint8)).save(out)
        return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("world"); p.add_argument("out")
    p.add_argument("--eye", nargs=3, type=float, required=True); p.add_argument("--look", nargs=3, type=float, required=True)
    p.add_argument("--range", type=float, default=160); p.add_argument("--lamp", type=float, default=0); p.add_argument("--fov", type=float, default=70)
    q = p.parse_args()
    r = q.range
    Scene(q.world, q.eye[0] - r, q.eye[2] - r, q.eye[0] + r, q.eye[2] + r).shot(q.out, q.eye, q.look, rng=r, lamp=q.lamp, fov=q.fov)
