"""Parse parameter tags out of skill names (e.g. 寒霜攻击:a:1)."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
TAG = re.compile(r"^([A-Za-z])(-?\d+(?:\.\d+)?)$")


def parse(name):
    parts = str(name).split(":")
    base = parts[0]
    params = []
    tags = {}
    for p in parts[1:]:
        m = TAG.match(p)
        if m:
            tags[m.group(1)] = float(m.group(2))
        elif re.match(r"^-?\d+(\.\d+)?$", p):
            params.append(float(p))
        else:
            params.append(p)
    return base, params, tags


def main():
    out = {}
    for i, s in enumerate(DB["Skills"]):
        if not s:
            continue
        base, params, tags = parse(s.get("name", ""))
        out[str(i)] = {"name": base, "raw": str(s.get("name")),
                       "sp": s.get("sp_cost") or 0,
                       "atk_f": s.get("atk_f"), "str_f": s.get("str_f"),
                       "power": s.get("power"), "params": params, "tags": tags}
    json.dump(out, open(os.path.join(OUT, "skills_params.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("skills", len(out))
    for k in list(out)[:8]:
        v = out[k]
        print(" ", k, v["name"][:12], "sp", v["sp"], "params", v["params"], "tags", v["tags"])


if __name__ == "__main__":
    main()
