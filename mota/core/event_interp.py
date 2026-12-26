"""RPG Maker VX Ace 事件解释器（阶段 3「事件解释器 / 跨图」的地基）。

给一个环境（开关 / 变量 / 自身开关）+ 事件 → 活跃页 → 命令效果列表。

约定
----
* `page_cond_ok` 对应页条件（switch1/2、variable、self_switch）
* `eval_branch` 对应 111 条件分支；**返 None = 判不了**（未知脚本等），
  调用方不许把 None 当 False。
* `walk` 产出 dict 效果（见 `_emit`），未知命令不静默：记到 ``unknown`` 列表。
"""
from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Env", "page_cond_ok", "active_page", "eval_branch", "walk",
           "HANDLED_CODES", "IGNORED_CODES"]

# 语义上「看过并处理」的命令
HANDLED_CODES = {
    0, 111, 411, 412,          # 分支
    121, 122, 123,             # 开关 / 变量 / 自身开关
    201,                        # 传送
    117,                        # 公共事件
    115, 116,                   # 退出事件 / 消除事件
    102, 402, 404,              # 选项
    355, 655,                   # 脚本（识别有限模式）
}
# 表现类：不改世界状态，直接忽略
IGNORED_CODES = {
    101, 401, 102 if False else 101, 108, 408, 106, 509,     # 文字 / 注释 / 等待
    241, 242, 245, 223, 250, 210, 207, 209, 140, 141, 205,  # 音乐 / 画面 / 移动
    104, 105, 126, 127, 125,                                  # 敌人 HP/状态
    220, 221, 222, 214, 215, 224, 231, 232,                   # 淡入淡出等
    133, 134, 136, 137, 138, 139,                             # 队伍
    301, 302, 303, 304, 605,
}


@dataclass
class Env:
    """执行事件要的世界状态（只放解释器会读的字段）。"""
    switches: set = field(default_factory=set)          # 开着的开关 id
    variables: dict = field(default_factory=dict)       # id -> int
    self_switches: set = field(default_factory=set)     # (map, ev, ch) 开着
    common_events: list | None = None                   # 117 用

    def sw(self, i):
        return i in self.switches

    def var(self, i):
        return int(self.variables.get(i, 0) or 0)

    def ssw(self, map_id, ev, ch):
        return (map_id, ev, ch) in self.self_switches


def page_cond_ok(cond, env: Env, map_id=None, event_id=None) -> bool:
    """RPG Maker VX Ace 的页条件。"""
    if cond.get("switch1_valid") and not env.sw(cond.get("switch1_id")):
        return False
    if cond.get("switch2_valid") and not env.sw(cond.get("switch2_id")):
        return False
    if cond.get("variable_valid"):
        if env.var(cond.get("variable_id")) < int(cond.get("variable_value", 0) or 0):
            return False
    if cond.get("self_switch_valid"):
        ch = cond.get("self_switch_ch", "A")
        if not env.ssw(map_id, event_id, ch):
            return False
    return True


def active_page(event, env: Env, map_id=None, event_id=None):
    """活跃页 = 最后一个条件成立的页（RPG Maker 的规则）；无则 None。"""
    pages = event.get("pages") or []
    for idx in range(len(pages) - 1, -1, -1):
        if page_cond_ok(pages[idx].get("cond") or {}, env, map_id, event_id):
            return idx
    return None


_CMP = {
    0: lambda a, b: a == b,
    1: lambda a, b: a >= b,
    2: lambda a, b: a <= b,
    3: lambda a, b: a != b,
    4: lambda a, b: a > b,
    5: lambda a, b: a < b,
}


def eval_branch(params, env: Env, map_id=None, event_id=None):
    """111 条件分支 → True / False / None（判不了）。

    参数布局（RPG Maker VX Ace）：
      0:[0, switch, value]   1:[1, var, value_type, value, operand]
      2:[2, self_ch, value]  12:[12, script] ...
    值 == 0 表示「ON」。
    """
    if not params:
        return None
    t = params[0]
    if t == 0:
        return env.sw(params[1]) == (params[2] == 0)
    if t == 1:
        a = env.var(params[1])
        b = env.var(params[3]) if params[2] == 1 else params[3]
        return _CMP.get(params[4], _CMP[0])(a, b)
    if t == 2:
        ch = params[1]
        return env.ssw(map_id, event_id, ch) == (params[2] == 0)
    return None


def _match_block_end(commands, i):
    """111 / 102 的配对结尾（412 / 404）的下标。"""
    depth = 0
    j = i + 1
    while j < len(commands):
        c = commands[j].get("code")
        if c in (111, 102):
            depth += 1
        elif c in (412, 404):
            if depth == 0:
                return j
            depth -= 1
        j += 1
    return len(commands) - 1


def _find_else(commands, i, end):
    """111 的 411 位置（depth=0）；没有则 None。"""
    depth = 0
    j = i + 1
    while j < end:
        c = commands[j].get("code")
        if c in (111, 102):
            depth += 1
        elif c in (412, 404):
            depth -= 1
        elif c == 411 and depth == 0:
            return j
        j += 1
    return None


