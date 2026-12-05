"""Extract per-map event trigger/priority flags for reachability checks."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm

GAME = r"C:\Users\wsc\Desktop\永不复苏2.0正式版"
OUT = os.path.join(HERE, "out", "event_flags.json")


def main():
    res = {}
    for f in sorted(glob.glob(os.path.join(GAME, "Data", "Map[0-9]*.rxdata"))):
        mid = int(os.path.basename(f)[3:6])
        try:
            d = rm.load(f)
        except Exception:
            continue
        evs = d.attrs.get("events") or {}
        items = evs.items() if isinstance(evs, dict) else list(enumerate(evs.data))
        flags = {}
        for idx, ev in items:
            if not ev:
                continue
            x = ev.attrs.get("x")
            y = ev.attrs.get("y")
            pages = ev.attrs.get("pages") or []
            if not pages:
                continue
            pg = pages[0]
            flags["%d,%d" % (x, y)] = {
                "trigger": pg.attrs.get("trigger"),
                "through": pg.attrs.get("through"),
                "priority": pg.attrs.get("priority"),
                "name": str(ev.attrs.get("name")),
            }
        res[str(mid)] = flags
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print("maps", len(res))


if __name__ == "__main__":
    main()
