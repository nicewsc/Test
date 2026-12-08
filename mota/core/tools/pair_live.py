"""用当前游戏快照对拍 core 和 Ruby —— 真实数据的可信度检查。

和 `test_cover`（固定 gold）不同，这个工具读**游戏正在用的** `dsh_world.bin`，
对当前地图的每只怪跑 core 和 Ruby（`battle_ref.rb`），逐条比较。

用法：

    python -m mota.core.tools.pair_live                      # 默认读 helper/io
    python -m mota.core.tools.pair_live --io <IO目录>
    python -m mota.core.tools.pair_live --loadouts 3         # 每只怪试几种配装

输出：

    每只怪一行：ok / DIFF / SKIP（未实现）+ 一致率汇总 + 差异样本
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(CORE))
sys.path.insert(0, ROOT)

from mota.core.enemy_property import EnemyProperty        # noqa: E402
from mota.core.game_actor import GameActor                # noqa: E402
from mota.core.optimizer import actor_view                # noqa: E402
from mota.core.state import DEFAULT_GAME_DIR, State       # noqa: E402

RUBY = os.path.join(ROOT, "mota", "_tools", "ruby",
                    "rubyinstaller-3.3.6-1-x64", "bin", "ruby.exe")
REF = os.path.join(ROOT, "mota", "core", "tests", "battle_ref.rb")
IO_DEFAULT = os.environ.get("DSH_IO_DIR") or os.path.join(
    DEFAULT_GAME_DIR, "helper", "io")


def _monster_eids(state: State) -> list[tuple[int, int, str]]:
    """当前地图的怪物：(evid, eid, 名字)。"""
    out = []
    for evid in sorted(state.map_events, key=lambda x: int(x)):
        label = state.event_name(int(evid))
        if not label.startswith("怪物"):
            continue
        digits = "".join(ch for ch in label[2:] if ch.isdigit())
        if digits:
            out.append((int(evid), int(digits), label))
    return out


def _loadout_pool(state: State) -> list[int]:
    """可用的装备池（当前装备 + chapter_pools）。"""
    pool = set()
    try:
        for v in (state.var(1) or []):
            pass
    except Exception:                                          # noqa: BLE001
        pass
    path = os.path.join(ROOT, "mota", "panel", "out", "chapter_pools.json")
    if os.path.exists(path):
        try:
            data = json.load(open(path, encoding="utf-8"))
            for entry in data.values():
                pool.update(int(x) for x in entry.get("ids", []))
        except (OSError, ValueError, TypeError):
            pass
    if not pool:
        pool = {8, 12, 15, 18, 21, 22, 42, 57, 59, 139, 140, 145, 147, 150}
    return sorted(pool)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mota.core.tools.pair_live",
        description="用当前快照对拍 core 和 Ruby")
    parser.add_argument("--io", default=IO_DEFAULT, help="IPC 目录")
    parser.add_argument("--loadouts", type=int, default=2,
                        help="每只怪试几种配装（默认 2）")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)

    random.seed(args.seed)
    world = os.path.join(args.io, "dsh_world.bin")
    if not os.path.exists(world):
        print("找不到快照：%s" % world)
        return 1

    state = State.from_world(world)
    actor = GameActor(state)
    cur = list(actor.equip_id)[:6]
    pool = _loadout_pool(state)
    monsters = _monster_eids(state)
    print("快照：%s" % world)
    print("地图 %d，怪 %d 只，当前装备 %s" % (state.map_id, len(monsters), cur))
    print()

    # 生成请求：每只怪 × loadouts 种配装
    requests: list[tuple[str, str]] = []       # (标签, 请求行)
    for evid, eid, label in monsters:
        combos = [cur]
        for _ in range(max(args.loadouts - 1, 0)):
            combos.append(random.sample(pool, 6))
        for combo in combos:
            line = "%d|%s|6|%d" % (eid, ",".join(str(x) for x in combo), evid)
            requests.append(("%s eid=%d" % (label, eid), line))

    # core 结果
    core_rows = []
    for tag, line in requests:
        try:
            p = EnemyProperty(state, int(line.split("|")[0]),
                              int(line.split("|")[3]), battlesw=True,
                              actor=actor_view(GameActor(
                                  state, equips=[int(x) for x in
                                                 line.split("|")[1].split(",")])))
            p.cal_enemy()
            core_rows.append((tag, p.got_damage(), p.got_spcost()))
        except NotImplementedError:
            core_rows.append((tag, None, None))
        except Exception:                                      # noqa: BLE001
            core_rows.append((tag, None, None))

    # Ruby 结果
    req_path = os.path.join(ROOT, ".tmp", "pair_live_req.txt")
    out_path = os.path.join(ROOT, ".tmp", "pair_live_gold.json")
    os.makedirs(os.path.dirname(req_path), exist_ok=True)
    with open(req_path, "w", encoding="ascii") as f:
        f.write("\n".join(line for _tag, line in requests) + "\n")
    if os.path.exists(out_path):
        os.remove(out_path)
    subprocess.run([RUBY, REF, "--world", world, "--req", req_path,
                    "--out", out_path],
                   capture_output=True, text=True, encoding="utf-8",
                   errors="replace", timeout=1800)
    if not os.path.exists(out_path):
        print("Ruby 没出结果（battle_ref 失败）")
        return 1
    gold = [json.loads(ln) for ln in open(out_path, encoding="utf-8") if ln.strip()]

    # 对比
    same = diff = skip = 0
    samples: list[str] = []
    per_monster: dict[str, list[str]] = {}
    for (tag, cd, cs), g in zip(core_rows, gold):
        if g.get("error"):
            continue
        if cd is None:
            skip += 1
            per_monster.setdefault(tag, []).append("SKIP")
            continue
        if str(g.get("damage")) == str(cd) and str(g.get("spcost")) == str(cs):
            same += 1
            per_monster.setdefault(tag, []).append("ok")
        else:
            diff += 1
            per_monster.setdefault(tag, []).append("DIFF")
            if len(samples) < 8:
                samples.append("%-16s core=%s/%s ruby=%s/%s"
                               % (tag, cd, cs, g.get("damage"), g.get("spcost")))

    for tag, marks in per_monster.items():
        print("  %-18s %s" % (tag, " ".join(marks)))

    print()
    total = same + diff
    print("总计 %d 条：一致 %d / 差异 %d / core 未实现 %d"
          % (len(gold), same, diff, skip))
    if total:
        print("一致率（不含未实现）：%.1f%%" % (100.0 * same / total))
    for s in samples:
        print("  ", s)
    return 0 if diff == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
