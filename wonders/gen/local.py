"""A window onto the world turned so that +z always points out of the mountain (or wherever the site faces)."""
import numpy as np
from ..blocks import AIR, B, is_air, is_ground
from ..voxel import Vox
from ..world import HEIGHT, YMIN, Canvas


class Local(Vox):
    """Terrain around a site in the site's own frame. Draw on it, then call finish()."""

    def __init__(self, world, rng, site, M):
        self.c, self.site, self.M, self.turn = Canvas(world, rng, site.x - M, site.z - M, site.x + M, site.z + M), site, M, site.rot
        n, i, k = 2 * M + 1, site.x - M - self.c.o[0], site.z - M - self.c.o[2]
        g = self.c.ground()[i:i + n, k:k + n]
        q = Vox(rng, 0, YMIN, 0, n - 1, YMIN + HEIGHT - 1, n - 1, self.c.arr[i:i + n, :, k:k + n].copy())
        for _ in range((4 - self.turn) % 4): g = g.T[::-1]
        super().__init__(rng, -M, YMIN, -M, M, YMIN + HEIGHT - 1, M, q.rotated((4 - self.turn) % 4).arr)
        self.g, self.was = g.copy(), self.arr.copy()

    def world(self, x, z):
        a, b = {0: (x, z), 1: (-z, x), 2: (-x, -z), 3: (z, -x)}[self.turn]
        return self.site.x + a, self.site.z + b

    def ground_at(self, x, z):
        M = self.M
        return int(self.g[min(max(x, -M), M) + M, min(max(z, -M), M) + M])

    def heights(self, x0, z0, x1, z1):
        M = self.M
        return self.g[max(0, x0 + M):x1 + M + 1, max(0, z0 + M):z1 + M + 1]

    def guarded(self, x0, y0, z0, x1, y1, z1):
        """Does the box touch anything that must be left alone, such as a player's build or one of the game's own structures?"""
        w, (a, b), (c, d) = self.c.w, self.world(x0, z0), self.world(x1, z1)
        i0, i1 = sorted(((a >> 4) - w.c0[0], (c >> 4) - w.c0[0])); k0, k1 = sorted(((b >> 4) - w.c0[1], (d >> 4) - w.c0[1]))
        return bool(w.prot[i0:i1 + 1, k0:k1 + 1, max(0, (y0 - YMIN) >> 4):((y1 - YMIN) >> 4) + 1].any())

    def outdoors(self, x, y, z):
        return y > self.ground_at(x, z) and self.air(x, y, z)

    def line_with(self, x0, y0, z0, x1, y1, z1, mat):
        """Wall up whatever is not solid in the box: open sky, caves, water."""
        self.box(x0, y0, z0, x1, y1, z1, mat, only=lambda a: ~is_ground[a])

    def finish(self):
        p = Vox(self.rng, *self.o, *self.hi, np.where(self.arr == self.was, 0, self.arr).astype(np.uint16))
        p.be, p.ticks = self.be, self.ticks
        self.c.stamp(p, self.site.x - self.M, 0, self.site.z - self.M, self.turn)
        return self.c.commit()
