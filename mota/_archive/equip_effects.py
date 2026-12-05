"""Equipment special effects (lifesteal / regen) gathered from scripts."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# 从脚本与 Info/Equip 文本里确认过的效果
EFFECTS = {
    "226": {"name": "散慧对剑", "vampire": 0.5, "source": "战斗属性初始化.rb:3857"},
    "180": {"name": "黯灭", "lifesteal_on_hit": 0.02, "source": "战斗流程定义.rb:1451"},
    "201": {"name": "生命偷盗(装备)", "lifesteal_on_hit": 0.02, "source": "战斗流程定义.rb:1451 相关"},
    "圆环": {"name": "贵族圆环", "regen_hp": 1.0, "regen_mp": 0.15, "source": "Info/Equip/贵族圆环.txt"},
}


def by_id(iid):
    return EFFECTS.get(str(iid))


def by_name(name):
    for k, v in EFFECTS.items():
        if v["name"] == str(name):
            return v
    return None


if __name__ == "__main__":
    json.dump(EFFECTS, open(os.path.join(OUT, "equip_effects.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for k, v in EFFECTS.items():
        print(k, v["name"], {x: v[x] for x in v if x not in ("name", "source")})
