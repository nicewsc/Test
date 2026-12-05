"""Build a monster-skill effect table from element_ranks + skill names."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm

OUT = os.path.join(HERE, "out")
DATA = r"C:\Users\wsc\Desktop\永不复苏2.0正式版\Data"

CATS = [
    ("腐蚀毒素", "poison"), ("毒素", "poison"), ("中毒", "poison"),
    ("寒霜攻击", "frost"), ("寒霜", "frost"), ("冰", "frost"),
    ("亡灵协同", "undead_hp"), ("协同", "undead_hp"),
    ("上位威压", "suppress"), ("威压", "suppress"),
    ("嗜血", "leech"), ("吸血", "leech"),
    ("闪避", "evade"), ("精准", "acc"),
    ("轰雷", "thunder"),
]


def tag_params(name):
    parts = name.split(":")
    tags = {}
    for p in parts[1:]:
        m = re.match(r"^([A-Za-z])(-?\d+(?:\.\d+)?)$", p)
        if m:
            tags[m.group(1)] = float(m.group(2))
    return tags


def main():
    S = rm.load(os.path.join(DATA, "Skills.rxdata"))
    E = rm.load(os.path.join(DATA, "Enemies.rxdata"))
    effects = {}
    for s in S:
        if not s:
            continue
        sid = s.attrs.get("id")
        name = str(s.attrs.get("name") or "")
        cat = None
        for key, c in CATS:
            if name.startswith(key):
                cat = c
                break
        effects[str(sid)] = {"name": name.split(":")[0], "raw": name,
                             "category": cat, "params": tag_params(name)}
    enemy_skills = {}
    for e in E:
        if not e:
            continue
        er = e.attrs.get("element_ranks")
        ids = []
        if isinstance(er, rm.Table):
            for q in range(1, er.x):
                if er.data[q] == 1:
                    ids.append(q)
        enemy_skills[str(e.attrs.get("id"))] = ids
    json.dump(effects, open(os.path.join(OUT, "skill_effects.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(enemy_skills, open(os.path.join(OUT, "enemy_skills.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    withcat = sum(1 for v in effects.values() if v["category"])
    print("skills", len(effects), "categorised", withcat)
    seen = {}
    for eid, ids in enemy_skills.items():
        for i in ids:
            cat = effects.get(str(i), {}).get("category")
            if cat:
                seen.setdefault(cat, 0)
                seen[cat] += 1
    print("enemy-skill categories", seen)


if __name__ == "__main__":
    main()
