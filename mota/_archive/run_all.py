"""Run the whole pipeline in order."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = [
    ("extract.py", "读取地图/数据库/公共事件/图块"),
    ("scripts.py", "导出 RGSS 脚本"),
    ("priorities.py", "图块通行性"),
    ("gates.py", "传送门 + 剧情开关"),
    ("story.py", "章节解锁链"),
    ("items.py", "物品获取点"),
    ("shop.py", "商店商品表"),
    ("craft.py", "合成配方"),
    ("keys.py", "钥匙与门统计"),
    ("skills2.py", "技能参数"),
    ("equip_effects.py", "装备特殊效果"),
]


def main():
    for script, desc in STEPS:
        print("== %-16s %s" % (script, desc))
        r = subprocess.run([sys.executable, os.path.join(HERE, script)],
                           capture_output=True, text=True, encoding="utf-8")
        out = (r.stdout or "").strip().splitlines()
        for line in out[-2:]:
            print("   ", line)
        if r.returncode != 0:
            print("   !! failed:", (r.stderr or "")[-300:])
            return 1
    print("== plan_chapter.py 第一章规划")
    r = subprocess.run([sys.executable, os.path.join(HERE, "plan_chapter.py")],
                       capture_output=True, text=True, encoding="utf-8")
    for line in (r.stdout or "").strip().splitlines()[-3:]:
        print("   ", line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
