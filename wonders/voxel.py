"""Voxel drawing: material mixes, noise, and the ``Vox`` drawing surface."""
import math
import re
import numpy as np
from scipy import ndimage as ndi
from .blocks import B, KEEP, AIR, is_air, rotate_ids, with_props, STATES


class Rng:
    """Small convenience wrapper around numpy's generator."""

    def __init__(self, seed, wear=1.0):
        self.g = np.random.default_rng(seed)
        self.wear = wear                   # how far gone the thing being built is: near 0 well kept, 1 a ruin

    def i(self, a, b): return int(self.g.integers(a, b + 1))
    def f(self, a=0.0, b=1.0): return float(self.g.uniform(a, b))
    def ch(self, p): return self.g.random() < p
    def pick(self, xs): return xs[int(self.g.integers(len(xs)))]

    def shuffled(self, xs):
        xs = list(xs)
        return [xs[k] for k in self.g.permutation(len(xs))]

    def wpick(self, d):
        ks = list(d)
        w = np.array([d[k] for k in ks], float)
        return ks[int(self.g.choice(len(ks), p=w / w.sum()))]


def noise(rng, shape, scale, octaves=1):
    """Smooth noise in roughly [-1, 1] for an arbitrary-dimensional shape."""
    out, amp, tot = np.zeros(shape, np.float32), 1.0, 0.0
    for _ in range(octaves):
        cells = [max(2, int(math.ceil(n / scale)) + 2) for n in shape]
        g = rng.g.uniform(-1, 1, cells).astype(np.float32)
        z = ndi.zoom(g, [n / c + 1e-6 for n, c in zip(shape, cells)],
                     order=1, mode="nearest", grid_mode=False)
        sl = tuple(slice(0, n) for n in shape)
        if any(a < n for a, n in zip(z.shape, shape)):
            z = np.pad(z, [(0, max(0, n - a)) for a, n in zip(z.shape, shape)], mode="edge")
        out += z[sl] * amp
        tot += amp
        amp *= .5
        scale = max(2, scale / 2)
    return out / tot * 1.5


class Mix:
    """Weighted block mixture, e.g. ``Mix("stone_bricks*6 cracked_stone_bricks*2")``."""

    def __init__(self, spec):
        ids, w = [], []
        for part in spec.split():
            name, _, k = part.partition("*")
            ids.append(B(name))
            w.append(float(k or 1))
        self.ids = np.array(ids, np.uint16)
        self.cum = np.cumsum(w) / np.sum(w)
        sound = np.array([0 if re.match("cracked_|mossy_|gravel", p) else k for p, k in zip(spec.split(), w)])
        self.kept = np.cumsum(sound) / sound.sum() if 0 < sound.sum() < sum(w) else None      # the same, in good repair

    def sample(self, rng, shape):
        if rng.wear < .5 and self.kept is not None:
            return self.ids[np.searchsorted(self.kept, rng.g.random(shape), side="right").clip(0, len(self.ids) - 1)]
        return self.ids[np.searchsorted(self.cum, rng.g.random(shape), side="right").clip(0, len(self.ids) - 1)]

    def one(self, rng):
        return int(self.sample(rng, 1)[0])


FACE = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
CW = {"north": "east", "east": "south", "south": "west", "west": "north"}


