"""Parse Monster.set() stat overrides from the attribute extension script."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm

SCRIPTS = os.path.join(HERE, "out", "scripts")
GAME = r"C:\Users\wsc\Desktop\永不复苏2.0正式版"
OUT = os.path.join(HERE, "out", "enemy_overrides.json")

PAT = re.compile(r"^\s*set\(\s*(\d+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)\s*(?:,\s*([0-9.]+))?")


def main():
    src = os.path.join(SCRIPTS, "1212556_怪物属性拓展.rb")
    if not os.path.exists(src):
        # fall back to raw scripts rxdata
        data = rm.load(os.path.join(GAME, "Data", "Scripts.rxdata"))
        text = ""
        for entry in data:
            if isinstance(entry, list) and len(entry) >= 3 and "怪物属性拓展" in str(entry[1]):
                import zlib
                text = zlib.decompress(entry[2]).decode("utf-8", "replace")
                break
    else:
        text = open(src, encoding="utf-8", errors="replace").read()

    res = {}
    for line in text.splitlines():
        m = PAT.match(line)
        if not m:
            continue
        eid = int(m.group(1))
        hp, atk, pdef, spd = (float(m.group(i)) for i in range(2, 6))
        armor = float(m.group(6)) if m.group(6) else 0.0
        res[str(eid)] = {
            "maxhp": int(hp),
            "atk": int(atk),
            "pdef": int(pdef),
            "atkspeed": spd,
            "armor": armor,
        }
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print("overrides", len(res))
    for k in list(res)[:3]:
        print(k, res[k])


if __name__ == "__main__":
    main()
