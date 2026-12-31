"""The catalogue of marvels, and the drawing tools they share: tilted solids, tubes, rings, ships and flashing lights."""
import math
import numpy as np
from ..blocks import AIR, B, STATES, is_air, is_fluid, is_plant, with_props
from ..gen.local import Local
from ..voxel import Mix, noise
from ..world import Canvas

CATALOGUE = {}
SEA = 62                                               # the top block of the sea


class Marvel:
    def __init__(self, fn, **kw): self.fn = fn; self.__dict__.update(kw)


def marvel(key, title, size, at="flat", biome=None, slope=9, depth=(0, 99), rise=60, down=20, weight=1, hint="", book=()):
    """size: half the width of land it needs.

    at: "flat" dry land no rougher than *slope*; "shallow" and "sea" water that is *depth* deep; "shore" half and half; "air" anything, as long as
    there is *rise* of sky above. biome: words, one of which must be in the biome's name. down: how far it digs."""
    def add(fn):
        CATALOGUE[key] = Marvel(fn, key=key, title=title, size=size, at=at, biome=biome, slope=slope, depth=depth, rise=rise, down=down, weight=weight, hint=hint, book=book)
        return fn
    return add


class Frame:
    """A place and an attitude. u runs forward (+x before turning), h up, s to the right (+z). Angles in degrees."""

    def __init__(self, x, y, z, yaw=0.0, pitch=0.0, roll=0.0):
        a, b, c = (math.radians(v) for v in (yaw, pitch, roll))
        turn = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
        nose = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])          # pitch > 0 lifts the bow
        lean = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
        self.o, self.R = np.array([x, y, z], float), turn @ nose @ lean

    def at(self, u, h, s): return tuple(float(v) for v in self.o + self.R @ np.array([u, h, s], float))
    def cell(self, u, h, s): return tuple(int(round(v)) for v in self.at(u, h, s))

    def back(self, X, Y, Z):
        d = X - self.o[0], Y - self.o[1], Z - self.o[2]
        return tuple(sum(self.R[i, k] * d[i] for i in range(3)) for k in range(3))


def curve(points, step=.5):
    """A smooth line through the points."""
    P = np.array(points, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for k in range(1, len(P) - 2):
        a, b, c, d = P[k - 1:k + 3]
        n = max(2, int(np.linalg.norm(c - b) / step))
        for t in np.arange(n)[:, None] / n:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)[None])
    return np.vstack(out + [P[-2:-1]])


