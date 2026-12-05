"""Parse a game save file into usable state."""
import gzip
import sys
import zlib

import rmarshal as rm


def chunks(path):
    data = gzip.decompress(open(path, "rb").read())
    i = 0
    while True:
        j = data.find(b"\x78\x9c", i)
        if j < 0:
            return
        i = j + 1
        try:
            yield rm.loads(zlib.decompress(data[j:]))
        except Exception:
            continue


def walk(o, seen=None):
    seen = seen or set()
    if id(o) in seen:
        return
    seen.add(id(o))
    yield o
    for v in (o.attrs.values() if hasattr(o, "attrs") else
              (o if isinstance(o, list) else []) if isinstance(o, list) else
              (o.values() if isinstance(o, dict) else [])):
        yield from walk(v, seen)


def parse(path):
    out = {"switches": None, "variables": None, "party": None, "actor": None,
           "map_id": None, "pos": None}
    for ch in chunks(path):
        for o in walk(ch):
            a = getattr(o, "attrs", None)
            if not a:
                continue
            if out["map_id"] is None and "map_id" in a:
                out["map_id"] = a["map_id"]
            if out["pos"] is None and "real_x" in a:
                out["pos"] = (int(a.get("x", 0)), int(a.get("y", 0)))
            if out["switches"] is None and "switches" in a and isinstance(a["switches"], list):
                out["switches"] = a["switches"]
            if out["variables"] is None and "variables" in a and isinstance(a["variables"], list):
                out["variables"] = a["variables"]
            if out["actor"] is None and "actor_id" in a and "level" in a:
                out["actor"] = a
            if out["party"] is None and "gold" in a:
                out["party"] = a
    return out


if __name__ == "__main__":
    p = sys.argv[1]
    s = parse(p)
    print("map", s["map_id"], "pos", s["pos"])
    pty = s["party"] or {}
    print("gold", pty.get("gold"))
    for k in ("items", "weapons", "armors"):
        v = pty.get(k)
        if v:
            print(k, len(v), "first", [x for x in v[:6]])
    a = s["actor"] or {}
    print("actor", {k: a.get(k) for k in ("actor_id", "level", "exp", "hp", "sp", "equip") if k in a})
    sw = s["switches"] or []
    on = [i for i, v in enumerate(sw) if v]
    print("switches on", len(on), "first", on[:20])
    print("switch107", sw[107] if len(sw) > 107 else None)
