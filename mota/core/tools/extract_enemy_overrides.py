"""从 `怪物属性拓展.rb` 提取怪物属性覆盖表。

游戏里 `Monster.Load`（脚本 1212556）对 `$data_enemies` 做了两件事：

    set(id, hp, atk, pdef, atkspeed, armor, gold, exp)
        -> maxhp / atk / pdef / agi / eva（gold、exp 给 -1 时不写）
    $data_enemies[id].name = "..."
        -> 直接改名，而名字里的 `:` 分段是怪物技能参数（预处理会解析）

所以 `Data/Enemies.rxdata` 里的 atk/pdef 只是「原始值」，真实值在这张表里
（例如 eid 225 原始 atk=0，表里是 6200）。

这个脚本把表提成 `mota/core/data/enemy_overrides.json`，Python 侧加载后覆盖。
源文件在 `mota/_archive/out/scripts/`（不入库），所以生成物要进版本库；
源文件丢了的话，用 `mota/_archive/scripts.py` 从 `Data/Scripts.rxdata` 重新解出。

用法：
    python -m mota.core.tools.extract_enemy_overrides
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.dirname(HERE)
ROOT = os.path.dirname(CORE)
SRC = os.path.join(ROOT, "_archive", "out", "scripts", "1212556_怪物属性拓展.rb")
OUT = os.path.join(CORE, "data", "enemy_overrides.json")

SET_RE = re.compile(r"^\s*set\(\s*([^)]*)\)")
NUM_RE = re.compile(r"^-?\d+$")
NAME_RE = re.compile(r'\$data_enemies\[(\d+)\]\.name\s*=\s*"((?:[^"\\]|\\.)*)"')
# 变量下标（例如 set(455+i, ...)）——目前脚本里没有这种 set，留个统计
DYN_RE = re.compile(r"\$data_enemies\[[^\]\d]")


def main() -> int:
    if not os.path.exists(SRC):
        print("缺少源文件：%s" % SRC, file=sys.stderr)
        print("先用 mota/_archive/scripts.py 从 Data/Scripts.rxdata 解出脚本", file=sys.stderr)
        return 2

    with open(SRC, encoding="utf-8") as f:
        lines = f.read().splitlines()

    sets: list[list[int]] = []
    names: list[list] = []
    dynamic: list[dict] = []

    for lineno, line in enumerate(lines, 1):
        m = SET_RE.match(line)
        if m:
            args = [a.strip() for a in m.group(1).split(",")]
            if args and all(NUM_RE.match(a) for a in args):
                sets.append([int(a) for a in args])
            else:
                dynamic.append({"line": lineno, "kind": "set", "text": line.strip()[:120]})

        n = NAME_RE.search(line)
        if n:
            names.append([int(n.group(1)), n.group(2)])
        elif "$data_enemies" in line and ".name=" in line:
            dynamic.append({"line": lineno, "kind": "name", "text": line.strip()[:120]})

    data = {
        "_source": "mota/_archive/out/scripts/1212556_怪物属性拓展.rb",
        "_note": "set=[id, maxhp, atk, pdef, agi, eva, gold?, exp?]；gold/exp=-1 表示不覆盖",
        "sets": sets,
        "names": names,
        "dynamic": dynamic,
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("sets=%d names=%d dynamic=%d" % (len(sets), len(names), len(dynamic)))
    print("written: %s (%.1f KB)" % (OUT, os.path.getsize(OUT) / 1024.0))
    for d in dynamic:
        print("  dynamic line %d: %s" % (d["line"], d["text"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
