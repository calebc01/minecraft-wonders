"""Violence done to great places: the craters of fallen stars."""
import math
import numpy as np
from scipy import ndimage as ndi
from ..blocks import AIR, B, is_air, is_fluid
from ..voxel import Mix, noise

SCORCH = Mix("blackstone*4 basalt*2 smooth_basalt*3 tuff*2 cobbled_deepslate*3 coarse_dirt*2 magma_block*.5")
RIM = Mix("coarse_dirt*4 cobblestone*3 tuff*2 blackstone stone*2 cobbled_deepslate")
IRON = Mix("raw_iron_block*3 obsidian*4 crying_obsidian*2 magma_block*2 ancient_debris*.25")


def crater(c, ctx, x, z, G, R, g):
    """Blast a bowl of radius *R* at ground level *G*, shear off what stood around it, and leave the star at the bottom."""
    r = ctx.rng
    k = int(R * 2.6)
    x0, x1, z0, z1 = max(c.o[0], x - k), min(c.hi[0], x + k), max(c.o[2], z - k), min(c.hi[2], z + k)
    i0, j0 = x0 - c.o[0], z0 - c.o[2]
    X, Z = np.ogrid[x0:x1 + 1, z0:z1 + 1]
    d = np.hypot(X - x, Z - z)
    n = noise(r, d.shape, 9, 2)
    d = d * (1 + .13 * n)                              # ragged edge
    deep = R * .55
    gr = np.maximum(g[i0:i0 + d.shape[0], j0:j0 + d.shape[1]], G - 8)
    ylo, yhi = int(G - deep - 8), min(c.hi[1], G + 130)
    a = c.arr[i0:i0 + d.shape[0], ylo - c.o[1]:yhi - c.o[1] + 1, j0:j0 + d.shape[1]]
    Y = np.arange(ylo, yhi + 1)[None, :, None]
    D, N = d[:, None, :], n[:, None, :]
    before = len(c.be)
    bowl = G - deep * np.maximum(0, 1 - (D / R) ** 2)
    inside = D < R
    a[inside & (Y > bowl)] = AIR
    # Everything standing nearby is sheared along a rising cone, so towers far out lose only their tops.
    a[(D >= R) & (D < R * 2.4) & (Y > G + 2 + np.maximum(0, (D - R) * 1.7 * (1 + .8 * N)))] = AIR
    crust = inside & (Y <= bowl) & (Y > bowl - 3) & ~is_air[a]
    a[crust] = SCORCH.sample(r, int(crust.sum()))
    top = np.maximum(gr[:, None, :], G - 1)
    lip = (D >= R - 1) & (D < R + 7) & (Y >= G - 1) & (Y <= top + 3.4 * (1 - np.abs(D - R - 1.5) / 6) + N) & is_air[a]
    a[lip] = RIM.sample(r, int(lip.sum()))
    # Whatever is no longer held up comes down.
    solid = ~is_air[a] & ~is_fluid[a]
    lab, m = ndi.label(solid)
    held = np.zeros(m + 1, bool)
    for face in (lab[:, 0], lab[0], lab[-1], lab[:, :, 0], lab[:, :, -1]): held[np.unique(face)] = True
    a[solid & ~held[lab]] = AIR
    # Debris thrown outwards.
    for _ in range(int(R * 3)):
        t, q = r.f(0, 6.283), R * r.f(1.0, 2.3)
        px, pz = x + int(math.cos(t) * q), z + int(math.sin(t) * q)
        y = next((yy for yy in range(G + 8, G - 10, -1) if not c.air(px, yy, pz)), None)
        if y is not None and c.inside(px, y, pz) and y < G + 8 and c.air(px, y + 1, pz):
            c.set(px, y + 1, pz, RIM)
            if r.ch(.4): c.set(px, y, pz, SCORCH)
    # The star itself, with something glittering in its heart.
    b = int(G - deep)
    s = r.i(2, 3)
    c.where((x - s, b - 1, z - s, x + s, b + s + 1, z + s), lambda X_, Y_, Z_: (X_ - x) ** 2 + (Y_ - b) ** 2 + (Z_ - z) ** 2 <= (s + .4) ** 2, IRON)
    c.cyl(x, z, s + 3, b - 2, b, "magma_block", s, only=lambda q: ~is_air[q])
    ctx.hoard(c, x, b, z, "south")
    lost = [k_ for k_ in c.be if c.air(*k_)]
    for k_ in lost: del c.be[k_]
    ctx.secret = "star"
    return dict(x=x, z=z, across=int(2 * R), depth=int(deep))
