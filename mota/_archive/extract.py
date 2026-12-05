"""Extract the RPG Maker XP data we need into compact JSON."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm

DATA = r"C:\Users\wsc\Desktop\永不复苏2.0正式版\Data"
OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")


def text(v):
    return str(v) if v is not None else ""



def san(v, seen=None):
    seen = seen if seen is not None else set()
    if isinstance(v, (rm.RObj, rm.Table, rm.RColor)):
        return {"__cls__": getattr(v, "cls", type(v).__name__)}
    if isinstance(v, (list, dict)):
        if id(v) in seen:
            return None
        seen.add(id(v))
        if isinstance(v, list):
            return [san(x, seen) for x in v]
        return {str(k): san(x, seen) for k, x in v.items()}
    if isinstance(v, rm.RStr):
        return str(v)
    if isinstance(v, (bytes, bytearray)):
        return v.hex()
    return v


def cmd_list(cmds):
    res = []
    for c in cmds or []:
        params = []
        for p in c.attrs.get("parameters") or []:
            if isinstance(p, rm.RObj):
                params.append({"__cls__": p.cls})
            elif isinstance(p, rm.Table):
                params.append({"__table__": True})
            elif isinstance(p, list):
                params.append([text(x) if isinstance(x, rm.RStr) else x for x in p])
            elif isinstance(p, rm.RStr):
                params.append(text(p))
            elif isinstance(p, float):
                params.append(p)
            else:
                params.append(p)
        res.append({"code": c.attrs.get("code"), "params": params})
    return res


def main():
    os.makedirs(MAPS, exist_ok=True)
    infos = rm.load(os.path.join(DATA, "MapInfos.rxdata"))
    names = {}
    for i, m in (infos.items() if isinstance(infos, dict) else enumerate(infos)):
        if m and hasattr(m, "attrs"):
            names[i] = text(m.attrs.get("name"))

    maps = {}
    for fn in sorted(os.listdir(DATA)):
        if not (fn.startswith("Map") and fn.endswith(".rxdata")) or fn == "MapInfos.rxdata":
            continue
        try:
            mid = int(fn[3:-7])
        except ValueError:
            continue
        m = rm.load(os.path.join(DATA, fn))
        events = {}
        for eid, ev in (m.attrs.get("events") or {}).items():
            if not ev:
                continue
            pages = []
            for pg in ev.attrs.get("pages") or []:
                cond = pg.attrs.get("condition")
                cond_d = {k: san(v) for k, v in cond.attrs.items()} if hasattr(cond, "attrs") else {}
                pages.append({
                    "cond": cond_d,
                    "commands": cmd_list(pg.attrs.get("list") or []),
                })
            events[str(eid)] = {
                "name": text(ev.attrs.get("name")),
                "x": ev.attrs.get("x"),
                "y": ev.attrs.get("y"),
                "tile_id": ev.attrs.get("tile_id") or 0,
                "pages": pages,
            }
        tbl = m.attrs.get("data")
        tiles = list(tbl.data) if isinstance(tbl, rm.Table) else []
        data = {"id": mid, "name": names.get(mid, ""), "w": m.attrs.get("width"),
                "h": m.attrs.get("height"), "tileset": m.attrs.get("tileset_id"),
                "tiles": tiles, "events": events}
        maps[mid] = data
    for mid, d in maps.items():
        json.dump(san(d), open(os.path.join(MAPS, "%03d.json" % mid), "w", encoding="utf-8"),
                  ensure_ascii=False, default=san)
    print("maps", len(maps))

    ce = rm.load(os.path.join(DATA, "CommonEvents.rxdata"))
    common = {}
    for i, c in enumerate(ce):
        if not c:
            continue
        common[i] = {"name": text(c.attrs.get("name")),
                     "trigger": c.attrs.get("trigger"),
                     "switch_id": c.attrs.get("switch_id"),
                     "commands": cmd_list(c.attrs.get("list") or [])}
    json.dump(san(common), open(os.path.join(OUT, "common_events.json"), "w", encoding="utf-8"),
              ensure_ascii=False, default=san)
    print("common events", len(common))

    db = {}
    for fn, key in [("Enemies", "Enemies"), ("Items", "Items"), ("Weapons", "Weapons"),
                    ("Armors", "Armors"), ("Skills", "Skills"), ("States", "States")]:
        arr = rm.load(os.path.join(DATA, fn + ".rxdata"))
        rows = []
        for o in arr:
            if not o:
                rows.append(None)
                continue
            a = {k: san(v) for k, v in o.attrs.items()}
            a["name"] = text(a.get("name"))
            rows.append(a)
        db[key] = rows
    json.dump(san(db), open(os.path.join(OUT, "database.json"), "w", encoding="utf-8"),
              ensure_ascii=False, default=san)
    print("db keys", list(db))

    tiles = rm.load(os.path.join(DATA, "Tilesets.rxdata"))
    ts = {}
    for t in tiles:
        if t:
            a = {k: san(v) for k, v in t.attrs.items()}
            a["name"] = text(a.get("name"))
            ts[a.get("id")] = a
    json.dump(san(ts), open(os.path.join(OUT, "tilesets.json"), "w", encoding="utf-8"),
              ensure_ascii=False, default=san)
    print("tilesets", len(ts))


if __name__ == "__main__":
    main()
