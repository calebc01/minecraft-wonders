"""Developer tool: read every book a run placed, and check that none repeats and each great landmark has one book about itself, and that none speaks of another place.

    python tools/books.py WORLD [WORLD...]
"""
import collections, json, math, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from wonders.world import World

GREAT = {"city", "ruins", "hold", "castle", "pit", "fortress", "pyramid", "sky", "tree", "carved", "nether", "strip"}


def text(v):
    """The words in a page, whichever way this version wraps them."""
    if isinstance(v, str):
        try: return text(json.loads(v)) if v[:1] in '{["' else v
        except ValueError: return v
    if isinstance(v, tuple): return text(v[1])
    if isinstance(v, dict): return text(v["raw"]) if "raw" in v else text(v.get("text", "")) + "".join(text(q) for q in (v.get("extra") or []))
    if isinstance(v, list): return "".join(text(q) for q in v)
    return ""


def found(tag, where, out):
    """Collect written books anywhere inside a tag."""
    v = tag[1] if isinstance(tag, tuple) else tag
    if isinstance(v, dict):
        c = v.get("minecraft:written_book_content")
        if c: q = c[1]; out.append((text(q["title"]), text(q["author"]), [text(p) for p in q["pages"][1][1]], where)); return
        for k in v.values(): found(k, where, out)
    elif isinstance(v, list):
        for k in v: found(k, where, out)
    elif isinstance(v, tuple): found(v, where, out)


if __name__ == "__main__":
    bad = False
    for path in sys.argv[1:]:
        run = json.load(open(os.path.join(path, "wonders.json")))["runs"][-1]; w = World(path, lambda *_: 0); B = []
        boxes = run["boxes"]; cells = {(x, z) for b in boxes for x in range(b[0] >> 4, (b[2] >> 4) + 1) for z in range(b[1] >> 4, (b[3] >> 4) + 1)}
        for x, z in sorted(cells):
            for e in w.chunk(x, z)["block_entities"][1][1]: found(e, (e["x"][1], e["y"][1], e["z"][1]), B)
        near = lambda p: min(run["sites"], key=lambda s: (s["entrance"][0] - p[0]) ** 2 + (s["entrance"][2] - p[2]) ** 2)
        own = {s["book"] for s in run["sites"] if s.get("book")}; clue = [b for b in B if b[0] in own]
        names = {re.sub("^the ", "", s["name"]) for s in run["sites"]}
        stray = [(b[0], n) for b in B for n in names if any(n in p for p in b[2]) and not any(re.sub("^the ", "", s["name"]) == n and math.dist(s["entrance"][::2], b[3][::2]) < 420 for s in run["sites"])]
        stray += [(b[0], "coordinates") for b in B if any(re.search(r"X -?\d+, Z -?\d+", p) for p in b[2])]
        many = lambda n: [k[:60] for k, c in collections.Counter(n).items() if c > 1 and k]
        great = [s for s in run["sites"] if s["kind"] in GREAT]
        # A clue book belongs to the great site whose box it lies in; boxes can overlap, so count both ways.
        def inside(s, b): q = next(q for q in boxes if q[0] <= s["entrance"][0] <= q[2] and q[1] <= s["entrance"][2] <= q[3]); return q[0] <= b[3][0] <= q[2] and q[1] <= b[3][2] <= q[3]
        odd = {s["name"]: n for s in great for n in [sum(inside(s, b) for b in clue)] if n != 1}
        rep = {"titles": many(b[0] for b in B), "openings": many(b[2][0].split("\n\n")[0] for b in B), "pages": many(p for b in B for p in b[2])}
        blank = sum(not any(p.strip() for p in b[2]) for b in B); brace = sum("{" in p for b in B for p in b[2])
        marvels = [s for s in run["sites"] if s["kind"] == "marvel"]
        print(f"{os.path.basename(path)}: {len(B)} books, {len(clue)} books about the place for {len(great)} great landmarks, not exactly one: {odd or 'none'}; repeated {rep}; blank {blank}; unfilled {brace}; naming another place {stray or 'none'}")
        print(f"   marvels {len(marvels)}, repeated {many(s['info']['kind'] for s in marvels) or 'none'}")
        bad |= any(rep.values()) or bool(blank or brace or stray)
    sys.exit(bad)