class Vox:
    """A block volume addressed in world (or local) coordinates, clipped at its bounds."""

    def __init__(self, rng, x0, y0, z0, x1, y1, z1, arr=None):
        self.rng = rng
        self.o = (x0, y0, z0)
        self.hi = (x1, y1, z1)
        self.arr = np.zeros((x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1), np.uint16) if arr is None else arr
        self.be = {}
        self.ticks = {}

    # -- single cells -----------------------------------------------------
    def inside(self, x, y, z):
        return (self.o[0] <= x <= self.hi[0] and self.o[1] <= y <= self.hi[1] and self.o[2] <= z <= self.hi[2])

    def get(self, x, y, z):
        return int(self.arr[x - self.o[0], y - self.o[1], z - self.o[2]]) if self.inside(x, y, z) else KEEP

    def set(self, x, y, z, b, be=None):
        if self.inside(x, y, z):
            if isinstance(b, Mix):
                b = b.one(self.rng)
            self.arr[x - self.o[0], y - self.o[1], z - self.o[2]] = B(b)
            self.be.pop((x, y, z), None)
            if be is not None:
                self.be[(x, y, z)] = be

    def air(self, x, y, z):
        i = self.get(x, y, z)
        return i == KEEP or bool(is_air[i])

    def tick(self, x, y, z, fluid):
        """Ask the game to flow this fluid, or wake this circuit, when the chunk first loads."""
        self.ticks[(x, y, z)] = fluid

    # -- volumes ----------------------------------------------------------
    def view(self, x0, y0, z0, x1, y1, z1):
        """(array view, X, Y, Z open grids) of the clipped box, or None when empty."""
        lo = [max(math.ceil(a), b) for a, b in zip((x0, y0, z0), self.o)]
        hi = [min(math.floor(a), b) for a, b in zip((x1, y1, z1), self.hi)]
        if any(a > b for a, b in zip(lo, hi)):
            return None
        sl = tuple(slice(a - o, b - o + 1) for a, b, o in zip(lo, hi, self.o))
        X, Y, Z = np.ogrid[lo[0]:hi[0] + 1, lo[1]:hi[1] + 1, lo[2]:hi[2] + 1]
        return self.arr[sl], X, Y, Z

    def where(self, box, fn, mat, only=None):
        """Paint *mat* where ``fn(X, Y, Z)`` is true. ``only`` further filters on current ids."""
        q = self.view(*box)
        if q is None:
            return
        a, X, Y, Z = q
        m = np.broadcast_to(fn(X, Y, Z), a.shape)
        if only is not None:
            m = m & only(a)
        if isinstance(mat, Mix):
            n = int(m.sum())
            a[m] = mat.sample(self.rng, n)
        else:
            a[m] = B(mat)

    def box(self, x0, y0, z0, x1, y1, z1, mat, only=None):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
        q = self.view(x0, y0, z0, x1, y1, z1)
        if q is None:
            return
        a = q[0]
        v = mat.sample(self.rng, a.shape) if isinstance(mat, Mix) else B(mat)
        if only is None:
            a[...] = v
        else:
            m = only(a)
            a[m] = v[m] if isinstance(mat, Mix) else v

    def shell(self, x0, y0, z0, x1, y1, z1, mat):
        """Four walls (no floor or ceiling)."""
        self.box(x0, y0, z0, x1, y1, z0, mat)
        self.box(x0, y0, z1, x1, y1, z1, mat)
        self.box(x0, y0, z0, x0, y1, z1, mat)
        self.box(x1, y0, z0, x1, y1, z1, mat)

    def cyl(self, cx, cz, r, y0, y1, mat, rin=-1.0, only=None):
        k = int(math.ceil(r))
        self.where((cx - k, y0, cz - k, cx + k, y1, cz + k),
                   lambda X, Y, Z: ((X - cx) ** 2 + (Z - cz) ** 2 <= (r + .35) ** 2)
                   & ((X - cx) ** 2 + (Z - cz) ** 2 > (rin + .35) * abs(rin + .35)) & (Y == Y), mat, only=only)

    def dome(self, cx, cy, cz, r, h, mat, thick=1.2, inner=None):
        k = int(math.ceil(r))

        def d(X, Y, Z, rr, hh):
            return ((X - cx) / (rr + .35)) ** 2 + ((Z - cz) / (rr + .35)) ** 2 + ((Y - cy) / (hh + .2)) ** 2
        bx = (cx - k, cy, cz - k, cx + k, cy + int(math.ceil(h)), cz + k)
        if inner is not None:
            self.where(bx, lambda X, Y, Z: d(X, Y, Z, r - thick, h - thick) <= 1, inner)
        self.where(bx, lambda X, Y, Z: (d(X, Y, Z, r, h) <= 1) & (d(X, Y, Z, r - thick, h - thick) > 1), mat)

    def cone(self, cx, cz, r, y0, h, mat):
        for k in range(h):
            rr = r * (1 - k / h)
            self.cyl(cx, cz, rr, y0 + k, y0 + k, mat, rr - 1.6 if rr > 2 else -1)

    def line(self, p, q, mat, r=0):
        n = int(max(abs(a - b) for a, b in zip(p, q))) or 1
        for k in range(n + 1):
            x, y, z = (round(a + (b - a) * k / n) for a, b in zip(p, q))
            if r:
                self.box(x - r, y - r, z - r, x + r, y + r, z + r, mat)
            else:
                self.set(x, y, z, mat)

    # -- composition ------------------------------------------------------
    def rotated(self, k):
        """This piece turned k quarter turns clockwise; origin is reset to 0 in x and z."""
        a, be, ti = self.arr, self.be, self.ticks
        ox, oy, oz = self.o
        be = {(x - ox, y, z - oz): v for (x, y, z), v in be.items()}
        ti = {(x - ox, y, z - oz): v for (x, y, z), v in ti.items()}
        for _ in range(k % 4):
            d = a.shape[2]
            a = rotate_ids(a.transpose(2, 1, 0)[::-1])
            be = {(d - 1 - z, y, x): v for (x, y, z), v in be.items()}
            ti = {(d - 1 - z, y, x): v for (x, y, z), v in ti.items()}
        v = Vox(self.rng, 0, oy, 0, a.shape[0] - 1, oy + a.shape[1] - 1, a.shape[2] - 1, a.copy())
        v.be, v.ticks = be, ti
        return v

    def stamp(self, p, x, y, z, rot=0, only=None):
        """Copy piece *p* so its minimum corner (after rotation) lands on x, z and its y=0 on y."""
        p = p.rotated(rot)
        y0 = y + p.o[1]
        q = self.view(x, y0, z, x + p.arr.shape[0] - 1, y0 + p.arr.shape[1] - 1, z + p.arr.shape[2] - 1)
        if q is None:
            return
        a, X, Y, Z = q
        s = p.arr[X.min() - x:X.max() - x + 1, Y.min() - y0:Y.max() - y0 + 1, Z.min() - z:Z.max() - z + 1]
        m = s != KEEP
        if only is not None:
            m &= only(a)
        a[m] = s[m]
        gone = [k for k in self.be if x <= k[0] < x + p.arr.shape[0] and z <= k[2] < z + p.arr.shape[2]
                and y0 <= k[1] < y0 + p.arr.shape[1] and p.arr[k[0] - x, k[1] - y0, k[2] - z] != KEEP]
        for k in gone:
            del self.be[k]
        for (bx, by, bz), v in p.be.items():
            w = (bx + x, by + y, bz + z)
            if self.inside(*w) and self.get(*w) == int(p.arr[bx, by - p.o[1], bz]):
                self.be[w] = v
        for (bx, by, bz), v in p.ticks.items():
            self.ticks[(bx + x, by + y, bz + z)] = v


