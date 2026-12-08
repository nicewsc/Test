"""战斗核心的命令行入口（M5）。

用途：对当前地图的每只怪，输出「推荐配装 + 无伤类型 + 净蓝耗」。

    python -m mota.core.cli --save "C:/.../Save/motaSave1.rxdata"
    python -m mota.core.cli --world "C:/.../helper/io/dsh_world.bin"
    python -m mota.core.cli --save ... --chapter 3 --top 5
    python -m mota.core.cli --save ... --eid 203 --evid 38

不传 `--save` / `--world` 时默认读注入端导出的世界快照
（`helper/io/dsh_world.bin`，需要游戏在跑）。

输出示例：

    地图 169  等级 16  生命 22834/110000  魔法 5/330
    装备 150,147,140,145,8,8

    怪物              当前     推荐     无伤   净蓝耗   推荐配装
    圣堂武士          1574     -60      绿     0        150,147,140,42,8,8
    银杖              120      -120     绿     0        当前已最优

设计口径（和 M4 一致）：
    无伤 = 绿色（damage<=0 且打进去过）或 青色（全程没打进去）
    最优 = 无伤优先，然后净蓝耗最小
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .enemy_property import EnemyProperty
from .game_actor import GameActor
from .optimizer import Candidate, best_loadout, is_no_damage
from .state import DEFAULT_GAME_DIR, State

__all__ = ["main", "load_pool", "collect_monsters", "format_row"]

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "mota", "panel", "out")
POOLS_JSON = os.path.join(OUT_DIR, "chapter_pools.json")
DUP_JSON = os.path.join(ROOT, "mota", "panel", "allow_dup_items.json")
DEFAULT_WORLD = os.path.join(
    os.environ.get("DSH_IO_DIR") or os.path.join(DEFAULT_GAME_DIR, "helper", "io"),
    "dsh_world.bin",
)


# --------------------------------------------------------------------- 配置读取


def load_pool(map_id: int, chapter: int | None = None) -> tuple[list[int], int]:
    """按地图（或指定章节）取装备池，返回 (ids, slots)。

    没有匹配的章节池时返回 ([], 0)，表示「不限制」——调用方应该退化成
    「只用当前装备」。
    """
    if not os.path.exists(POOLS_JSON):
        return [], 0
    try:
        with open(POOLS_JSON, encoding="utf-8") as f:
            pools = json.load(f)
    except (OSError, ValueError):
        return [], 0

    if chapter is not None:
        entry = pools.get(str(chapter))
        if entry:
            return [int(x) for x in entry.get("ids", [])], int(entry.get("slots", 0))
        return [], 0

    for entry in pools.values():
        lo = int(entry.get("min_map", 0))
        hi = int(entry.get("max_map", 0))
        if lo <= map_id <= hi:
            return [int(x) for x in entry.get("ids", [])], int(entry.get("slots", 0))
    return [], 0


def load_dup_whitelist() -> list[int]:
    if not os.path.exists(DUP_JSON):
        return []
    try:
        with open(DUP_JSON, encoding="utf-8") as f:
            data = json.load(f)
        return [int(x) for x in data.get("ids", [])]
    except (OSError, ValueError, TypeError):
        return []


def collect_monsters(state: State) -> list[tuple[int, int, str]]:
    """从当前地图的事件表里找出怪物，返回 [(evid, eid, 名字)]。

    事件名格式是 `怪物203`（`伤害显示.rb` 里用 `name[6..]` 取 eid）。
    """
    out: list[tuple[int, int, str]] = []
    for evid, ev in sorted(state.map_events.items(), key=lambda kv: int(kv[0])):
        name = state.event_name(int(evid))
        if not name.startswith("怪物"):
            continue
        tail = name[2:]
        digits = "".join(ch for ch in tail if ch.isdigit())
        if not digits:
            continue
        try:
            eid = int(digits)
        except ValueError:
            continue
        # 用地图数据里的 eid 反查名字，避免事件名和 Data 不一致时误报
        try:
            enemy = state.enemy_data(eid)
            label = str(enemy.attrs.get("name", "")).split(":")[0] or ("怪物%d" % eid)
        except Exception:                                        # noqa: BLE001
            continue
        out.append((int(evid), eid, label))
    return out


# --------------------------------------------------------------------- 输出


def _no_damage_tag(cand: Candidate | None) -> str:
    if cand is None or cand.error:
        return "-"
    if is_no_damage(cand):
        # 区分绿/青：打进去过 = 绿，没打进去 = 青
        return "绿" if cand.havedamage else "青"
    return "否"


def format_row(label: str, cur: Candidate | None, best: Candidate | None, width: int = 16) -> str:
    def dmg(c: Candidate | None) -> str:
        if c is None:
            return "-"
        if c.error:
            return "未实现"
        return str(c.damage)

    def sp(c: Candidate | None) -> str:
        if c is None or c.error:
            return "-"
        return str(c.spcost)

    equips = "-"
    if best is not None and not best.error:
        if cur is not None and best.equips == cur.equips:
            equips = "当前已最优"
        else:
            equips = ",".join(str(x) for x in best.equips)

    row = "%-*s %-8s %-8s %-4s %-6s %s" % (
        width, label, dmg(cur), dmg(best), _no_damage_tag(best), sp(best), equips)
    return row


# --------------------------------------------------------------------- 主流程


def run(args: argparse.Namespace) -> int:
    if args.save:
        state = State.from_save(args.save, game_dir=args.game_dir)
    else:
        world = args.world or DEFAULT_WORLD
        if not os.path.exists(world):
            print("找不到世界快照：%s" % world, file=sys.stderr)
            print("要么开游戏让注入端导出，要么用 --save 指定存档", file=sys.stderr)
            return 2
        state = State.from_world(world, game_dir=args.game_dir)

    actor = None
    hp = None
    try:
        actor = GameActor(state, equips=list(args.equips.split(","))
                          if args.equips else None)
        hp = actor.maxhp
    except Exception as exc:                                     # noqa: BLE001
        print("[warn] 算不出角色属性：%s" % exc, file=sys.stderr)

    cur_equips = actor.equip_id if actor is not None else None
    pool, slots = load_pool(state.map_id, args.chapter)
    if args.pool:
        pool = [int(x) for x in args.pool.split(",")]
    if args.slots:
        slots = args.slots
    dup = load_dup_whitelist()
    if args.dup:
        dup = [int(x) for x in args.dup.split(",")]

    print("地图 %d%s" % (state.map_id, "" if pool else "（无章节池，只算当前装备）"))
    if actor is not None:
        print("等级 %s  生命 %s/%s  魔法 %s/%s"
              % (actor.level, actor.hp, actor.maxhp, actor.sp, actor.maxsp))
    if cur_equips:
        print("装备 %s" % ",".join(str(x) for x in cur_equips))
    print()

    monsters = collect_monsters(state)
    if args.eid:
        monsters = [(args.evid or 0, args.eid, "eid%d" % args.eid)]
    if not monsters:
        print("当前地图没有找到怪物事件")
        return 0

    header = "%-16s %-8s %-8s %-4s %-6s %s" % (
        "怪物", "当前", "推荐", "无伤", "净蓝耗", "推荐配装")
    print(header)
    print("-" * 74)

    shown = 0
    for evid, eid, label in monsters:
        if args.evid and evid != args.evid:
            continue
        res = best_loadout(
            state, eid, evid,
            pool=pool or None,
            slots=slots or None,
            current=cur_equips,
            dup_whitelist=dup,
            max_hp=hp,
        )
        print(format_row(label, res.current, res.best))
        if args.verbose and res.ranked[: args.top]:
            for cand in res.ranked[: args.top]:
                print("    %s" % cand)
        if res.skipped and args.verbose:
            print("    （跳过 %d 组：%s）"
                  % (len(res.skipped), res.skipped[0].error if res.skipped else ""))
        shown += 1
        if args.limit and shown >= args.limit:
            break

    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="mota.core.cli",
        description="对当前地图每只怪输出推荐配装（无伤优先 -> 净蓝耗最小）",
    )
    p.add_argument("--save", help="RMXP 存档路径")
    p.add_argument("--world", help="世界快照 dsh_world.bin 路径（默认读注入端导出的那份）")
    p.add_argument("--game-dir", help="游戏目录（默认 DSH_GAME_DIR 或内置默认值）")
    p.add_argument("--chapter", type=int, help="强制用第 N 章的装备池")
    p.add_argument("--pool", help="直接指定装备池，逗号分隔，如 8,12,15")
    p.add_argument("--slots", type=int, help="装备格数")
    p.add_argument("--dup", help="双持白名单，逗号分隔，如 8,84")
    p.add_argument("--equips", help="强制用这套装备作为「当前」（逗号分隔）")
    p.add_argument("--eid", type=int, help="只算这一只怪")
    p.add_argument("--evid", type=int, help="配合 --eid 指定事件 id")
    p.add_argument("--limit", type=int, help="最多输出几只怪")
    p.add_argument("--top", type=int, default=3, help="--verbose 时每只怪列前几名（默认 3）")
    p.add_argument("--verbose", action="store_true", help="打印候选明细")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
