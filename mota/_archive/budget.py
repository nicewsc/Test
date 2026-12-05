"""Cumulative key budget along a map order."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
KEYS = json.load(open(os.path.join(OUT, "keys.json"), encoding="utf-8"))
CHAIN = [7, 9, 10, 12, 11, 15, 58, 13, 14, 17]


def main():
    cur = {"黄": 5, "蓝": 1, "红": 0, "绿": 0}
    print("%-5s %-12s %-22s %-22s %s" % ("图", "名称", "本图可得", "本图门消耗", "结余"))
    for mid in CHAIN:
        r = KEYS.get(str(mid))
        g = r["g"] if r else {"黄": 0, "蓝": 0, "红": 0, "绿": 0}
        d = r["d"] if r else {"黄": 0, "蓝": 0, "红": 0, "绿": 0}
        for c in cur:
            cur[c] += g[c] - d[c]
        print("%-5d %-12s %-22s %-22s %s" % (
            mid, (r["name"] if r else "")[:10],
            " ".join("%s+%d" % (k, v) for k, v in g.items() if v),
            " ".join("%s-%d" % (k, v) for k, v in d.items() if v),
            " ".join("%s%d" % (k, v) for k, v in cur.items())))


if __name__ == "__main__":
    main()