# -- shared drawing routines -------------------------------------------------

def helix(v, cx, cz, rin, rout, y0, y1, pitch, mat, slab, kind="round", phase=0.0, head=4, thick=2, rail=None,
          sweep_top=True):
    """Walkable spiral stair filling the ring rin..rout from y0 up to y1 (feet level).

    Heights are quantised to half blocks, so it can be climbed without jumping.
    """
    R = int(math.ceil(rout))
    slab_lo = B(slab + "_slab[type=bottom]")
    cols = []
    for x in range(cx - R, cx + R + 1):
        for z in range(cz - R, cz + R + 1):
            dx, dz = x - cx, z - cz
            if kind == "round":
                r = math.hypot(dx, dz)
                t = math.atan2(dz, dx) / (2 * math.pi)
            else:
                r = max(abs(dx), abs(dz))
                if r == 0:
                    continue
                if dz == -r and dx < r: t = (dx + r) / (8 * r)
                elif dx == r and dz < r: t = (2 * r + dz + r) / (8 * r)
                elif dz == r and dx > -r: t = (4 * r + r - dx) / (8 * r)
                else: t = (6 * r + r - dz) / (8 * r)
            if rin - .5 <= r <= rout + .35:
                cols.append((x, z, (t + phase) % 1.0, r))
    for x, z, t, r in cols:
        h = y0 + t * pitch
        while h <= y1 + .01:
            s = round(h * 2) / 2
            f = int(math.floor(s))
            v.box(x, f, z, x, min(f + head, y1 + 3), z, AIR)
            for k in range(1, thick + 1):
                if f - k >= y0 - 1:
                    v.set(x, f - k, z, mat)
            if s != f:
                v.set(x, f, z, slab_lo)
            if rail and r < rin + .5 and v.rng.ch(.8):
                v.set(x, f + (1 if s != f else 0), z, rail)
            h += pitch


def landing(v, cx, cz, rin, rout, y0, y1, pitch, phase, mat, span=.09):
    """Solid platform where a round helix with these parameters arrives at y1, so it always meets the floor there."""
    top = ((y1 - y0) / pitch) % 1.0 - phase
    R = int(math.ceil(rout))
    for x in range(-R, R + 1):
        for z in range(-R, R + 1):
            r = math.hypot(x, z)
            t = (math.atan2(z, x) / (2 * math.pi) - top + .012) % 1.0
            if rin - .5 <= r <= rout + .35 and t < span:
                v.set(cx + x, y1 - 1, cz + z, mat)
                v.box(cx + x, y1, cz + z, cx + x, y1 + 3, cz + z, AIR)


def rubble(v, cx, y, cz, r, mat, h=None):
    """A mound of debris resting on y."""
    h = h or max(1, r * .6)
    n = noise(v.rng, (2 * r + 1, 2 * r + 1), 3)
    for x in range(-r, r + 1):
        for z in range(-r, r + 1):
            t = (1 - math.hypot(x, z) / (r + .5)) * h + n[x + r, z + r] * 1.2
            for k in range(int(round(t))):
                if v.air(cx + x, y + k, cz + z):
                    v.set(cx + x, y + k, cz + z, mat)
                else:
                    continue


