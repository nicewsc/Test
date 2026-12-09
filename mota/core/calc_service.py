"""用 `mota/core/` 替代「第二个游戏实例 + CALC 脚本」的常驻计算服务。

## 背景

面板现在的数值计算链路是：

    panel/gear_calc.py  →  calc_req.txt  →  【helper/calc/Game.exe + CALC 脚本】
                                          →  calc_resp.txt   →  panel

`CALC` 是注入进第二个游戏实例的 Ruby 脚本（`Data/Scripts.rxdata` 的 99990002），
读 `dsh_world.bin` 快照、跑 `Enemy_property.new(eid, evid).got_damage`、写结果。
代价是要养一个完整的游戏进程（隐藏窗口 + 绑 CPU 核 + 空闲优先级）。

本模块用纯 Python 做同一件事：读写**完全相同的文件**（req/resp/heartbeat/pid），
panel 侧只要把「启动 Game.exe」换成「启动本服务」，协议一个字都不用改。

## 用法

    python -m mota.core.calc_service            # 常驻（前台）
    python -m mota.core.calc_service --once     # 处理一次请求就退出（测试用）

环境变量与 CALC 对齐：

    CALC_IO    IPC 目录（默认 DSH_IO_DIR 或游戏目录 helper/io）

## 协议

请求 `calc_req.txt`:

    SEQ <序号>
    <eid>|<装备id逗号列表>|<槽位数>|<事件id>[|<技能tag>][|<被动>][|<地图id>]

响应 `calc_resp.txt`（每行一条，按请求顺序）:

    <eid>|<事件id>|<装备组合>|<伤害>|<耗蓝>|<技能tag>

`dsh_mobexact.txt`（每个 eid 一条，取该 eid 的第一条请求 = 当前装备）:

    <eid>|<nowin>|<耗蓝>|<伤害>

心跳 `calc_heartbeat.txt`：每轮写一个时间戳（空闲时也每 5 秒写）。

## 当前支持范围

- 装备组合 + 槽位数 + 事件 id                    全支持
- 技能 tag（n / s<id> / k<槽>_<id> / c<12值>）    全支持
- 被动切换（第 7 字段，0/1 和 >200）              支持
- 跨地图（静态事件表 + page 条件还原事件名）        支持
- 充能覆盖（第 8）/ var 覆盖（第 9）               暂不支持（记 -1）
- 支援技能效果                                    默认关闭（带支援的怪记 -1）

不支持的组合写 `-1`（CALC 对异常也是这么处理），panel 会记黑名单，不会算错。
（曾试过用 -2 区分「未实现」和「真异常」，但 panel 侧还没加 -2 的判断，
  -2 会被当成正常伤害 -2，所以先保持 -1。）
"""
from __future__ import annotations

import argparse
import os
import sys
import time

from .enemy_property import EnemyProperty, ruby_to_i
from .game_actor import GameActor
from .optimizer import actor_view
from .state import DEFAULT_GAME_DIR, State

__all__ = ["serve", "process_request", "parse_line", "recent_diagnostics",
           "IO_DEFAULT"]

IO_DEFAULT = os.environ.get("DSH_IO_DIR") or os.path.join(
    DEFAULT_GAME_DIR, "helper", "io")

REQ = "calc_req.txt"
RESP = "calc_resp.txt"
BEAT = "calc_heartbeat.txt"
EXACT = "dsh_mobexact.txt"
WORLD = "dsh_world.bin"
LOG = "core_calc_log.txt"


def _io(path_or_dir: str | None = None) -> str:
    return path_or_dir or os.environ.get("CALC_IO") or IO_DEFAULT


