"""Dump tileset priorities for passability checks."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm

DATA = r"C:\Users\wsc\Desktop\永不复苏2.0正式版\Data"
OUT = os.path.join(HERE, "out")


def main():
    arr = rm.load(os.path.join(DATA, "Tilesets.rxdata"))
    out = {}
    for t in arr:
        if not t:
            continue
        a = t.attrs
        pr = a.get("priorities")
        out[a.get("id")] = {
            "name": str(a.get("name")),
            "priorities": list(pr.data) if isinstance(pr, rm.Table) else [],
        }
    json.dump(out, open(os.path.join(OUT, "priorities.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    print("tilesets", len(out))


if __name__ == "__main__":
    main()
