"""Build a single consolidated monster sheet with skills and damage estimates."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules

OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))
SK = json.load(open(os.path.join(OUT, "skill_effects.json"), encoding="utf-8"))
ES = json.load(open(os.path.join(OUT, "enemy_skills.json"), encoding="utf-8"))

REF = [(2, 1), (3, 2), (4, 2), (5, 2)]


def main():
    rows = {}
    for i, e in enumerate(DB["Enemies"]):
        if not e:
            continue
        eid = str(i)
        ids = ES.get(eid, [])
        skills = [{"id": k, "name": SK.get(str(k), {}).get("name", "?"),
                   "category": SK.get(str(k), {}).get("category")}
                  for k in ids]
        cats = sorted({s["category"] for s in skills if s["category"]})
        dmg = {"%d/%d" % r: rules.damage(i, *r) for r in REF}
        rows[eid] = {
            "name": str(e.get("name")),
            "hp": e.get("maxhp"), "atk": e.get("atk"), "def": e.get("pdef"),
            "agi": e.get("agi"), "gold": e.get("gold"), "exp": e.get("exp"),
            "skills": skills, "categories": cats, "damage": dmg,
        }
    json.dump(rows, open(os.path.join(OUT, "monsters.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    know = sum(1 for r in rows.values() if r["categories"])
    print("monsters", len(rows), "with passives", know)
    for k in ("2", "3", "4", "5", "6", "7"):
        r = rows[k]
        print(k, r["name"], r["categories"], r["damage"])


if __name__ == "__main__":
    main()
