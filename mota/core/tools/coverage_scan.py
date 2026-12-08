"""覆盖度扫描器：拿真实存档批量测「Python 能不能算」。

用途：回答「离替换计算副本还差多远」。对每个存档，取它当前地图上的怪物，
只用「角色当前装备」跑一遍 `EnemyProperty`，统计 ok / raise 和 raise 的原因。

不对比 Ruby（那要每个存档起一次 ruby，太慢）——这里只区分两件事：

    ok      能算完（数值对不对另说，由 test_cover 的 gold 守着）
    raise   有未实现的分支（会告诉你是哪个机制）

用法：

    # 扫窗口内前 10 个存档
    python -m mota.core.tools.coverage_scan --limit 10

    # 指定存档/目录
    python -m mota.core.tools.coverage_scan --save "C:/.../Save/motaSave120.rxdata"
    python -m mota.core.tools.coverage_scan --dir "C:/.../Save" --limit 20 --offset 100

    # 只看汇总
    python -m mota.core.tools.coverage_scan --limit 20 --quiet
"""
from __future__ import annotations

import argparse
import glob as globmod
import os
import sys
from collections import Counter

from ..enemy_property import EnemyProperty
from ..game_actor import GameActor
from ..optimizer import actor_view
from ..state import DEFAULT_GAME_DIR, State

__all__ = ["main", "scan_save", "summarize"]

DEFAULT_SAVE_DIR = os.path.join(DEFAULT_GAME_DIR, "Save")


def _monster_eids(state: State):
    """当前地图上的怪物：返回 [(evid, eid, 名字)]。

    事件名是 `怪物203`，但真正可靠的来源是地图事件的 name。
    """
    out = []
    for evid, _ev in sorted(state.map_events.items(), key=lambda kv: int(kv[0])):
        name = state.event_name(int(evid))
        if not name.startswith("怪物"):
            continue
        digits = "".join(ch for ch in name[2:] if ch.isdigit())
        if not digits:
            continue
        eid = int(digits)
        try:
            enemy = state.enemy_data(eid)
        except Exception:                                        # noqa: BLE001
            continue
        label = str(enemy.attrs.get("name", "")).split(":")[0] or ("怪物%d" % eid)
        out.append((int(evid), eid, label))
    return out


def scan_save(path: str, game_dir: str | None = None, verbose: bool = False) -> dict:
    """扫一个存档，返回 {ok, raise, reasons, map_id, monsters}。"""
    result = {"path": path, "ok": 0, "raise": 0, "reasons": Counter(),
              "map_id": None, "monsters": 0, "error": ""}
    try:
        state = State.from_save(path, game_dir=game_dir)
    except Exception as exc:                                     # noqa: BLE001
        result["error"] = "%s: %s" % (type(exc).__name__, exc)
        return result

    result["map_id"] = state.map_id
    try:
        actor = GameActor(state)
        view = actor_view(actor)
    except Exception as exc:                                     # noqa: BLE001
        result["error"] = "角色属性算不出：%s" % exc
        return result

    monsters = _monster_eids(state)
    result["monsters"] = len(monsters)
    for evid, eid, label in monsters:
        try:
            prop = EnemyProperty(state, eid, evid, battlesw=True, actor=view)
            prop.cal_enemy()
            result["ok"] += 1
            if verbose:
                print("  ok    %-18s eid=%-4d dmg=%-10d tc=%s"
                      % (label, eid, prop.got_damage(), prop.turncount))
        except NotImplementedError as exc:
            result["raise"] += 1
            reason = str(exc).split("：")[0]
            result["reasons"][reason] += 1
            if verbose:
                print("  RAISE %-18s eid=%-4d %s" % (label, eid, str(exc)[:70]))
        except Exception as exc:                                 # noqa: BLE001
            key = "BUG %s: %s" % (type(exc).__name__, str(exc)[:50])
            result["reasons"][key] += 1
            result["raise"] += 1
            if verbose:
                print("  BUG   %-18s eid=%-4d %s" % (label, eid, key))
    return result


def summarize(results: list[dict]) -> str:
    total_ok = sum(r["ok"] for r in results)
    total_raise = sum(r["raise"] for r in results)
    total = total_ok + total_raise
    lines = []
    if total:
        lines.append("总计 %d 次计算：ok %d（%.1f%%） / raise %d（%.1f%%）"
                     % (total, total_ok, 100.0 * total_ok / total,
                        total_raise, 100.0 * total_raise / total))
    reasons = Counter()
    for r in results:
        reasons.update(r["reasons"])
    if reasons:
        lines.append("未实现原因 Top 10：")
        for reason, count in reasons.most_common(10):
            lines.append("  %4d  %s" % (count, reason))
    bad = [r for r in results if r["error"]]
    if bad:
        lines.append("读不出来的存档 %d 个：" % len(bad))
        for r in bad[:5]:
            lines.append("  %s -> %s" % (os.path.basename(r["path"]), r["error"][:80]))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="coverage_scan", description="批量扫存档看覆盖度")
    parser.add_argument("--save", action="append", help="指定存档（可重复）")
    parser.add_argument("--dir", default=DEFAULT_SAVE_DIR, help="存档目录")
    parser.add_argument("--limit", type=int, default=10, help="最多扫多少个（默认 10）")
    parser.add_argument("--offset", type=int, default=0, help="从第几个开始")
    parser.add_argument("--game-dir", help="游戏目录")
    parser.add_argument("--verbose", action="store_true", help="逐只怪打印")
    parser.add_argument("--quiet", action="store_true", help="只打印汇总")
    args = parser.parse_args(argv)

    if args.save:
        paths = args.save
    else:
        files = globmod.glob(os.path.join(args.dir, "motaSave*.rxdata"))

        def num(p):
            base = os.path.basename(p)
            digits = "".join(ch for ch in base if ch.isdigit())
            return int(digits) if digits else 0

        paths = sorted(files, key=num)[args.offset:args.offset + args.limit]

    if not paths:
        print("找不到存档：%s" % args.dir, file=sys.stderr)
        return 2

    results = []
    for path in paths:
        r = scan_save(path, args.game_dir, verbose=args.verbose)
        results.append(r)
        if not args.quiet:
            head = "%-28s 地图 %-4s 怪 %-3d ok %-3d raise %-3d" % (
                os.path.basename(path), r["map_id"], r["monsters"], r["ok"], r["raise"])
            if r["error"]:
                head += "  [%s]" % r["error"][:60]
            print(head)

    print()
    print(summarize(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
