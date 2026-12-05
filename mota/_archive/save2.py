"""Save reader built on the rubymarshal library (handles all chunks)."""
import gzip
import sys
import zlib

from rubymarshal.reader import loads


def chunks(path):
    data = gzip.decompress(open(path, "rb").read())
    i = 0
    while True:
        j = data.find(b"\x78\x9c", i)
        if j < 0:
            return
        i = j + 1
        try:
            yield loads(zlib.decompress(data[j:]))
        except Exception:
            continue


def attrs_of(o):
    a = getattr(o, "attributes", None)
    if isinstance(a, dict):
        return {str(k).lstrip("@"): v for k, v in a.items()}
    a = getattr(o, "attrs", None)
    return a if isinstance(a, dict) else None


def walk(o, seen=None):
    seen = seen or set()
    if id(o) in seen:
        return
    seen.add(id(o))
    yield o
    a = attrs_of(o)
    if a:
        for v in a.values():
            yield from walk(v, seen)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, seen)
    elif isinstance(o, dict):
        for v in o.values():
            yield from walk(v, seen)


def parse(path):
    res = {"map_id": None, "pos": None, "gold": None, "actor": None,
           "switches": None, "variables": None, "items": None, "weapons": None, "armors": None}
    for ch in chunks(path):
        for o in walk(ch):
            a = attrs_of(o)
            if not a:
                continue
            if res["map_id"] is None and "map_id" in a:
                res["map_id"] = a["map_id"]
            if res["pos"] is None and "real_x" in a:
                res["pos"] = (int(a.get("x", 0)), int(a.get("y", 0)))
            if res["gold"] is None and "gold" in a:
                res["gold"] = a["gold"]
            if res["actor"] is None and "actor_id" in a and "level" in a:
                res["actor"] = a
            cls = getattr(o, "ruby_class_name", "")
            if res["switches"] is None and cls == "Game_Switches" and isinstance(a.get("data"), list):
                res["switches"] = a["data"]
            if res["variables"] is None and cls == "Game_Variables" and isinstance(a.get("data"), list):
                res["variables"] = a["data"]
            if res["switches"] is None and isinstance(a.get("switches"), list):
                res["switches"] = a["switches"]
            if res["variables"] is None and isinstance(a.get("variables"), list):
                res["variables"] = a["variables"]
            if res["items"] is None and isinstance(a.get("items"), list):
                res["items"] = a["items"]
            if res["weapons"] is None and isinstance(a.get("weapons"), list):
                res["weapons"] = a["weapons"]
            if res["armors"] is None and isinstance(a.get("armors"), list):
                res["armors"] = a["armors"]
    return res


if __name__ == "__main__":
    p = sys.argv[1]
    s = parse(p)
    print("map", s["map_id"], "pos", s["pos"], "gold", s["gold"])
    a = s["actor"] or {}
    keys = ["actor_id", "level", "exp", "hp", "sp", "maxhp", "maxsp", "str", "dex", "agi", "int", "equip"]
    print("actor", {k: a.get(k) for k in keys if k in a})
    for k in ("items", "weapons", "armors"):
        v = s[k]
        if v:
            print(k, len(v), v[:8])
    sw = s["switches"] or []
    on = [i for i, v in enumerate(sw) if v]
    print("switches on", len(on), "first", on[:15])