def ruin(v, amount, y_solid=0, keep_below=3, scale=7):
    """Erode a piece: noise-shaped bites growing with height, then drop anything left floating."""
    amount *= v.rng.wear
    if amount <= 0 or v.rng.wear < .3:
        return
    a = v.arr
    n = noise(v.rng, a.shape, scale, 2)
    ys = np.arange(a.shape[1]) + v.o[1]
    top = max(1, int(np.max(np.nonzero((a > AIR).any(axis=(0, 2)))[0])) + v.o[1])
    lift = np.clip((ys - keep_below) / max(4, top - keep_below), 0, 1)
    # Threshold falls as we climb: the crown crumbles first.
    thr = 1.25 - amount * (.35 + 1.15 * lift)
    bite = (n > thr[None, :, None]) & (ys[None, :, None] > keep_below) & (a > AIR)
    a[bite] = AIR
    drop_floating(v, y_solid)


def drop_floating(v, y_solid):
    solid = v.arr > AIR
    lab, _ = ndi.label(solid)
    base = np.unique(lab[:, :max(1, y_solid - v.o[1] + 1), :])
    ok = np.zeros(lab.max() + 1, bool)
    ok[base] = True
    v.arr[solid & ~ok[lab]] = AIR
    for k in [k for k in v.be if v.get(*k) == AIR]:
        del v.be[k]


def overgrow(v, rng, vines=.06, moss=.12, box=None):
    """Hang vines on exposed wall faces and lay moss on ledges."""
    from .blocks import is_full
    vines, moss = vines * min(1.3, rng.wear + .1), moss * min(1, rng.wear)
    q = v.view(*(box or (*v.o, *v.hi)))
    a = q[0]
    full = is_full[a]
    empty = a == AIR
    n = noise(rng, a.shape, 9)
    if moss:
        m = np.zeros_like(full)
        m[:, 1:] = full[:, :-1] & empty[:, 1:]
        m &= (n > .25) & (rng.g.random(a.shape) < moss * 3)
        a[m] = B("moss_carpet")
        empty &= ~m
    if vines:
        seeds = (n < -.2) & (rng.g.random(a.shape) < vines)
        for face, (dx, dz) in FACE.items():
            sup = np.zeros_like(full)
            sx = slice(max(0, -dx), a.shape[0] - max(0, dx)); tx = slice(max(0, dx), a.shape[0] - max(0, -dx))
            sz = slice(max(0, -dz), a.shape[2] - max(0, dz)); tz = slice(max(0, dz), a.shape[2] - max(0, -dz))
            sup[sx, :, sz] = full[tx, :, tz]
            idv = B(f"vine[{face}=true]")
            cur = np.argwhere(seeds & sup & empty)
            for x, y, z in cur[rng.g.permutation(len(cur))]:
                for k in range(rng.i(2, 9)):
                    if y - k < 0 or not empty[x, y - k, z]:
                        break
                    a[x, y - k, z] = idv
                    empty[x, y - k, z] = False


def arch(v, axis, a0, a1, b0, b1, y, spring, mat, fill_to, trim=None):
    """Wall slab from y up to fill_to pierced by one round-headed opening.

    The opening spans a0..a1 along *axis* ('x' or 'z'); b0..b1 is the thickness range on the other axis.
    """
    c, r = (a0 + a1) / 2, (a1 - a0 + 1) / 2

    def hole(A, Y):
        u = np.abs(A - c)
        return (u < r) & (Y < spring + np.sqrt(np.maximum(0, r * r - u * u)))

    def ring(A, Y):
        u = np.abs(A - c)
        return (u < r + 1) & (Y < spring + np.sqrt(np.maximum(0, (r + 1.3) ** 2 - u * u))) & ~hole(A, Y)
    if axis == "x":
        bx = (a0 - 2, y, b0, a1 + 2, fill_to, b1)
        sel = lambda f: (lambda X, Y, Z: f(X, Y) & (Z == Z))
    else:
        bx = (b0, y, a0 - 2, b1, fill_to, a1 + 2)
        sel = lambda f: (lambda X, Y, Z: f(Z, Y) & (X == X))
    v.where(bx, sel(lambda A, Y: ~hole(A, Y) & (np.abs(A - c) < r + (1.6 if trim else .1))), mat)
    if trim:
        v.where(bx, sel(ring), trim)
    v.where(bx, sel(hole), AIR)
