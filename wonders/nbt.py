"""Minimal, lossless NBT reader/writer.

A tag is a ``(type, value)`` tuple.  Compounds hold ``{name: tag}``, lists hold
``(item_type, [values])`` and the three array types hold big-endian numpy arrays.
"""
import struct
import numpy as np

BYTE, SHORT, INT, LONG, FLOAT, DOUBLE, BYTES, STRING, LIST, COMPOUND, INTS, LONGS = range(1, 13)
_FMT = {1: struct.Struct(">b"), 2: struct.Struct(">h"), 3: struct.Struct(">i"),
        4: struct.Struct(">q"), 5: struct.Struct(">f"), 6: struct.Struct(">d")}
_ARR = {7: (">i1", 1), 11: (">i4", 4), 12: (">i8", 8)}
_I = _FMT[3]
_H = struct.Struct(">H")


def _read(d, t, p):
    if t == 10:
        out = {}
        while True:
            it = d[p]
            if it == 0:
                return out, p + 1
            n = _H.unpack_from(d, p + 1)[0]
            p += 3
            k = d[p:p + n]
            v, p = _read(d, it, p + n)
            out[k.decode("utf-8", "surrogatepass")] = (it, v)
    if t == 8:
        n = _H.unpack_from(d, p)[0]
        # Kept as raw bytes when it is not plain UTF-8 (Java uses "modified UTF-8").
        raw = d[p + 2:p + 2 + n]
        try:
            return raw.decode("utf-8"), p + 2 + n
        except UnicodeDecodeError:
            return bytes(raw), p + 2 + n
    if t in _FMT:
        f = _FMT[t]
        return f.unpack_from(d, p)[0], p + f.size
    if t == 9:
        it, n = d[p], _I.unpack_from(d, p + 1)[0]
        p += 5
        items = []
        for _ in range(n):
            v, p = _read(d, it, p)
            items.append(v)
        return (it, items), p
    if t in _ARR:
        dt, s = _ARR[t]
        n = _I.unpack_from(d, p)[0]
        return np.frombuffer(d, dt, n, p + 4), p + 4 + n * s
    raise ValueError(f"bad NBT tag type {t}")


def loads(data):
    """Parse a document, returning the root compound's dict."""
    data = bytes(data)
    if data[0] != 10:
        raise ValueError("NBT root is not a compound")
    n = _H.unpack_from(data, 1)[0]
    return _read(data, 10, 3 + n)[0]


def _wstr(o, s):
    b = s if isinstance(s, bytes) else s.encode("utf-8", "surrogatepass")
    o += _H.pack(len(b))
    o += b


def _write(o, t, v):
    if t == 10:
        for k, (it, x) in v.items():
            o.append(it)
            _wstr(o, k)
            _write(o, it, x)
        o.append(0)
    elif t == 8:
        _wstr(o, v)
    elif t in _FMT:
        o += _FMT[t].pack(v)
    elif t == 9:
        it, items = v
        o.append(it if items else 0)
        o += _I.pack(len(items))
        for x in items:
            _write(o, it, x)
    else:
        a = np.asarray(v).astype(_ARR[t][0])
        o += _I.pack(a.size)
        o += a.tobytes()


def dumps(root):
    o = bytearray(b"\x0a\x00\x00")
    _write(o, 10, root)
    return bytes(o)


# Constructors, so generators can write NBT tersely.
def b(v): return (BYTE, int(v))
def sh(v): return (SHORT, int(v))
def i(v): return (INT, int(v))
def l(v): return (LONG, int(v))
def f(v): return (FLOAT, float(v))
def s(v): return (STRING, v)
def c(**kw): return (COMPOUND, kw)
def d(m): return (COMPOUND, m)
def lst(t, items): return (LIST, (t, list(items)))


def get(root, *path, default=None):
    """Walk nested compounds and return the bare value."""
    cur = root
    for k in path:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k][1]
    return cur
