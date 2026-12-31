"""Anvil region (.mca) files."""
import gzip
import os
import struct
import time
import zlib
import numpy as np


class Region:
    """Whole region held in memory; :meth:`save` rewrites it atomically."""

    def __init__(self, path):
        self.path = path
        m = os.path.basename(path).split(".")
        self.rx, self.rz = int(m[1]), int(m[2])
        self.data = b""                              # a missing file is an empty region
        if os.path.exists(path):
            with open(path, "rb") as fh:
                self.data = fh.read()
        self.new = {}
        if len(self.data) >= 8192:
            self.loc = np.frombuffer(self.data, ">u4", 1024)
            self.stamp = np.frombuffer(self.data, ">u4", 1024, 4096).copy()
        else:
            self.loc = np.zeros(1024, ">u4")
            self.stamp = np.zeros(1024, ">u4")

    def indices(self):
        return np.nonzero(self.loc)[0].tolist()

    def _mcc(self, i):
        return os.path.join(os.path.dirname(self.path),
                            f"c.{self.rx * 32 + i % 32}.{self.rz * 32 + i // 32}.mcc")

    def _blob(self, i):
        off = int(self.loc[i] >> 8) * 4096
        if off == 0 or off + 5 > len(self.data):
            return None
        n = struct.unpack_from(">I", self.data, off)[0]
        if n < 1 or off + 4 + n > len(self.data):
            return None
        return self.data[off:off + 4 + n]

    def read(self, i):
        """Uncompressed chunk NBT bytes, or None."""
        blob = self._blob(i)
        if blob is None:
            return None
        kind, body = blob[4], blob[5:]
        if kind & 128:
            with open(self._mcc(i), "rb") as fh:
                body = fh.read()
            kind &= 127
        if kind == 2:
            return zlib.decompress(body)
        if kind == 1:
            return gzip.decompress(body)
        if kind == 3:
            return bytes(body)
        raise ValueError(f"unsupported chunk compression {kind} (LZ4 worlds are not supported)")

    def write(self, i, raw):
        self.new[i] = zlib.compress(raw, 6)

    def save(self):
        if not self.new:
            return
        head, stamps = bytearray(4096), self.stamp.copy()
        body, pos, drop = [], 2, []
        for i in range(1024):
            if i in self.new:
                z = self.new[i]
                if len(z) + 5 > 255 * 4096:        # oversized chunks live in a side file
                    with open(self._mcc(i), "wb") as fh:
                        fh.write(z)
                    blob = struct.pack(">IB", 1, 130)
                else:
                    blob = struct.pack(">IB", len(z) + 1, 2) + z
                    drop.append(self._mcc(i))
                stamps[i] = int(time.time())
            else:
                blob = self._blob(i)
                if blob is None:
                    continue
            n = (len(blob) + 4095) // 4096
            struct.pack_into(">I", head, i * 4, (pos << 8) | n)
            body.append(blob.ljust(n * 4096, b"\0"))
            pos += n
        tmp = self.path + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(head)
            fh.write(stamps.tobytes())
            fh.writelines(body)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)
        for p in drop:
            if os.path.exists(p):
                os.remove(p)