class Stage(Local):
    def __init__(self, world, ctx, site):
        super().__init__(world, ctx.rng, site, site.M)
        self.ctx, self.flood, self.sail = ctx, None, None

    # -- ground -------------------------------------------------------------
    def level(self, rad=6, x=0, z=0, q=50):
        """The level to stand on around a spot."""
        return int(np.percentile(self.heights(x - rad, z - rad, x + rad, z + rad), q)) + 1

    def clear(self, rad=None, rect=None):
        """Take away trees and plants."""
        X, Z = np.ogrid[-self.M:self.M + 1, -self.M:self.M + 1]
        m = np.hypot(X, Z) <= rad if rect is None else (X >= rect[0]) & (Z >= rect[1]) & (X <= rect[2]) & (Z <= rect[3])
        Canvas.clear_plants(self, np.broadcast_to(m, self.g.shape), self.g)

    def base(self, inside, y, mat, top=None, air=30):
        """Level the ground to y (the last solid layer) wherever inside(X, Z) holds: fill below with *mat*, finish with *top*, open up above."""
        M = self.M
        X, Z = np.ogrid[-M:M + 1, -M:M + 1]
        m = np.broadcast_to(inside(X, Z), self.g.shape)
        if not m.any(): return
        lo = min(int(self.g[m].min()), y) - 3
        i = np.nonzero(m.any(1))[0]; j = np.nonzero(m.any(0))[0]
        bx = (i[0] - M, lo, j[0] - M, i[-1] - M, y, j[-1] - M)
        cols = m[i[0]:i[-1] + 1, j[0]:j[-1] + 1]
        g = self.g[i[0]:i[-1] + 1, j[0]:j[-1] + 1]
        self.where(bx, lambda X, Y, Z: cols[:, None, :] & (Y > np.minimum(g, y)[:, None, :] - 3), mat)
        if top: self.where((bx[0], y, bx[2], bx[3], y, bx[5]), lambda X, Y, Z: cols[:, None, :] & (Y == Y), top)
        self.where((bx[0], y + 1, bx[2], bx[3], y + air, bx[5]), lambda X, Y, Z: cols[:, None, :] & (Y == Y), AIR)

    def soil(self, x=0, z=0):
        """What the land is made of here."""
        n = STATES[int(self.was[x + self.M, self.ground_at(x, z) - self.o[1], z + self.M])][0]
        return n if n in ("sand", "red_sand", "grass_block", "podzol", "snow_block", "stone", "gravel", "coarse_dirt", "mycelium", "mud", "terracotta", "moss_block") else "grass_block"

    def skirt(self, x, z, rad, y, mat=None):
        """Bank earth up to y around something, so that it looks settled in the ground rather than set down on it."""
        mat = mat or {"grass_block": "dirt"}.get(self.soil(x, z), self.soil(x, z))
        n = noise(self.rng, (2 * rad + 1, 2 * rad + 1), 6)
        for i in range(-rad, rad + 1):
            for k in range(-rad, rad + 1):
                g = self.ground_at(x + i, z + k)
                t = g + (y - g) * max(0, 1 - math.hypot(i, k) / rad) * 1.6 + n[i + rad, k + rad]
                for h in range(g + 1, min(y, int(t)) + 1):
                    if self.air(x + i, h, z + k): self.set(x + i, h, z + k, mat)

    # -- shapes ---------------------------------------------------------------
    def fill(self, a, m, mat, Y=None):
        if isinstance(mat, Mix): a[m] = mat.sample(self.rng, int(m.sum()))
        elif B(mat) == AIR and self.flood is not None and Y is not None:
            a[m & (Y > self.flood)] = AIR; a[m & (Y <= self.flood)] = B("water")
        else: a[m] = B(mat)

    def solid(self, F, lo, hi, fn):
        """Paint inside a box of the frame F. fn(put, U, H, S) calls put(mask, material) as often as it likes."""
        C = np.array([F.at(u, h, s) for u in (lo[0], hi[0]) for h in (lo[1], hi[1]) for s in (lo[2], hi[2])])
        q = self.view(*(C.min(0) - 1), *(C.max(0) + 1))
        if q is None: return
        a, X, Y, Z = q
        U, H, S = F.back(X, Y, Z)
        U, H, S = (np.broadcast_to(v, a.shape) for v in (U, H, S))
        box = (U >= lo[0] - .5) & (U <= hi[0] + .5) & (H >= lo[1] - .5) & (H <= hi[1] + .5) & (S >= lo[2] - .5) & (S <= hi[2] + .5)
        YY = np.broadcast_to(Y, a.shape)
        fn(lambda m, mat: self.fill(a, np.broadcast_to(m, a.shape) & box, mat, YY), U, H, S)

    def block(self, F, lo, hi, mat):
        self.solid(F, lo, hi, lambda put, U, H, S: put(U == U, mat))

    def rod(self, F, p, q, r, mat):
        """A round bar between two points of the frame."""
        self.tube([F.at(*p), F.at(*q)], r, mat)

    def ball(self, x, y, z, r, mat, ry=None, rz=None, inner=None, thick=1.2, only=None):
        ry, rz = ry or r, rz or r
        bx = (x - r - 1, y - ry - 1, z - rz - 1, x + r + 1, y + ry + 1, z + rz + 1)
        d = lambda X, Y, Z, t: ((X - x) / (r + .3 - t)) ** 2 + ((Y - y) / (ry + .3 - t)) ** 2 + ((Z - z) / (rz + .3 - t)) ** 2 <= 1
        self.where(bx, lambda X, Y, Z: d(X, Y, Z, 0), mat, only)
        if inner is not None:
            q = self.view(*bx); a, X, Y, Z = q
            self.fill(a, np.broadcast_to(d(X, Y, Z, thick), a.shape), inner, np.broadcast_to(Y, a.shape))

    def tube(self, P, r, mat, only=None):
        """A pipe along the points. r may be a function of how far along it is, 0 to 1."""
        P = np.array(P, float)
        if 2 < len(P) < 6 and np.linalg.norm(np.diff(P, axis=0), axis=1).max() > 1.5:
            for p, q in zip(P, P[1:]): self.tube([p, q], r if not callable(r) else r(.5), mat, only)
            return
        if len(P) == 2:
            n = max(2, int(np.linalg.norm(P[1] - P[0]) * 2)); P = P[0] + (P[1] - P[0]) * np.linspace(0, 1, n + 1)[:, None]
        for k, (x, y, z) in enumerate(P):
            q = r(k / max(1, len(P) - 1)) if callable(r) else r
            if q < .6: 
                p = (round(x), round(y), round(z))
                if self.inside(*p) and (only is None or only(np.array([self.get(*p)]))[0]): self.set(*p, mat)
            else: self.where((x - q, y - q, z - q, x + q, y + q, z + q), lambda X, Y, Z: (X - x) ** 2 + (Y - y) ** 2 + (Z - z) ** 2 <= q * q + .3, mat, only)

    def hoop(self, c, R, r, mat, n=(0, 1, 0), part=None, only=None):
        """A ring of radius R and thickness r whose axis is n. part(angle) may leave gaps."""
        n = np.array(n, float) / np.linalg.norm(n)
        a = np.cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(n, a)
        k = R + r + 1

        def f(X, Y, Z):
            d = X - c[0], Y - c[1], Z - c[2]
            h, p, q = (sum(d[i] * w[i] for i in range(3)) for w in (n, a, b))
            m = (np.sqrt(p * p + q * q) - R) ** 2 + h * h <= r * r + .2
            return m & part(np.arctan2(q, p)) if part else m
        self.where((c[0] - k, c[1] - k, c[2] - k, c[0] + k, c[1] + k, c[2] + k), f, mat, only)

    def disk(self, c, R, mat, n=(0, 1, 0), t=.6, rin=-1.0, only=None):
        n = np.array(n, float) / np.linalg.norm(n)
        k = R + t + 1

        def f(X, Y, Z):
            d = X - c[0], Y - c[1], Z - c[2]
            h = sum(d[i] * n[i] for i in range(3)); q = np.sqrt(np.maximum(0, sum(v * v for v in d) - h * h))
            return (np.abs(h) <= t) & (q <= R + .3) & (q > rin)
        self.where((c[0] - k, c[1] - k, c[2] - k, c[0] + k, c[1] + k, c[2] + k), f, mat, only)

    # -- fittings ----------------------------------------------------------------
    def down(self, x, y, z, most=40):
        """The first cell at or below y with something to stand on."""
        for _ in range(most):
            i = self.get(x, y - 1, z)
            if not (is_air[i] or is_fluid[i] or is_plant[i]): break
            y -= 1
        return y

    def soak(self, x, y, z, was):
        """Something set in water stays full of it."""
        i = self.get(x, y, z)
        if is_fluid[was] and dict(STATES[i][1]).get("waterlogged") == "false": self.arr[x - self.o[0], y - self.o[1], z - self.o[2]] = with_props(i, waterlogged="true")

    def chest(self, x, y, z, facing="south", theme="common", p=1.0, hoard=False):
        x, z = int(round(x)), int(round(z))
        y = self.down(x, int(round(y)), z)
        was = self.get(x, y, z)
        if hoard: self.ctx.hoard(self, x, y, z, facing)
        elif not self.ctx.chest(self, x, y, z, facing, theme, p): return
        self.soak(x, y, z, was)

    def book(self, x, y, z, facing="south"):
        x, z = int(round(x)), int(round(z))
        self.ctx.lectern(self, x, self.down(x, int(round(y)), z), z, facing)

    def put(self, x, y, z, b):
        """Set a block unless something solid is there already."""
        if self.inside(x, y, z) and self.air(x, y, z): self.set(x, y, z, b)

    def ladder(self, x, z, y0, y1, facing, back=None):
        """A ladder and, where there is nothing to hold it, something behind it."""
        dx, dz = {"north": (0, 1), "south": (0, -1), "west": (1, 0), "east": (-1, 0)}[facing]
        for y in range(y0, y1 + 1):
            if back and self.air(x + dx, y, z + dz): self.set(x + dx, y, z + dz, back)
            self.set(x, y, z, f"ladder[facing={facing}]")

    def steps(self, x, z, dx, dz, y, mat, wide=1):
        """Rough steps from feet height y at (x, z), going outward one at a time, down or up, until they meet the ground."""
        a, b, way = abs(dz) * wide, abs(dx) * wide, None
        for k in range(40):
            i, j = x + dx * k, z + dz * k
            if not self.inside(i, y, j): return
            g = self.ground_at(i, j) + 1
            if k == 1: way = 1 if g > y + 1 else -1
            f = y + (way or 0) * max(0, k - 1)
            if k > 1 and (f - g) * way >= 0:
                for q in range(3):                              # and a few blocks of firm ground to step off on to
                    i, j = x + dx * (k + q), z + dz * (k + q); g = self.ground_at(i, j) + 1
                    self.box(i - a, g - 2, j - b, i + a, g - 1, j + b, mat, only=lambda c: is_air[c]); self.box(i - a, g, j - b, i + a, g + 3, j + b, AIR)
                return
            self.box(i - a, min(g, f) - 2, j - b, i + a, f - 1, j + b, mat); self.box(i - a, f, j - b, i + a, f + 3 + (way == 1), j + b, AIR)

    def blinker(self, x, y, z, run=6, lamp="redstone_lamp", casing="smooth_stone"):
        """Lights that flash once a second for ever: a strip of lamps along +x at y, with the circuit on top of it at y + 1.

        A torch turns a repeater on, which turns the torch off, and so on. One scheduled tick sets it going when the chunk first loads."""
        for i in range(0, run + 3):
            for k in (0, 1):
                if i < 3 or k == 0: self.set(x + i, y, z + k, lamp + "[lit=true]" if lamp == "redstone_lamp" and k == 0 and i else casing)
                self.set(x + i, y + 1, z + k, AIR) if i < 3 or k == 0 else None
        wire = lambda i, k, p, **c: self.set(x + i, y + 1, z + k, "redstone_wire[" + ",".join([f"power={p}"] + [f"{d}={c.get(d, 'none')}" for d in ("north", "south", "east", "west")]) + "]")
        self.set(x, y + 1, z + 1, casing)
        self.set(x, y + 1, z, "redstone_wall_torch[facing=north,lit=true]")
        self.set(x + 1, y + 1, z + 1, "repeater[facing=east,delay=4,powered=false]")
        wire(1, 0, 15, east="side", west="side"); wire(2, 1, 13, north="side", west="side")
        for i in range(2, run + 3): wire(i, 0, max(0, 16 - i), west="side", east="side", south="side" if i == 2 else "none")
        self.tick(x + 1, y + 1, z + 1, "repeater")

    # -- ships --------------------------------------------------------------------
    def ship(self, F, L=60, W=9, D=8, wood=("spruce_planks", "dark_oak_planks", "stripped_spruce_log"), sail="white_wool", masts=(-.36, .08, .52), cut=(-1, 1), torn=.3, tall=1.0, ragged=.05,
             snapped=(), castle=True, rig=True, ports=True):
        """A sailing ship at the frame F, whose origin is amidships on the main deck. cut: the part of her that is left, from -1 (stern) to 1."""
        r, half = self.rng, L / 2
        hull, dark, spar = Mix(f"{wood[0]}*9 {wood[1]}*1.4"), wood[1], wood[2]
        lift = 6 if castle else 1.3

        def timbers(put, U, H, S):
            t = U / half
            n = noise(r, U.shape, 5)
            left = (t + n * ragged >= cut[0]) & (t + n * ragged <= cut[1])
            beam = W * np.sqrt(np.clip(1 - np.where(t > 0, np.abs(t) ** 2.1, np.abs(t) ** 6 * .8), 0, 1))
            sheer = 3.2 * t * t
            h, deep = H - sheer, D * (1 - .6 * np.clip(t, 0, 1) ** 3 - .25 * np.clip(-t, 0, 1) ** 4)
            k = np.clip((h + deep) / deep, 0, None)
            wide = beam * np.minimum(1, k) ** .45 * (1 - .035 * np.clip(h, 0, 9))
            top = np.where(t < -.5, lift, np.where(t > .64, 1.3 + .4 * (lift - 1.3), 1.3))
            out = left & (np.abs(S) <= wide) & (h <= top) & (h >= -deep) & (np.abs(t) <= 1)
            room = left & (np.abs(S) <= wide - 1.2) & (h >= 1.3 - deep) & (np.abs(t) < .965)
            put(out & room, AIR)
            put(out & ~room, hull)
            put(out & ~room & ((np.abs(h) < .55) | (np.abs(h + 3.4) < .5) | (np.abs(h - top) < .6)), dark)
            put(left & (np.abs(S) < .7) & (h < 1 - deep) & (h > -deep - 1.4) & (np.abs(t) < .96), dark)
            deck = out & room
            hatch = (np.abs(S) < 1.6) & (np.abs(U - .14 * L) < 1.6)
            put(deck & (np.abs(h) <= .5) & ~hatch, wood[0]); put(deck & (np.abs(h + D * .55) <= .5) & ~((np.abs(S) < 1.6) & (np.abs(U + .1 * L) < 1.6)), wood[0])
            if castle:
                put(deck & (np.abs(h - 4.4) <= .5) & ((t < -.5) | (t > .64) & (h < 0)), wood[0])
                put(deck & (np.abs(U + .5 * half) < .6) & (h > 0) & (h < 4.5) & ~((np.abs(S) < 1.1) & (h < 3)), dark)
                put(out & ~room & (t < -.95) & (h > 1) & (h < 4) & (np.abs(S) % 3 > 1), "glass")
            if ports: put(out & ~room & (np.abs(h + 1.6) < .6) & (U % 6 < 1.3) & (np.abs(t) < .75), AIR)
        self.solid(F, (-half, -D - 2, -W - 1), (half, lift + 4, W + 1), timbers)
        if cut[1] >= .95: self.rod(F, (half - 3, 3, 0), (half + L * .2, 3 + L * .13, 0), .8, spar)
        for n, tm in enumerate(masts):
            if not cut[0] + .05 < tm < cut[1] - .05: continue
            um, top = tm * half, L * (.62 if n == 1 else .5) * tall
            keep = top * r.f(.25, .6) if n in snapped else top
            self.solid(F, (um - 2, -D, -2), (um + 2, keep, 2), lambda put, U, H, S: put((U - um) ** 2 + S ** 2 < (1.7 if L > 45 else .8) * np.where(H > keep * .7, .55, 1) + .15, spar))
            yards = [y for y in (.36, .64, .9) if y * top < keep]
            for a, y in enumerate(yards):
                w = W * (1.45 - .5 * y)
                self.rod(F, (um + 1, y * top, -w), (um + 1, y * top, w), .5, spar)
                if a + 1 < len(yards) and sail:
                    y0, y1, w1 = y * top, yards[a + 1] * top, w * .86
                    bulge = W * .3

                    def cloth(put, U, H, S):
                        g = noise(r, U.shape, 6, 2)
                        c = np.sin(np.pi * np.clip((H - y0) / (y1 - y0), 0, 1)) * np.cos(np.pi / 2 * np.clip(S / w1, -1, 1))
                        put((np.abs(U - um - 1.6 - bulge * c) < .75) & (np.abs(S) < w1) & (H > y0 + .4) & (H < y1 - .3) & (g > torn * 2 - 1), sail)
                    self.solid(F, (um, y0, -w1), (um + 3 + bulge, y1, w1), cloth)
            if keep == top:
                self.solid(F, (um - 2.6, top * .79, -2.6), (um + 2.6, top * .79 + 1.2, 2.6), lambda put, U, H, S: put(((U - um) ** 2 + S ** 2 < 7) & ((H < top * .79 + .5) | ((U - um) ** 2 + S ** 2 > 3.4)), wood[0]))
            if rig:
                for s in (-1, 1):                              # shrouds, and here and there one that has parted
                    for du in (-3, 3):
                        stop = 1 if r.ch(.6 - torn * .5) else r.f(.3, .7)
                        p, q = np.array(F.at(um, min(keep, top * .78), 0)), np.array(F.at(um + du, 1.5, s * W * .92))
                        self.tube([p, p + (q - p) * stop], .4, "spruce_fence", only=lambda v: is_air[v] | is_fluid[v])
        return F


def hills(v, spots, mat):
    """Drifts of sand or snow: (x, z, radius, height)."""
    for x, z, rad, h in spots:
        for i in range(-rad, rad + 1):
            for k in range(-rad, rad + 1):
                d = math.hypot(i, k) / rad
                if d >= 1: continue
                g = v.ground_at(x + i, z + k)
                for y in range(g + 1, g + 1 + int(round(h * (1 - d * d)))):
                    if v.air(x + i, y, z + k): v.set(x + i, y, z + k, mat)


def tree(v, x, z, w="oak", h=6, y=None):
    y = v.ground_at(x, z) + 1 if y is None else y
    v.ball(x, y + h, z, 2.6, f"{w}_leaves[persistent=true]", ry=2.4, only=lambda a: is_air[a])
    v.box(x, y, z, x, y + h, z, f"{w}_log")


def build(world, ctx, site):
    m = CATALOGUE[site.piece]
    v = Stage(world, ctx, site)
    x, y, z = m.fn(v, ctx.rng)                          # where to stand and stare
    wx, wz = v.world(int(x), int(z))
    site.entrance = (wx, int(y), wz)
    return v.finish(), dict(kind=site.piece)
