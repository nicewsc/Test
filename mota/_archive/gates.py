"""Build the story-gate graph: which switches/variables gate map transfers."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")


def page_cond(pg):
    c = pg.get("cond") or {}
    out = {"switches": [], "variables": []}
    if c.get("switch1_valid"):
        out["switches"].append(c.get("switch1_id"))
    if c.get("switch2_valid"):
        out["switches"].append(c.get("switch2_id"))
    if c.get("variable_valid"):
        out["variables"].append([c.get("variable_id"), c.get("variable_value")])
    return out


def main():
    transfers = []
    setters = {}
    for fn in sorted(os.listdir(MAPS)):
        d = json.load(open(os.path.join(MAPS, fn), encoding="utf-8"))
        mid = d["id"]
        for ev in d["events"].values():
            for pg in ev["pages"]:
                cond = page_cond(pg)
                for c in pg["commands"]:
                    p = c.get("params") or []
                    if c["code"] == 201 and len(p) > 3 and isinstance(p[1], int) and p[1]:
                        transfers.append({
                            "from": mid, "at": [ev["x"], ev["y"]],
                            "to": p[1], "to_at": [p[2], p[3]],
                            "need": cond,
                        })
                    elif c["code"] == 121 and len(p) >= 3 and isinstance(p[0], int) and isinstance(p[1], int):
                        for sw in range(p[0], p[1] + 1):
                            if p[2] == 0:
                                setters.setdefault(sw, []).append({"map": mid, "event": ev["name"],
                                                                   "at": [ev["x"], ev["y"]]})
                    elif c["code"] in (355, 655):
                        s = " ".join(str(x) for x in p)
                        for m in re.finditer(r"switches\[(\d+)\]\s*=\s*true", s):
                            setters.setdefault(int(m.group(1)), []).append(
                                {"map": mid, "event": ev["name"], "at": [ev["x"], ev["y"]],
                                 "via": "script"})
    ce = json.load(open(os.path.join(OUT, "common_events.json"), encoding="utf-8"))
    for cid, ev in ce.items():
        for c in ev["commands"]:
            p = c.get("params") or []
            if c["code"] == 355:
                s = " ".join(str(x) for x in p)
                for m in re.finditer(r"switches\[(\d+)\]\s*=\s*true", s):
                    setters.setdefault(int(m.group(1)), []).append(
                        {"ce": int(cid), "event": ev["name"], "via": "script"})
    gated = [t for t in transfers if t["need"]["switches"] or t["need"]["variables"]]
    json.dump({"transfers": transfers, "setters": {str(k): v for k, v in setters.items()}},
              open(os.path.join(OUT, "gates.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    print("transfers", len(transfers), "gated", len(gated))
    print("switches referenced", len({s for t in gated for s in t["need"]["switches"]}))
    print("switches with known setter", len(setters))
    from collections import Counter
    c = Counter(s for t in gated for s in t["need"]["switches"])
    for sw, n in c.most_common(10):
        where = setters.get(sw, [])
        print("  sw%-4d gated transfers=%-3d setters=%d" % (sw, n, len(where)))


if __name__ == "__main__":
    main()