def walk(commands, env: Env, map_id=None, event_id=None, *,
         uncertain=None, unknown=None, symbolic=False):
    """顺序执行 commands，产出效果 dict 的列表。

    效果:
      {"kind": "switch", "id": int, "value": bool}
      {"kind": "var", "id": int, "op": 0..5, "value": int}
      {"kind": "self_switch", "ch": "A", "value": bool}
      {"kind": "transfer", "map": int, "x": int, "y": int}
      {"kind": "common", "id": int}
      {"kind": "exit"} / {"kind": "erase"}
    """
    out = []
    i = 0
    n = len(commands)
    while i < n:
        c = commands[i]
        code = c.get("code")
        p = c.get("params") or []
        if code == 111:
            end = _match_block_end(commands, i)
            els = _find_else(commands, i, end)
            ok = None if symbolic else eval_branch(p, env, map_id, event_id)
            then_part = commands[i + 1:(els if els is not None else end)]
            if els is not None:
                else_part = commands[els + 1:end]
            else:
                else_part = []
            if ok is True:
                out.extend(walk(then_part, env, map_id, event_id,
                                uncertain=uncertain, unknown=unknown, symbolic=symbolic))
            elif ok is False:
                out.extend(walk(else_part, env, map_id, event_id,
                                uncertain=uncertain, unknown=unknown, symbolic=symbolic))
            else:
                if uncertain is not None:
                    uncertain.append("%s:111" % (p[0] if p else "?"))
                # 判不了：两支都走（语义 = 都可能发生）；结果标 uncertain 由调用方处理
                out.extend(walk(then_part, env, map_id, event_id,
                                uncertain=uncertain, unknown=unknown, symbolic=symbolic))
                out.extend(walk(else_part, env, map_id, event_id,
                                uncertain=uncertain, unknown=unknown, symbolic=symbolic))
            i = end + 1
            continue
        if code == 102:
            # 选项：所有分支都可能被选（扫描时全走）；不判「选了哪个」
            end = _match_block_end(commands, i)
            branch = []
            j = i + 1
            while j < end:
                if commands[j].get("code") == 402:
                    if branch:
                        out.extend(walk(branch, env, map_id, event_id,
                                        uncertain=uncertain, unknown=unknown, symbolic=symbolic))
                    branch = []
                else:
                    branch.append(commands[j])
                j += 1
            if branch:
                out.extend(walk(branch, env, map_id, event_id,
                                uncertain=uncertain, unknown=unknown))
            i = end + 1
            continue
        if code == 121:                                  # 开关操作
            for sw in range(int(p[0]), int(p[1]) + 1):
                v = (p[2] == 0)                          # 0=ON, 1=OFF
                out.append({"kind": "switch", "id": sw, "value": v})
                env.switches.discard(sw) if not v else env.switches.add(sw)
        elif code == 122:                                # 变量操作
            vid = int(p[0])
            op = int(p[2])
            operand = p[3]
            val = int(p[4])
            if operand == 1:
                val = env.var(val)
            out.append({"kind": "var", "id": vid, "op": op, "value": val})
            cur = env.var(vid)
            if op == 0:
                cur = val
            elif op == 1:
                cur += val
            elif op == 2:
                cur -= val
            elif op == 3:
                cur *= val
            elif op == 4:
                cur = cur // val if val else 0
            elif op == 5:
                cur = cur % val if val else 0
            env.variables[vid] = cur
        elif code == 123:                                # 自身开关
            v = (p[1] == 0)
            out.append({"kind": "self_switch", "ch": p[0], "value": v})
            key = (map_id, event_id, p[0])
            if v:
                env.self_switches.add(key)
            else:
                env.self_switches.discard(key)
        elif code == 201:                                # 传送
            if p and p[0] == 0:
                out.append({"kind": "transfer", "map": int(p[1]),
                            "x": int(p[2]), "y": int(p[3])})
            else:
                if unknown is not None:
                    unknown.append("201:variable-destination")
        elif code == 117:                                # 公共事件
            out.append({"kind": "common", "id": int(p[0])})
            ce = None
            if env.common_events is not None and 0 <= int(p[0]) < len(env.common_events):
                ce = env.common_events[int(p[0])]
            if ce is not None:
                cmds = ce.get("commands") or []
                out.extend(walk(cmds, env, map_id, event_id,
                                uncertain=uncertain, unknown=unknown, symbolic=symbolic))
        elif code == 115:
            out.append({"kind": "exit"})
            if not symbolic:
                break
        elif code == 116:
            out.append({"kind": "erase"})
            if not symbolic:
                break
        elif code in (355, 655):                         # 脚本
            pass  # 只收「知道有脚本」，不执行
        elif code in (0, 101, 401, 108, 408, 106, 509, 104, 105,
                      210, 207, 209, 241, 242, 245, 223, 250, 126,
                      220, 221, 222, 214, 215, 224, 231, 232, 133,
                      134, 136, 137, 138, 139, 140, 141, 205, 127,
                      125, 301, 302, 303, 304, 605):
            pass
        else:
            if unknown is not None:
                unknown.append("code=%s" % code)
        i += 1
    return out
