"""Monster mix per chapter (frequency across the chapter's maps)."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
MAPS = os.path.join(OUT, "maps")


def story_maps():
    import avail2
    return avail2.story_maps()


def chapter_monsters(chapter, limit=None):
    order = story_maps()[: (limit or chapter * 25)]
    counts = {}
    for mid in order:
        p = os.path.join(MAPS, "%03d.json" % mid)
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        for e in d["events"].values():
            m = re.match(r"怪物(\d+)", e["name"])
            if m:
                eid = int(m.group(1))
                counts[eid] = counts.get(eid, 0) + 1
    # expand by frequency, cap the list so scoring stays fast
    out = []
    for eid, n in counts.items():
        out.extend([eid] * min(n, 6))
    return out[:300]
