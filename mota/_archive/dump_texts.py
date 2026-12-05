"""Dump every 401 (show text) line from maps and common events."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm

GAME = r"C:\Users\wsc\Desktop\永不复苏2.0正式版"
OUT = os.path.join(HERE, "out", "all_texts.md")


def texts_in(events, label, out):
    items = events.items() if isinstance(events, dict) else list(enumerate(events.data))
    for idx, ev in items:
        if not ev:
            continue
        name = str(ev.attrs.get("name"))
        block = []
        for pg in ev.attrs.get("pages") or []:
            for c in pg.attrs.get("list") or []:
                if c.attrs.get("code") == 401:
                    block.append(str(c.attrs.get("parameters")[0]))
        if block:
            out.append("### %s %s %s" % (label, idx, name))
            out.extend(block)
            out.append("")


def main():
    out = ["# 全部文本", ""]
    for f in sorted(glob.glob(os.path.join(GAME, "Data", "Map[0-9]*.rxdata"))):
        try:
            d = rm.load(f)
            evs = d.attrs.get("events")
            if evs:
                texts_in(evs, os.path.basename(f), out)
        except Exception:
            pass
    ce = os.path.join(GAME, "Data", "CommonEvents.rxdata")
    if os.path.exists(ce):
        try:
            data = rm.load(ce)
            texts_in(data, "CommonEvents", out)
        except Exception:
            pass
    open(OUT, "w", encoding="utf-8").write("\n".join(out))
    print("lines", len(out))


if __name__ == "__main__":
    main()