def _log(io_dir: str, text: str) -> None:
    try:
        with open(os.path.join(io_dir, LOG), "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), text))
    except OSError:
        pass


# `serve()` 启动时设置；`process_request()` 单测时可能为空（那就只记内存）
_LOG_IO: list[str | None] = [None]
_RECENT: list[str] = []


def _log_calc(_state: State, text: str) -> None:
    _RECENT.append(text)
    if len(_RECENT) > 200:
        del _RECENT[:100]
    if _LOG_IO[0]:
        _log(_LOG_IO[0], text)


def recent_diagnostics() -> list[str]:
    """最近的 -1 / BUG 原因（面板或测试可以直接读）。"""
    return list(_RECENT)


# --------------------------------------------------------------------- 协议


def parse_line(line: str) -> dict | None:
    """解析一行请求；格式不对返回 None。

    字段顺序照 `calc_server2.rb:451-491` 的 Ruby 实现：

        parts[0]  eid
        parts[1]  装备 id 逗号列表
        parts[2]  槽位数（<=0 按 6）
        parts[3]  事件 id
        parts[4]  技能 tag
        parts[5]  地图 id        ← 注意不是 passive
        parts[6]  被动 0/1       ← 注意不是 map
        parts[7]  充能覆盖 `id:cnt;...`（暂不支持）
        parts[8]  var 覆盖 `id=val;...`（暂不支持）
    """
    parts = line.rstrip("\r\n").split("|")
    if len(parts) < 4:
        return None
    try:
        eid = int(parts[0])
        equips = [int(x) for x in parts[1].split(",") if x.strip() != ""]
        slots = int(parts[2])
        evid = int(parts[3])
    except (TypeError, ValueError):
        return None

    def field(index: int) -> str:
        return parts[index].strip() if len(parts) > index else ""

    return {
        "eid": eid,
        "equips": equips,
        "slots": slots if slots > 0 else 6,
        "evid": evid,
        "tag": field(4),
        "map_id": field(5),
        "passive": field(6),
        "charges": field(7),
        "vrovr": field(8),
    }


def apply_tag(tag: str, saved_combo: list | None) -> list:
    """把技能 tag 解析成 10 槽的技能组合（照抄 calc_server2.rb:513-573）。

    tag 语义：
        空 / 其他 沿用当前组合
        `n`      清空
        `s<id>`  只放该技能
        `k<槽>_<id>`  指定槽位放技能（同技能会从其它槽清掉）
        `c<s0>,<s1>,...`  直接指定，-1 保留当前槽，最后去重
    """
    base = [int(x) if isinstance(x, int) else 0 for x in (saved_combo or [])]
    while len(base) < 10:
        base.append(0)

    tag = str(tag or "")
    if tag == "n":
        return [0] * 10
    if tag.startswith("s"):
        return [ruby_to_i(tag[1:])] + [0] * 9
    if tag.startswith("k"):
        body = tag[1:]
        if "_" in body:
            slot_text, sid_text = body.split("_", 1)
        else:
            slot_text, sid_text = body, "0"
        slot = ruby_to_i(slot_text)
        sid = ruby_to_i(sid_text)
        combo = list(base)
        if 0 <= slot < len(combo):
            combo[slot] = sid
            if sid > 0:
                for i in range(len(combo)):
                    if combo[i] == sid and i != slot:
                        combo[i] = 0
        return combo
    if tag.startswith("c"):
        raw = str(tag[1:]).split(",")
        combo = []
        for i in range(10):
            v = ruby_to_i(raw[i]) if i < len(raw) else -1
            combo.append(v if v >= 0 else (base[i] if i < len(base) else 0))
        seen = set()
        for i, v in enumerate(combo):
            if v > 0:
                if v in seen:
                    combo[i] = 0
                else:
                    seen.add(v)
        return combo
    return list(base)


def apply_passive(state: State, pas_text: str):
    """应用被动切换（照抄 calc_server2.rb:362-379）。

    pas 语义：
        空              不改
        `>200`          写 `$game_variables[284]`（226/227 那种新协议）
        `0` / `1`       写开关 69、206
    返回一个可用于 `restore_passive` 的记号。
    """
    text = str(pas_text or "").strip()
    if not text:
        return None
    try:
        pas = int(text)
    except ValueError:
        return None
    if pas > 200:
        old = state.var(284)
        state.set_var(284, pas)
        return ("var284", old)
    value = (pas == 1)
    old = (state.switch(69), state.switch(206))
    state.set_switch(69, value)
    state.set_switch(206, value)
    return ("switches", old)


def restore_passive(state: State, token) -> None:
    """还原 `apply_passive` 改过的状态。"""
    if not token:
        return
    kind, old = token
    if kind == "var284":
        state.set_var(284, old)
        return
    if kind == "switches":
        state.set_switch(69, old[0])
        state.set_switch(206, old[1])


def process_request(state: State, line: str,
                    exact: list | None = None) -> str:
    """算一行请求，返回响应行（不支持的组合记 -1）。

    `exact` 不为 None 时，把「当前装备」这一行的 (eid, nowin, spcost, damage)
    追加进去——`serve()` 用它写 `dsh_mobexact.txt`（CALC 也是顺手写这个文件，
    panel 的 live.py 靠它显示「当前伤害」）。
    """
    req = parse_line(line)
    if req is None:
        return ""

    eid = req["eid"]
    equip_text = ",".join(str(x) for x in req["equips"])
    tag = req["tag"]

    def reply(damage, spcost, nw=-1):
        if exact is not None:
            exact.append((eid, nw, spcost, damage))
        # 与 CALC 的响应列一致：eid|evid|装备|伤害|耗蓝|tag
        return "%d|%d|%s|%s|%s|%s" % (eid, req["evid"], equip_text,
                                       damage, spcost, tag)

    # 暂不支持：充能覆盖（第 8）、var 覆盖（第 9）
    if req["charges"] or req["vrovr"]:
        return reply(-1, -1)

    # 跨地图：和 CALC 一样按需 `$game_map.setup(mid)`（这里是 State.load_map）。
    # 切了不切回来——下一条请求会按它自己的 map_id 再切，与 Ruby 行为一致。
    if req["map_id"]:
        try:
            mid = int(req["map_id"])
        except ValueError:
            mid = 0
        if mid > 0 and mid != state.map_id:
            try:
                if not state.load_map(mid):
                    _log_calc(state, "MAPLOAD %d 不存在" % mid)
                    return reply(-1, -1)
            except Exception as exc:                            # noqa: BLE001
                _log_calc(state, "MAPLOAD %d 失败：%r" % (mid, exc))
                return reply(-1, -1)

    saved_combo = state.var(183)
    passive_token = apply_passive(state, req["passive"])
    try:
        if tag or True:                        # 空 tag 也走一遍（结果等于原组合）
            state.set_var(183, apply_tag(tag, saved_combo))
        equips = (req["equips"] + [0] * req["slots"])[: req["slots"]]
        actor = GameActor(state, equips=equips)
        prop = EnemyProperty(state, eid, req["evid"], battlesw=True,
                             actor=actor_view(actor))
        prop.cal_enemy()
        return reply(prop.got_damage(), prop.got_spcost(), prop.got_nowin())
    except NotImplementedError as exc:
        # 未实现的机制（如回音击）：CALC 对异常也是记 -1。
        # 注意：曾改成 -2 想和真异常区分，但 panel 侧目前所有判断都是
        # `dmg == -1`，-2 会被当成「正常伤害 -2」——比 -1 更危险，所以先退回 -1。
        # 等 panel 加了 -2 的识别再启用（见 handoff/双方状态.md 的约定）。
        _log_calc(state, "NOTIMPL eid=%d %s: %s"
                  % (eid, equip_text, str(exc).split("：")[0][:60]))
        return reply(-1, -1)
    except Exception as exc:                                    # noqa: BLE001
        _log_calc(state, "BUG eid=%d %s: %r" % (eid, equip_text, exc))
        return reply(-1, -1)
    finally:
        state.set_var(183, saved_combo)
        restore_passive(state, passive_token)


# --------------------------------------------------------------------- 主循环


def _read_request(io_dir: str) -> tuple[str, list[str]] | None:
    path = os.path.join(io_dir, REQ)
    try:
        with open(path, encoding="ascii", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    if not lines:
        return None
    seq = lines[0]
    if not seq.startswith("SEQ"):
        return None
    return seq, [ln for ln in lines[1:] if ln.strip()]


def serve(io_dir: str | None = None, once: bool = False,
          poll: float = 0.05) -> int:
    """常驻循环：监听 req → 算 → 写 resp + 心跳。"""
    io_dir = _io(io_dir)
    world_path = os.path.join(io_dir, WORLD)
    resp_path = os.path.join(io_dir, RESP)
    beat_path = os.path.join(io_dir, BEAT)

    def beat() -> None:
        """写心跳。Ruby CALC 是每轮都写；core 也要在空闲时写，
        否则 panel 把 MAX_IDLE 降下来后会误判卡死、反复重启。"""
        try:
            with open(beat_path, "w", encoding="ascii") as f:
                f.write("%.0f\n" % time.time())
        except OSError:
            pass

    state: State | None = None
    world_mtime = None
    last_seq = None
    last_beat = 0.0
    _LOG_IO[0] = io_dir
    _log(io_dir, "core calc service start（io=%s）" % io_dir)
    beat()

    while True:
        # 空闲也每 5 秒写一次心跳（和 Ruby CALC 的节奏对齐）
        now = time.time()
        if now - last_beat >= 5.0:
            beat()
            last_beat = now

        req = _read_request(io_dir)
        if req is None:
            if once:
                return 0
            time.sleep(poll)
            continue
        seq, lines = req
        if seq == last_seq:
            if once:
                return 0
            time.sleep(poll)
            continue

        # 快照变了才重载（加载一次 600ms，不能每轮都读）
        try:
            mtime = os.path.getmtime(world_path)
        except OSError:
            mtime = None
        if state is None or mtime != world_mtime:
            try:
                state = State.from_world(world_path)
                world_mtime = mtime
            except Exception as exc:                            # noqa: BLE001
                _log(io_dir, "快照加载失败：%r" % (exc,))
                if once:
                    return 1
                time.sleep(poll)
                continue

        out = []
        exact_rows: list[tuple[int, int, int, int]] = []
        for line in lines:
            row = process_request(state, line, exact=exact_rows)
            if row:
                out.append(row)

        try:
            with open(resp_path, "w", encoding="utf-8", newline="\n") as f:
                f.write("\n".join(out) + ("\n" if out else ""))
        except OSError as exc:
            _log(io_dir, "写响应失败：%r" % (exc,))
        # dsh_mobexact.txt：每个 eid 只留第一条（= 当前装备那一条），
        # 和 CALC 的 first_flag 语义一致；格式 eid|nowin|sp|dmg
        first: dict[int, tuple[int, int, int]] = {}
        for eid, nw, sp, dmg in exact_rows:
            if eid not in first:
                first[eid] = (nw, sp, dmg)
        if first:
            try:
                with open(os.path.join(io_dir, EXACT), "w",
                          encoding="utf-8", newline="\n") as f:
                    f.write("\n".join("%d|%d|%d|%d" % (eid, v[0], v[1], v[2])
                                      for eid, v in first.items()))
            except OSError as exc:
                _log(io_dir, "写 dsh_mobexact 失败：%r" % (exc,))
        try:
            with open(beat_path, "w", encoding="ascii") as f:
                f.write("%.0f\n" % time.time())
        except OSError:
            pass

        last_seq = seq
        beat()
        last_beat = time.time()
        if once:
            return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mota.core.calc_service",
        description="用 Python 战斗核心替代 CALC（第二个游戏实例）的常驻计算服务",
    )
    parser.add_argument("--io", help="IPC 目录（默认 CALC_IO / DSH_IO_DIR）")
    parser.add_argument("--once", action="store_true",
                        help="处理一次请求就退出（测试用）")
    parser.add_argument("--poll", type=float, default=0.05, help="轮询间隔（秒）")
    args = parser.parse_args(argv)
    try:
        return serve(args.io, once=args.once, poll=args.poll)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
