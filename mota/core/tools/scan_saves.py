"""批量扫存档：每个存档的当前地图，逐值对比 core vs ruby。

和 `coverage_scan` 的区别：
  · `coverage_scan` 只区分「能算 / raise」，不验证数值对不对
  · 本工具真的跑 ruby 拿参考答案，逐值比 damage + spcost

用途：每次改完 core 之后跑一遍，确认没有把别的存档改坏。

用法：

    # 扫全部存档
    python -m mota.core.tools.scan_saves

    # 扫前 20 个
    python -m mota.core.tools.scan_saves --limit 20

    # 从第 91 个开始扫 60 个
    python -m mota.core.tools.scan_saves --start 91 --limit 60

    # 只扫指定的存档号
    python -m mota.core.tools.scan_saves --only 42,94,297

退出码：0 = 全部一致，1 = 有差异（方便脚本判断）。
"""
from __future__ import annotations

import argparse
import glob as globmod
import json
import os
import subprocess
import sys

from ..enemy_property import EnemyProperty
from ..game_actor import GameActor
from ..optimizer import actor_view
from ..state import DEFAULT_GAME_DIR, State

__all__ = ["main", "scan_save"]

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
RUBY = os.path.join(ROOT, "mota", "_tools", "ruby",
                    "rubyinstaller-3.3.6-1-x64", "bin", "ruby.exe")
REF = os.path.join(ROOT, "mota", "core", "tests", "battle_ref.rb")
DEFAULT_SAVE_DIR = os.path.join(DEFAULT_GAME_DIR, "Save")


def _monster_eids(state: State):
    """当前地图的怪：[(evid, eid)]。和 pair_live 用同一套判定。"""
    out = []
    for evid in sorted(state.map_events, key=lambda x: int(x)):
        label = state.event_name(int(evid))
        if not label.startswith("怪物"):
            continue
        digits = "".join(ch for ch in label[2:] if ch.isdigit())
        if digits:
            out.append((int(evid), int(digits)))
    return out


def scan_save(path: str, tmp_dir: str, verbose: bool = False) -> dict:
    """扫一个存档，返回 {same, diff, total, map_id, diffs}。"""
    result = {"same": 0, "diff": 0, "total": 0, "map_id": None,
              "diffs": [], "error": ""}
    try:
        state = State.from_save(path)
        actor = GameActor(state)
    except Exception as exc:                                     # noqa: BLE001
        result["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:60])
        return result

    result["map_id"] = state.map_id
    monsters = _monster_eids(state)
    result["total"] = len(monsters)
    if not monsters:
        return result

    eq = ",".join(str(x) for x in actor.equip_id)
    req = os.path.join(tmp_dir, "scan_req.txt")
    out = req + ".out"
    if os.path.exists(out):
        os.remove(out)
    with open(req, "w", encoding="utf-8") as f:
        for evid, eid in monsters:
            f.write("%d|%s|6|%d\n" % (eid, eq, evid))

    try:
        subprocess.run([RUBY, REF, "--save", path, "--req", req, "--out", out],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=900)
    except subprocess.TimeoutExpired:
        result["error"] = "ruby 超时"
        return result

    ruby_rows = {}
    if os.path.exists(out):
        for line in open(out, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            ruby_rows[(d["eid"], d["evid"])] = (d.get("damage"), d.get("spcost"))

    for evid, eid in monsters:
        try:
            prop = EnemyProperty(state, eid, evid, battlesw=True,
                                 actor=actor_view(actor))
            prop.cal_enemy()
            core = (prop.got_damage(), prop.got_spcost())
        except Exception as exc:                                 # noqa: BLE001
            core = ("RAISE", str(exc)[:40])
        ruby = ruby_rows.get((eid, evid), ("?", "?"))
        if core == ruby:
            result["same"] += 1
        else:
            result["diff"] += 1
            if len(result["diffs"]) < 100000:
                result["diffs"].append((eid, evid, core, ruby))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="批量扫存档逐值对比 core vs ruby")
    parser.add_argument("--dir", default=DEFAULT_SAVE_DIR, help="存档目录")
    parser.add_argument("--start", type=int, default=1, help="从第几个存档开始")
    parser.add_argument("--limit", type=int, default=0, help="扫多少个（0=全部）")
    parser.add_argument("--only", default="", help="只扫这些存档号，逗号分隔")
    parser.add_argument("--quiet", action="store_true", help="只打印汇总")
    args = parser.parse_args(argv)

    if not os.path.isdir(args.dir):
        print("存档目录不存在：%s" % args.dir)
        return 2

    saves = sorted(
        globmod.glob(os.path.join(args.dir, "motaSave*.rxdata")),
        key=lambda x: int("".join(c for c in os.path.basename(x) if c.isdigit()) or 0))
    if args.only:
        wanted = {int(x) for x in args.only.split(",") if x.strip()}
        saves = [x for x in saves
                 if int("".join(c for c in os.path.basename(x) if c.isdigit()) or 0)
                 in wanted]
    else:
        saves = saves[args.start - 1:]
        if args.limit > 0:
            saves = saves[:args.limit]

    if not saves:
        print("没有存档可扫")
        return 2

    tmp_dir = os.path.join(ROOT, ".tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    total_same = total_diff = total_mon = 0
    bad = []
    for path in saves:
        name = os.path.basename(path)
        r = scan_save(path, tmp_dir)
        if r["error"]:
            print("%-22s 错误：%s" % (name, r["error"]))
            continue
        if r["total"] == 0:
            if not args.quiet:
                print("%-22s 地图 %-4d 无怪" % (name, r["map_id"]))
            continue
        total_same += r["same"]
        total_diff += r["diff"]
        total_mon += r["total"]
        mark = "OK  " if r["diff"] == 0 else "DIFF"
        if not args.quiet or r["diff"]:
            print("%s %-22s 地图 %-4d 怪 %-3d 一致 %-3d 差异 %-3d"
                  % (mark, name, r["map_id"], r["total"], r["same"], r["diff"]))
        for eid, evid, core, ruby in r["diffs"]:
            print("       eid=%-4d evid=%-3d core=%r ruby=%r"
                  % (eid, evid, core, ruby))
        if r["diff"]:
            bad.append((name, r["map_id"], r["diff"]))

    print()
    print("=" * 72)
    print("合计 %d 只：一致 %d / 差异 %d" % (total_mon, total_same, total_diff))
    if bad:
        print()
        print("有差异的存档（%d 个）：" % len(bad))
        for name, mid, d in bad:
            print("  %-22s 地图 %-4d 差 %d" % (name, mid, d))
    return 0 if total_diff == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
