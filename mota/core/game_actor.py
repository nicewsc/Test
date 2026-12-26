"""GameActor —— `★主角面板属性.rb` 的 Python 复刻。

把角色派生属性从 `State`（快照 + Data 表）+ 装备列表算出来，
公式与 `mota/_archive/out/scripts/93706232_★主角面板属性.rb`（2483 行）逐行对应，
权威参考值是 `mota/core/tests/fixtures/actor_gold.json`
（`battle_ref.rb --save ... --equips ... --actor-attrs` 的输出，22 个装备组合）。

Ruby 环境里几个关键语义（复刻时必须一致，全部实测过）：

* `$game_variables[i]`（`77770996_Game_Variables.rb`）：`@data[i]` 为 nil 或
  i>5000 时返回 **0**。所以本档快照里 `$game_variables[226]` 是 Integer 0，
  后面所有 `var226[k]` 裸访问走的是 Ruby `Integer#[]`（**位运算**），
  `0[26] == 0`，不会像 nil 那样炸掉，也不会像稀疏数组那样返回 nil。
* `$game_switches[i]` 同理，nil / 越界返回 **false**。
* `Integer(x)` 与 Ruby 的 `to_i` 都是向零截断（Python `int()`）；
  `Integer / Integer` 是向下取整（Python `//`），但任一边是 Float 就变真除法。
* 存档模式（`--save`）下 battle_ref **不调用 `Monster.equipLoad`**，
  所以 eset 的错位赋值（`22572262_装备属性拓展.rb:66-77`）不生效；
  第三章池的 14 件装备（8/12/15/18/21/22/42/57/59/139/140/145/147/150）
  本来也全不在 eset 名单里。
* 快照里没有的运行时全局量按下表取值（**都是假设**，与 battle_ref 的
  `refresh_replica` 对齐）：

  ================  =========  =====================================
  全局量            取值       说明
  ================  =========  =====================================
  ``$tuihua``       false      refresh_replica 里写死 false
  ``$fanzhuan``     false      同上
  ``$jinmo``        [0, 0]     同上
  ``$ymjl``         nil        同上
  ``$rate_list_3``  0.97**i    `57918130_伤害显示.rb:11-14` 脚本期常量
  ``$game_map``     alpha=0    灯光脚本被 battle_ref 跳过，effect_surface
                               由补丁提供 alpha=0（只影响装备 198 分支）
  ================  =========  =====================================
"""
from __future__ import annotations

import re
from typing import Any

from .marshal_reader import RubyObject, Table
from .state import State

__all__ = ["GameActor", "attr_of", "ruby_to_i", "ruby_to_f"]


def attr_of(obj: Any, key: str, default: Any = None) -> Any:
    """从 RubyObject / dict 里取字段（去掉 `@`）。"""
    if isinstance(obj, RubyObject):
        return obj.attrs.get(key, default)
    if isinstance(obj, dict):
        return obj.get(key, default)
    return default


# Ruby String#to_i / String#to_f：从头开始解析，遇到非法字符就停，解析不出就 0。
_INT_RE = re.compile(r"[ \t\n\v\f\r]*([+-]?\d+)")
_FLOAT_RE = re.compile(r"[ \t\n\v\f\r]*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)")


def ruby_to_i(s: str) -> int:
    m = _INT_RE.match(s)
    return int(m.group(1)) if m else 0


def ruby_to_f(s: str) -> float:
    m = _FLOAT_RE.match(s)
    return float(m.group(1)) if m else 0.0


def _num(v: Any, default: int = 0) -> Any:
    """nil → 0（Ruby 里 nil 参与算术会炸，这里的调用点都是 0 语义）。"""
    return default if v is None else v


def _rdiv(a: Any, b: Any) -> Any:
    """Ruby 的 `/`：Integer/Integer 向下取整，有 Float 参与就是真除法。"""
    a_int = isinstance(a, int) and not isinstance(a, bool)
    b_int = isinstance(b, int) and not isinstance(b, bool)
    if a_int and b_int:
        return a // b
    return a / b


# `$rate_list_3`（57918130_伤害显示.rb:11-14）：虚弱之诏用倍率，脚本期常量。
RATE_LIST_3: list[float] = [1.0]
for _i in range(1, 31):
    RATE_LIST_3.append(RATE_LIST_3[-1] * 0.97)

# 快照里没有的运行时全局量（见模块 docstring 的假设表）。
ASSUME_TUIHUA = False
ASSUME_FANZHUAN = False
ASSUME_JINMO = [0, 0]
ASSUME_YMJL = None
ASSUME_EFFECT_SURFACE_ALPHA = 0


# ---------------------------------------------------------------------------
# Monster.equipLoad 的大属性装备表（22572262_装备属性拓展.rb:5-59）。
# Monster.Load 末尾会调 equipLoad（1212556_怪物属性拓展.rb:898），所以无论
# 存档模式还是快照模式，这批改写都会在战斗计算之前生效。
#
# 元组字段与 eset 的形参一一对应（22572262:66-77）：
#     eset(id, atk, pdef, str, dex, int, price=nil)
#     $data_weapons[id].str_plus = atk    # 第 2 参
#     $data_weapons[id].dex_plus = pdef   # 第 3 参
#     $data_weapons[id].atk      = str    # 第 4 参
#     $data_weapons[id].pdef     = dex    # 第 5 参
#     $data_weapons[id].mdef     = int    # 第 6 参
#     price 不为 nil 时同时改写 price
# 即这里的元组是 (str_plus, dex_plus, atk, pdef, mdef, price)。
# ---------------------------------------------------------------------------
WEAPON_ESET: dict[int, tuple[int, int, int, int, int, int | None]] = {
    51: (1350, 0, 0, 30, 0, None),          # 水晶剑二阶
    63: (1350, 0, 0, 0, 0, None),           # 水晶剑（寒冰）
    68: (2000, 0, 0, 0, 0, None),           # 闪烁匕首
    76: (2700, 0, 0, 0, 80, None),          # 红杖2级
    79: (6000, 0, 120, 90, 120, None),      # 飓风长戟
    83: (4800, 0, 0, 0, 0, None),           # 秘银锤
    85: (5000, 0, 0, 0, 0, None),           # 漩涡
    86: (4000, 0, 0, 0, 0, None),           # 炎阳纹章
    106: (1500, 0, 0, 0, 0, None),
    107: (0, 1500, 0, 0, 0, None),
    108: (2500, 0, 0, 0, 0, None),
    109: (0, 2500, 0, 0, 0, None),
    117: (3000, 0, 0, 0, 0, None),          # 虚灵法杖D
    124: (24000, 0, 30, 140, 90, None),     # A杖
    125: (48000, 0, 50, 160, 110, None),    # 大A杖
    128: (80000, 0, 0, 150, 0, None),       # 影刃
    129: (6000, 0, 0, 0, 0, None),          # 大剑
    137: (150000, 0, 0, 0, 0, None),        # 折跃匕首
    161: (1200, 0, 20, 20, 20, None),       # 吸血鬼獠牙
    164: (6000, 0, 0, 0, 0, None),          # 紫罗兰战刃
    165: (1800, 0, 100, 0, 60, None),       # 海豹图腾
    166: (2400, 0, 0, 30, 90, None),        # 仙灵饰品
    183: (8000, 0, 0, 80, 80, None),        # 慧光
    184: (30000, 0, 80, 120, 80, None),     # 虚灵之刃
    180: (0, 0, 0, 0, 0, 1438000),          # 黯灭
    189: (0, 0, 160, 280, 160, 1745000),    # 绝刃
    75: (0, 0, 0, 150, 450, 1850000),       # 玲珑心
    195: (0, 0, 150, 250, 200, 1795000),    # 希瓦的守护
    120: (0, 0, 0, 0, 0, 1485000),          # 散魂剑
    197: (0, 0, 0, 0, 0, 1275000),          # 斯嘉蒂之眼
    198: (0, 0, 0, 0, 0, 2000000),          # 银月之晶
    132: (2000000, 0, 0, 0, 0, None),       # 恶魔刀锋
    200: (24000000, 0, 800, 800, 800, 10600000),  # 圣剑
    30: (12000000, 0, 0, 0, 0, 1500000),    # 圣者遗物
    67: (0, 0, 0, 0, 0, 1260000),           # 统御头盔
    29: (0, 0, 200, 200, 200, 2026500),     # 机械之心残
    160: (3000, 0, 80, 80, 80, None),       # 仙灵之心半
    181: (0, 0, 500, 0, 0, 1400000),        # 恐鳌之心
    182: (0, 0, 200, 200, 100, 1650000),    # 超凡缚灵锁
    191: (0, 0, 150, 230, 120, 1500000),    # 邪恶镰刀
    31: (0, 0, 110, 160, 230, 1450000),     # 暗影邪典
    194: (0, 0, 0, 500, 0, 1800000),        # 超凡否决挂饰
    201: (0, 0, 0, 0, 0, 9438000),          # 寂灭
    202: (0, 0, 0, 600, 1500, 9850000),     # 七巧玲珑心
    204: (0, 0, 0, 0, 0, 9485000),          # 辉耀
    205: (0, 0, 700, 700, 700, 10026500),   # 机械之心半
    216: (8000000, 0, 0, 0, 0, 1350000),    # 代达罗斯之殇
    221: (0, 0, 180, 140, 180, 1680000),    # 破晓天戟
    228: (0, 0, 0, 0, 600, 1850000),        # 血精石
    229: (0, 0, 0, 0, 0, 1438000),          # 怪蛇之息
    213: (0, 0, 166, 168, 166, 1489000),    # 克莱拉牧杖
    230: (0, 0, 60, 280, 60, 1018800),      # 死灵书1
    231: (0, 0, 110, 280, 110, 1318800),    # 死灵书2
    232: (0, 0, 160, 280, 160, 1745000),    # 死灵书3
    233: (0, 0, 200, 200, 200, 2026500),    # 神镜盾
}

# equipLoad 末尾的 4 条名字改写（22572262:60-63），影响名字段解析。
WEAPON_NAME_REWRITE: dict[int, str] = {
    75: "玲珑心:A800000:MD%60:SR0.6:SK337:SK399:MK0.1",
    118: "传奇仙灵饰品:MP2400:C600:SR0.4:MD%15:SK327",
    211: "永世法衣:D18:MD%30:MV0.2:MH2000000:A1200:SK383",
    228: "血精石:MP15000:SD50:MV0.2:SR0.4:MD%50:SK394",
}


def apply_weapon_eset(state: State) -> None:
    """复刻 ``Monster.equipLoad``（22572262_装备属性拓展.rb:4-63）。

    Ruby 侧在 ``Monster.Load`` 末尾统一调用（1212556:898），对
    ``$data_weapons`` 做一次性的数值/名字改写；本函数在第一个 GameActor
    构造时对 ``state`` 应用一次（每个 State 只应用一次，与 Ruby 的全局
    一次性语义一致）。GameActor 的 power1/2/3 读 `.atk/.pdef/.mdef`、
    str/dex 读 `.str_plus/.dex_plus`，必须先于任何属性计算。
    """
    if getattr(state, "eset_applied", False):
        return
    weapons = state.data.get("weapons")
    if not weapons:
        return
    for wid, (str_plus, dex_plus, atk, pdef, mdef, price) in WEAPON_ESET.items():
        if not (0 <= wid < len(weapons)) or weapons[wid] is None:
            continue
        attrs = weapons[wid].attrs
        attrs["str_plus"] = str_plus
        attrs["dex_plus"] = dex_plus
        attrs["atk"] = atk
        attrs["pdef"] = pdef
        attrs["mdef"] = mdef
        if price is not None:
            attrs["price"] = price
    for wid, name in WEAPON_NAME_REWRITE.items():
        if 0 <= wid < len(weapons) and weapons[wid] is not None:
            weapons[wid].attrs["name"] = name
    state.eset_applied = True  # type: ignore[attr-defined]  - 运行时标记


class GameActor:
    """当前出战角色（或指定装备组合下）的派生属性计算器。

    用法::

        st = State.from_save("mota/core/tests/fixtures/autosave3_easy.rxdata")
        a = GameActor(st, equips=[150, 147, 140, 145, 8, 8])
        a.str, a.dex, a.armorbreak ...

    ``equips=None`` 时用角色快照里的 ``@equip_id``。
    """

    def __init__(self, state: State, equips: list | None = None) -> None:
        self.state = state
        # Monster.equipLoad 的 eset 改写先于一切属性计算（见函数 docstring）
        apply_weapon_eset(state)
        actor = state.actor()
        self._actor_obj = actor
        self.name = str(attr_of(actor, "name", "") or "")
        self.actor_id = int(_num(attr_of(actor, "actor_id"), 0))
        self.class_id = int(_num(attr_of(actor, "class_id"), 0))
        self.level = int(_num(attr_of(actor, "level"), 1))
        self.hp = _num(attr_of(actor, "hp"), 0)
        self.sp = _num(attr_of(actor, "sp"), 0)
        self.skills = [int(s) for s in (attr_of(actor, "skills") or [])]
        self.states = [int(s) for s in (attr_of(actor, "states") or [])]
        turns = attr_of(actor, "states_turn") or {}
        self.states_turn = {int(k): v for k, v in dict(turns).items()}
        # 快照里保存好的六个 *_plus（base_* 不查成长曲线，直接用它们）
        self.str_plus = int(_num(attr_of(actor, "str_plus"), 0))
        self.dex_plus = int(_num(attr_of(actor, "dex_plus"), 0))
        self.agi_plus = int(_num(attr_of(actor, "agi_plus"), 0))
        self.int_plus = int(_num(attr_of(actor, "int_plus"), 0))
        self.maxhp_plus = int(_num(attr_of(actor, "maxhp_plus"), 0))
        self.maxsp_plus = int(_num(attr_of(actor, "maxsp_plus"), 0))
        # str/dex 计算时写的标志位（Ruby @str_minus / @str_extra / ...）
        self.str_minus = False
        self.str_extra = False
        self.dex_minus = False
        self.dex_extra = False
        self.power1_minus = False
        self.power2_minus = False
        self.power3_minus = False

        if equips is None:
            equips = attr_of(actor, "equip_id") or []
        self.equip_id: list = list(equips)

    # ------------------------------------------------------------- 全局量

    def _var(self, index: int) -> Any:
        """`$game_variables[index]`：nil / 越界 → 0（Game_Variables#[]）。"""
        if index > 5000:
            return 0
        value = self.state.var(index)
        return 0 if value is None else value

    def _var_elem(self, index: int, key: int) -> Any:
        """`$game_variables[index][key]`。

        Ruby 里按存的实际类型分派：Array → 元素（越界 nil）；
        Integer → `Integer#[]` 位运算（0/1）；这里补一个 nil → 0 的兜底。
        """
        value = self._var(index)
        if isinstance(value, (list, tuple)):
            return value[key] if 0 <= key < len(value) else None
        if isinstance(value, bool):
            return 0
        if isinstance(value, int):
            return (value >> key) & 1 if key >= 0 else 0
        if isinstance(value, float):
            return int(value) >> key & 1 if key >= 0 else 0
        return 0

    def _v226(self, key: int) -> Any:
        return self._var_elem(226, key)

    def _v181(self, key: int) -> Any:
        return self._var_elem(181, key)

    def _switch(self, index: int) -> bool:
        """`$game_switches[index]`：nil / 越界 → false。"""
        return self.state.switch(index)

    def _tuihua(self) -> bool:
        """`$tuihua`：快照里没有，按 refresh_replica 的 false 处理（假设）。"""
        return ASSUME_TUIHUA

    def _jinmo(self, i: int) -> int:
        """`$jinmo[i]`：快照里没有，按 [0, 0] 处理（假设）。"""
        return ASSUME_JINMO[i] if i < len(ASSUME_JINMO) else 0

    def _rate_list_3(self, i: int) -> float:
        return RATE_LIST_3[i] if 0 <= i < len(RATE_LIST_3) else 1.0

    # ------------------------------------------------------------- 数据表

    def _weapon(self, wid: Any) -> RubyObject | None:
        weapons = self.state.data.get("weapons") or []
        if wid is None or not isinstance(wid, int) or not (0 <= wid < len(weapons)):
            return None
        return weapons[wid]

    @staticmethod
    def _wattr(weapon: RubyObject | None, key: str, default: Any = 0) -> Any:
        """读武器字段。rgss_shim 对缺字段的默认值：数值 0、name 类 ''。"""
        if weapon is None:
            return default
        value = weapon.attrs.get(key)
        if value is None:
            if key in ("name", "description", "icon_name"):
                return ""
            if key in ("plus_state_set", "minus_state_set", "element_set"):
                return []
            return 0
        return value

    def _segments(self, wid: Any) -> list[str]:
        """`$data_weapons[i].name.split(':')`。"""
        w = self._weapon(wid)
        if w is None:
            return []
        return str(self._wattr(w, "name", "")).split(":")

    def _skill(self, sid: Any) -> RubyObject | None:
        return self.state.skill(int(sid)) if sid is not None else None

    def _skill_name(self, sid: Any) -> str:
        s = self._skill(sid)
        return str(attr_of(s, "name", "") or "") if s is not None else ""

    def _actor_level(self, aid: int) -> int:
        actors = self.state.actors
        data = attr_of(actors, "data") if isinstance(actors, RubyObject) else actors
        if isinstance(data, (list, tuple)) and 0 <= aid < len(data) and data[aid] is not None:
            return int(_num(attr_of(data[aid], "level"), 0))
        return 0

    def _rpg_actor(self, aid: int) -> RubyObject | None:
        actors = self.state.data.get("actors") or []
        if 0 <= aid < len(actors):
            return actors[aid]
        return None

    def _parameters(self, x: int, y: int) -> int:
        """`$data_actors[@actor_id].parameters[x, y]`（Table 索引）。"""
        rpg = self._rpg_actor(self.actor_id)
        params = attr_of(rpg, "parameters") if rpg is not None else None
        if isinstance(params, Table):
            try:
                return int(params[x, y])
            except IndexError:
                return 0
        return 0

    # ------------------------------------------------------------- 背包

    def _party_hash(self, key: str) -> dict:
        party = self.state.party
        value = attr_of(party, key) if party is not None else None
        return dict(value) if isinstance(value, dict) else {}

    def _weapon_number(self, wid: int) -> int:
        """`$game_party.weapon_number(id)`。

        假设：换装备（equip_apply）对背包的增减不影响这里查的 id
        （217/132/34/178/177/176/121/122/146/179 都不在装备槽替换链上）。
        """
        return int(_num(self._party_hash("weapons").get(wid), 0))

    def _item_number(self, iid: int) -> int:
        return int(_num(self._party_hash("items").get(iid), 0))

    def _party_actor_ids(self) -> list[int]:
        """`$game_party.actors` 里各角色的 id。

        假设：Python 侧 Marshal 对 party.actors → $game_actors 的对象链接
        解不出来（读成 [None]），本档 party=[actor1]，actor1 不进 any case、
        也不是 actor 3，两种读法等价。
        """
        actors = attr_of(self.state.party, "actors") or []
        ids = []
        for a in actors:
            aid = attr_of(a, "actor_id")
            if aid:
                ids.append(int(aid))
        return ids

    def _bluehat_in_party(self) -> bool:
        """`$game_party.actors.include?($game_actors[3])` 且 actor3.level==3。

        Ruby 的 Array#include? 对 Game_Actor 走 Object#==（对象身份）。
        存档 Marshal.load 后 $game_party.actors 的 Game_Actor 与
        $game_actors[3] 是两个不同实例 → false（之前用 actor_id 判成 True，
        437 档小蓝帽 Lv3 入队后多了 +5 护盾就会算错）。
        """
        actors = attr_of(self.state.party, "actors") or []
        data = attr_of(self.state.actors, "data") if self.state.actors is not None else None
        if not (isinstance(data, (list, tuple)) and len(data) > 3 and data[3] is not None):
            return False
        return any(a is data[3] for a in actors) and self._actor_level(3) == 3

    # ------------------------------------------------------------- BUFF

    def check_buff(self, buff_id: int) -> bool:
        """`Game_Actor#check_buff`（82264575_主角BUFF处理.rb:49-55）。"""
        buffs = self._var(232)
        if buffs == 0 or not isinstance(buffs, (list, tuple)):
            return False
        for j in buffs:
            if j and j[0] == buff_id:
                return True
        return False

    def del_all_buff(self) -> None:
        """`15:81` del_all_buff：战斗中只做 var232 的删除（$nowbattle=true）。"""
        v = self._var(232)
        if v == 0 or not isinstance(v, list):
            return
        if self.check_buff(39):                         # 刷新球
            self.state.set_var(183, [0] * 12)
        dels = []
        for j in v:
            if j and len(j) > 4 and j[4] is None \
                    and j[0] not in (32, 46, 47, 25):
                dels.append(j)
        for j in dels:
            while j in v:
                v.remove(j)

    def get_buff_time(self, buff_id: int) -> int:
        """`Game_Actor#get_buff_time`（82264575_主角BUFF处理.rb:63-69）。"""
        buffs = self._var(232)
        if buffs == 0 or not isinstance(buffs, (list, tuple)):
            return 0
        for j in buffs:
            if j and j[0] == buff_id:
                return _num(j[1], 0)
        return 0

    def get_buff_lv(self, buff_id: int) -> int:
        """`Game_Actor#get_buff_lv`（82264575_主角BUFF处理.rb:56-62）。"""
        buffs = self._var(232)
        if buffs == 0 or not isinstance(buffs, (list, tuple)):
            return 0
        for j in buffs:
            if j and j[0] == buff_id:
                return _num(j[2], 0)
        return 0

    # ------------------------------------------------------------- 技能总览

    def _calc_all_skill(self, special: bool = False) -> list[int]:
        """`Game_Actor#all_skill`（★主角面板属性.rb:2310-2423）。"""
        data: list[int] = []
        if self._var(285) == 0:  # 装备技能（SK 后缀，可为 337-399）
            for i in self.equip_id:
                if i is None:
                    continue
                for j in self._segments(i):
                    if j[:2] == "SK":
                        for k in j[2:].split("-"):
                            data.append(ruby_to_i(k))
        for aid in self._party_actor_ids():  # 同伴技能
            if aid == 3:
                lv = self._actor_level(3)
                if lv == 1:
                    data += [264, 265]
                if lv == 3:
                    data += [150, 152]
            elif aid == 4:
                data += [264, 265]
            elif aid == 5:
                if self._actor_level(5) == 2:
                    data.append(173)
                data.append(303 if self._switch(285) else 302)
            elif aid == 7:
                data.append(165)
                data.append(303 if self._switch(285) else 302)
            elif aid == 8:
                if self._actor_level(8) != 2:
                    data += [282, 380]
            elif aid == 9:
                data.append(389)
            elif aid == 11:
                data += [395, 396]
            elif aid == 12:
                data += [301, 366]
            elif aid == 13:
                data += [351, 384]
            elif aid == 14:
                data.append(20)
        if self._switch(226):  # 岚德启主战
            data += [380, 282]
        if self._switch(220):  # 灵魂燃烧
            data.append(163)
        if self._switch(259):  # 二号战场
            data.append(330)
        if self.check_buff(40):  # 圣光卡牌
            data.append(371)
        if self.check_buff(41):  # 闪电卡牌
            data += [264, 265]
        if self.check_buff(42):  # 火焰卡牌
            data.append(173)
        if self.check_buff(43):  # 灵魂卡牌
            data += [152, 163]
        if self.check_buff(44):  # 梦魇卡牌
            data.append(303 if self._switch(285) else 302)
        if self.check_buff(45):  # 缴械卡牌
            data.append(165)
        data2 = list(self.skills)
        if special:  # 特殊情况技能（$game_variables[183]）
            for value in (self._var(183) or []):
                if isinstance(value, int) and value > 0 and value not in data2:
                    data2.append(value)
        return data2 + data

    def _calc_decelresi(self) -> float:
        """减速抗性（★主角面板属性.rb:2053-2081）。"""
        n = 1.0
        if 197 in self.equip_id:
            n *= 0.55
        if 195 in self.equip_id:
            n *= 0.75
        if 207 in self.equip_id:
            n *= 0.8
        if 65 in self.equip_id:
            n *= 0.8
        if 226 in self.equip_id:
            n *= 0.8
        if self._var(231) > 0 and self._var(231) in self.equip_id:
            if self._var(237) != 0:
                for i in self._var(237):
                    if i and i[0] == 211:  # 灼魂虹吸
                        n *= 0.65
        return n

    # ------------------------------------------------------------- power1/2/3

    def _effect_alpha(self):
        """`$game_map.effect_surface.alpha`：存档 Game_Map 的 effect_surface.a（378=0 白天 / 379=105 夜）。"""
        a = getattr(self.state, "effect_alpha", None)
        return 0 if a is None else _num(a)

    def _power_common_head(self, var_index: int, field: str, dim: int) -> float:
        """power1/2/3 的公共段（★主角面板属性.rb:161-213 / 253-298 / 339-384）。

        power1 读 `.atk`、power2 读 `.pdef`、power3 读 `.mdef`（不是 _plus）；
        `MA<n>` 后缀只作用于 var154 选中的那一维。
        """
        n = _num(self._var(var_index))
        for i in self.equip_id:
            if i is None:
                continue
            w = self._weapon(i)
            if not self._switch(307) and w is not None:
                n += _num(self._wattr(w, field))
            if self._var(154) == dim and w is not None:
                for j in self._segments(i):
                    if j[:2] == "MA":
                        n += ruby_to_i(j[2:])
        if 65 in self.equip_id:  # 极限法球特殊判断
            check = True
            jxfq = 0
            for j in self.equip_id:
                if j == 65:
                    jxfq += 1
                if j is not None and j != 0 and j != 65:
                    price = _num(self._wattr(self._weapon(j), "price"))
                    if 120000 <= price <= 500000:
                        check = False
                        break
            if check and 186 not in self.equip_id:
                n += 200 * jxfq
        if self._var(226) != 0:  # 天赋开启
            n += _num(self._v226(dim)) * 10
            if self._v226(10 + dim) is not None:
                n += min(_num(self._v226(10 + dim)), 6) * 20
            if self._v226(33) is not None:
                n += _num(self._v226(33)) * 14
        return n

    def _power_common_tail(self, n: float, base_power: float, sacrifice: dict) -> int:
        """power1/2/3 的公共尾段（★主角面板属性.rb:214-251 / 300-337 / 386-429）。"""
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    case = i[0]
                    if case in sacrifice:
                        n += int(base_power * sacrifice[case])
        if 67 in self.equip_id and self._v181(67) > 50:  # 统御头盔
            n += int(base_power * 0.03)
        if self._var(232) != 0:  # 命运之笔 debuff
            if self.get_buff_time(11) > 0:
                self.power1_minus = True
                if self.get_buff_time(11) > 30:
                    return 0
                n *= self._rate_list_3(min(self.get_buff_time(11), 30))
        cfzb = 0
        for j in self.equip_id:
            if j is not None and j != 0:
                if _num(self._wattr(self._weapon(j), "price")) >= 720000:
                    cfzb += 1
        if (cfzb > 3 and self.level < 36) or (cfzb > 2 and not self._switch(2150)):
            n *= 0.1
        return int(n)

    def _calc_power1(self) -> int:
        """三维·力量（★主角面板属性.rb:161-252）。"""
        if self._var(154) == 0:
            return 0
        self.power1_minus = False
        n = self._power_common_head(151, "atk", 1)
        if (217 in self.equip_id or self._weapon_number(217) > 0) and \
           (179 in self.equip_id or self._weapon_number(179) > 0):
            if self.level <= 31 and self._var(313) == 1:  # 铸件绑定
                n += 130
        if 222 in self.equip_id and self._v181(222) == -1:  # 先锋盾
            n -= 80
        if 223 in self.equip_id and self._v181(223) == -1:  # 天堂之戟
            n -= 160
        if self._var(371) in (4, 5):  # 支配领悟
            n += 0.1 * _num(self._var(309))
        base_power1 = n
        if 228 in self.equip_id:  # 血精石
            if self._v226(11) == 6 and self._v226(12) == 6 and self._v226(13) == 6:
                if self._v226(36) == 3:
                    n = max(n, self._calc_power3())
        return self._power_common_tail(n, base_power1, {16: 0.025, 212: 0.08})

    def _calc_power2(self) -> int:
        """三维·敏捷（★主角面板属性.rb:253-338）。"""
        if self._var(154) == 0:
            return 0
        self.power2_minus = False
        n = self._power_common_head(152, "pdef", 2)
        if (217 in self.equip_id or self._weapon_number(217) > 0) and \
           (178 in self.equip_id or self._weapon_number(178) > 0):
            if self.level <= 31 and self._var(313) == 2:  # 铸件绑定
                n += 130
        if self._var(371) in (4, 5):  # 支配领悟
            n += 0.1 * _num(self._var(309))
        base_power2 = n
        if 228 in self.equip_id:  # 血精石
            if self._v226(11) == 6 and self._v226(12) == 6 and self._v226(13) == 6:
                if self._v226(36) == 3:
                    n = max(n, self._calc_power3())
        return self._power_common_tail(n, base_power2, {16: 0.025, 212: 0.08})

    def _calc_power3(self) -> int:
        """三维·智力（★主角面板属性.rb:339-430）。"""
        if self._var(154) == 0:
            return 0
        self.power3_minus = False
        n = self._power_common_head(153, "mdef", 3)
        if (217 in self.equip_id or self._weapon_number(217) > 0) and \
           (177 in self.equip_id or self._weapon_number(177) > 0):
            if self.level <= 31 and self._var(313) == 3:  # 铸件绑定
                n += 130
        if self._var(371) in (4, 5):  # 支配领悟
            n += 0.1 * _num(self._var(309))
        base_power3 = n
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    case = i[0]
                    if case == 10:
                        n += int(base_power3 * 0.04)
                    elif case == 16:
                        if self._switch(310):
                            n += int(base_power3 * 0.025)
                    elif case == 104:
                        n += int(base_power3 * 0.05)
                    elif case == 212:
                        if self._switch(310):
                            n += int(base_power3 * 0.08)
        if 67 in self.equip_id and self._v181(67) > 50:  # 统御头盔
            n += int(base_power3 * 0.03)
        if self._var(232) != 0:
            if self.get_buff_time(11) > 0:
                self.power3_minus = True
                if self.get_buff_time(11) > 30:
                    return 0
                n *= self._rate_list_3(min(self.get_buff_time(11), 30))
        cfzb = 0
        for j in self.equip_id:
            if j is not None and j != 0:
                if _num(self._wattr(self._weapon(j), "price")) >= 720000:
                    cfzb += 1
        if (cfzb > 3 and self.level < 36) or (cfzb > 2 and not self._switch(2150)):
            n *= 0.1
        if 228 in self.equip_id:  # 血精石（等级封顶）
            if self.level >= 36:
                n = min(n, 1600 + (self.level - 31) * 100)
            else:
                n = min(n, 1600 + max((self.level - 30) * 100, 0))
        return int(n)

    # ------------------------------------------------------------- 穿甲

    def _calc_armorbreak(self) -> int:
        """穿甲（★主角面板属性.rb:1072-1153）。"""
        n: Any = 0
        n += self._calc_power1() // 10  # Ruby Integer/Integer 向下取整
        zllab = 0
        if self.level >= 21 and not self._switch(259) and not self._switch(168):
            n *= 0.5
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                if i == 164:
                    zllab += 1
                for j in self._segments(i):
                    if j[:2] == "BA":
                        n += ruby_to_i(j[2:])
        if not self._tuihua():  # 魔王降临
            for idx, k in enumerate(self.skills):
                if self._skill_name(k).startswith("魔王降临"):
                    a = str(self._var_elem(180, idx)).split("-")
                    n += ruby_to_i(a[0])
        if 164 in self.equip_id:  # 紫罗兰战刃（shield 是 Float → 真除法）
            n += min(_rdiv(self._calc_shield(), 6), 30)
        if zllab >= 2:  # 紫罗兰
            if self.level >= 26:
                n += 10 * (zllab - 1)
            if self.level < 26:
                n += 5 * (zllab - 1)
        if 170 in self.equip_id:  # 金箍棒
            n += _rdiv(self._calc_maxsp(), 200)
        elif 180 in self.equip_id:  # 黯灭
            n += _rdiv(self._calc_shield(), 7) + _rdiv(self._calc_maxsp(), 200)
            if self.level >= 36:
                n += 30
        elif 229 in self.equip_id:  # 怪蛇
            if self.level >= 36:
                n += 30
        if (124 in self.equip_id or 125 in self.equip_id) and 186 in self.equip_id:
            if self.get_buff_time(26) > 0:  # 能量爆发
                n += min(0.8 * _num(self._v181(186)), 40)
            else:
                n += min(0.4 * _num(self._v181(186)), 20)
        elif (124 in self.equip_id or 125 in self.equip_id) and 67 in self.equip_id:
            if self.get_buff_time(26) > 0:
                if 125 in self.equip_id:
                    n += min(0.8 * _num(self._v181(67)), 80)
                if 124 in self.equip_id:
                    n += min(0.8 * _num(self._v181(67)), 40)
            else:
                if 125 in self.equip_id:
                    n += min(0.4 * _num(self._v181(67)), 40)
                if 124 in self.equip_id:
                    n += min(0.4 * _num(self._v181(67)), 20)
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 3:
                        n += 6
                    elif i[0] == 101:
                        n += 7
                    elif i[0] == 201:
                        n += 20
        if 137 in self.equip_id:  # 折跃匕首
            if self.level < 36:
                n *= 1.2
        elif 115 in self.equip_id:  # 闪灵
            if self.level < 36:
                n *= 1.2
            if self.level >= 36:
                n *= 1.1
        if self._switch(183):  # 星界
            n = min(n, 66)
        n = min(max(n, 0), 99999999)
        return n

    # ------------------------------------------------------------- 回血速度

    def _calc_hprecover(self):
        """回血速度（★主角面板属性.rb:459-613）。

        base_str 里恐鳖之戒 147 的分支会调它，所以必须先于 str 实现。
        """
        if self._switch(274) or self._switch(183):  # 冰川难度
            return 0
        n: Any = _num(self._var(155))
        if self._var(226) != 0:  # 天赋开启 自然之助
            if self._v226(16) is not None:
                n += _num(self._v226(16)) * 600
        if n > 0:
            n *= 1 + self._calc_power1() * 0.01
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:1] == "A":
                        n += ruby_to_f(j[1:])
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    case = i[0]
                    if case == 6:
                        n += self._calc_power1() * 18
                    elif case == 103:
                        n += self._calc_power1() * 30
                    elif case == 207:  # 生命永存
                        if self.hp < 0.3 * self._calc_maxhp():
                            n *= 6
                        if self.hp >= 0.3 * self._calc_maxhp():
                            n *= 4.5
        if self._switch(166):  # 妖精之泉
            n += 2000
        if not self._switch(69) and not self._tuihua():  # 冰川2
            if self._var(284) == 254:
                for idx, k in enumerate(self.skills):
                    if self._skill_name(k).startswith("冰海之川"):
                        a = str(self._var_elem(180, idx)).split("-")
                        n += _rdiv(self._calc_maxhp(), ruby_to_i(a[2]))
                        if self._var(226) != 0:  # 暗影之境-川
                            if _num(self._v226(32)) >= 1:
                                n += self._calc_magicpower() * (0.15 + 0.25 * _num(self._v226(32)))
            if self._var(284) in (328, 331):
                for idx, k in enumerate(self.skills):
                    if self._skill_name(k).startswith("川潮悲歌"):
                        n += _rdiv(self._calc_maxhp(), 5000)
        if 181 in self.equip_id and self.level >= 36:  # 恐鳌之心
            n += 1980000
        if 32 in self.equip_id or 29 in self.equip_id:  # 林肯法球/机械之心
            n += 0.0005 * self._calc_maxhp()
        elif 65 in self.equip_id:  # 极限法球
            n += 0.0005 * self._calc_maxhp()
        # Ruby 侧这里会把 var181[185] 从 nil 原地改成 0；效果都是 +0*5。
        n += _num(self._v181(185)) * 5  # 魔法芒果
        x = 0
        if self._weapon_number(176) > 0:  # 仙灵之火
            x += self._weapon_number(176)
        n += x * 1000 + x * (x - 1) * 500
        if self._var(371) in (1, 5):  # 物理领悟
            n += 1000 * _num(self._var(309))
        if not self._tuihua():  # 灵魂支配
            soul = self._var(199)
            v197 = _num(self._var(197))
            if soul == 1:
                n += int(v197 * 0.2)
            elif soul == 2:
                n += int(v197)
            elif soul == 3:
                n += int(v197 * 2)
            elif soul == 4:
                n += int(v197 * 5)
        if 190 in self.equip_id:  # 梅肯
            n += min(_rdiv(self.dex_plus + 999, 100), 60000)
        elif 195 in self.equip_id:  # 希瓦的守护
            n += 0.006 * (self.dex_plus + 999)
        smhf = 1
        for s in self._calc_all_skill():
            if s == 389:  # 神力恩泽
                n += 250000
                smhf += 0.15
        if 161 in self.equip_id:  # 吸血鬼獠牙
            n = n / 2
        if _num(self._v226(26)) >= 1:  # 傲慢之心2
            n = n / 2
        if 181 in self.equip_id:  # 恐鳌之心
            smhf += 0.5
        elif 158 in self.equip_id:  # 恐鳌之戒2
            smhf += 0.25
        elif 147 in self.equip_id:  # 恐鳖之戒1
            smhf += 0.2
        if 29 in self.equip_id:  # 机械之心
            smhf += 0.3
        elif 32 in self.equip_id:  # 林肯法球
            smhf += 0.018 * _num(self._v226(29))
        if self.get_buff_time(30) > 0:  # 堕落吞噬
            smhf *= -1
        n *= smhf
        if 131 in self.equip_id:  # 血棘 debuff
            cqzb = 0
            for j in self.equip_id:
                if j is not None and j != 0:
                    price = _num(self._wattr(self._weapon(j), "price"))
                    if price >= 120000 and j not in (34, 132, 177, 178, 179):
                        cqzb += 1
            if 186 in self.equip_id:
                cqzb += 1
            if 223 in self.equip_id:  # 天堂之戟
                n -= 0.063 * (self.str_plus + 999) * cqzb
            else:
                n -= 0.09 * (self.str_plus + 999) * cqzb
        if 189 in self.equip_id:  # 绝刃 debuff
            if 223 in self.equip_id:
                n -= 0.245 * (self.str_plus + 999)
            else:
                n -= 0.35 * (self.str_plus + 999)
        n -= _num(self._var(192))
        return n

    # ------------------------------------------------------------- 基本力量

    def _calc_base_str(self):
        """基本力量（★主角面板属性.rb:1544-1670）。

        注意：不查 `$data_classes` 的成长曲线，直接用快照的 `@str_plus`；
        装备读 `.str_plus` 字段（不是 atk）。
        """
        n: Any = 0
        szyw = 0
        zllat = 0
        baseatk = self.str_plus + 999
        for i in self.equip_id:
            if i is not None:
                w = self._weapon(i)
                n += _num(self._wattr(w, "str_plus")) if w is not None else 0
            w = self._weapon(i)
            if i is not None and w is not None:
                if self._wattr(w, "animation1_id") == 1:
                    continue
                if i == 157:
                    n += min(_rdiv(self.str_plus + 999, 10), 5000)
                if i == 30:
                    szyw += 1
                    if szyw > 1:
                        n -= 12000000
                if i == 164:
                    zllat += 1
                for j in self._segments(i):
                    if j[:2] == "ST":
                        value = ruby_to_i(j[2:]) * 0.01
                        n += (self.str_plus + 999) * value
        if self._var(226) != 0:  # 天赋开启
            if self._v226(26) is not None:
                n += baseatk * _num(self._v226(26)) * 0.01
        if 198 in self.equip_id:  # 银月之晶
            if self._effect_alpha() > 50 or ASSUME_YMJL is not None:
                n += 0.4 * baseatk
        if (137 in self.equip_id or 115 in self.equip_id) and self.check_buff(48):
            n += 0.125 * baseatk * self.get_buff_time(48)
        if 29 in self.equip_id:  # 机械之心
            n += (0.25 * self.sp / self._calc_maxsp()) * baseatk
        if 30 in self.equip_id:  # 圣者遗物
            n += 0.5 * baseatk
        if (217 in self.equip_id or self._weapon_number(217) > 0) and \
           (132 in self.equip_id or self._weapon_number(132) > 0):
            if self.level <= 31 and self._var(313) == 4:  # 铸件绑定
                n += 0.12 * baseatk
        if zllat >= 2:  # 紫罗兰
            if self.level >= 26:
                n += 0.05 * (zllat - 1) * baseatk
            if self.level < 26:
                n += 0.025 * (zllat - 1) * baseatk
        if (67 in self.equip_id or 186 in self.equip_id) and self.check_buff(25):
            n += _num(self._var(298))
        if self._var(199) in (5, 6):  # 灵魂支配
            for idx, k in enumerate(self.skills):
                if self._skill_name(k).startswith("灵魂支配"):
                    a = str(self._var_elem(180, idx)).split("-")
                    if not self._tuihua():
                        n += _num(self._var(197)) * ruby_to_i(a[1])
                    else:
                        n += max(_num(self._var(197)) - _num(self._var(198)), 0) * ruby_to_i(a[1])
        if 172 in self.equip_id:  # 纷争面纱
            n += 1.3 * self._calc_power3() * (self.str_plus + 999) / 10000
            if self._v181(172) == -1:
                n += 0.333 * self._calc_magicpower()
        elif 89 in self.equip_id:  # 洞察烟斗
            n += min(_rdiv(self._calc_magicpower(), 3), 8000)
        elif 75 in self.equip_id:  # 玲珑心
            n += 2.5 * self._calc_power3() * (self.str_plus + 999) / 10000
        if 152 in self.equip_id:  # 以太之镜
            n += min(_rdiv(self._calc_magicpower(), 4), 2000)
        if 141 in self.equip_id and self.level >= 16:
            n += 250
        if 181 in self.equip_id:  # 恐鳌之心
            if self._calc_hprecover() > 0:
                n += self._calc_hprecover() * 2
        elif 158 in self.equip_id:  # 恐鳌之戒2
            if self._calc_hprecover() > 0:
                n += min(self._calc_hprecover() * 1.6, 80000)
        elif 147 in self.equip_id:  # 恐鳖之戒1
            if self._calc_hprecover() > 0:
                n += min(self._calc_hprecover() * 1.5, 4000)
        if 120 in self.equip_id:  # 散魂剑
            v120 = _num(self._v181(120))
            if self.level > 32:
                n += 100000 * v120
            if self.level <= 32:
                n += 40000 * v120
        if (217 in self.equip_id or self._weapon_number(217) > 0) and \
           (132 in self.equip_id or self._weapon_number(132) > 0):
            if self.level <= 31 and self._var(313) == 4:  # 铸件绑定
                n += 1600000
        if (122 in self.equip_id or self._weapon_number(122) > 0):  # 强者王冠
            if not self._switch(193) and self._v181(122) != -1:
                v378 = _num(self._var(378))
                if v378 <= 700:
                    n += 500 * v378
                if 700 < v378 <= 2000:
                    n += 350000 + 200 * (v378 - 700)
                if v378 > 2000:
                    n += 610000 + 50 * (v378 - 2000)
        if self._item_number(44) > 0:  # 圣者遗物（道具）
            n += 1000
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 1:
                        n += _rdiv(self.str_plus + 999, 50)
                    elif i[0] == 101:
                        n += _rdiv(self.str_plus + 999, 40)
                    elif i[0] == 205:  # 毁灭之星
                        n += _rdiv(self.str_plus + 999, 20)
        return min(_num(n), 9999999999999999999999)

    # ------------------------------------------------------------- 力量 / 灵巧

    def _state_rate(self, key: str) -> float:
        """`for i in @states; n *= $data_states[i].xxx_rate / 100.0`。"""
        table = self.state.data.get("states") or []
        rate = 1.0
        for sid in self.states:
            st = table[sid] if 0 <= sid < len(table) else None
            value = attr_of(st, key) if st is not None else None
            rate *= _num(value, 100) / 100.0
        return rate

    def _state_add(self, key: str) -> float:
        """`for i in @states; n += $data_states[i].xxx`（eva 用）。"""
        table = self.state.data.get("states") or []
        total = 0
        for sid in self.states:
            st = table[sid] if 0 <= sid < len(table) else None
            total += _num(attr_of(st, key), 0)
        return total

    def _true_red_blood(self, plus: bool) -> bool:
        """真红血脉（switch206）：有技能时 ×1.1（str）/×0.9（dex）。

        返回是否命中（用于 @str_extra / @dex_minus 标志）。
        """
        if not (self._switch(206) and not self._tuihua()):
            return False
        for k in self.skills:
            if self._skill_name(k).startswith("真红血脉"):
                return True
        return False

    def _calc_str(self):
        """力量（★主角面板属性.rb:1408-1469）。"""
        if self.check_buff(14) or ASSUME_FANZHUAN:
            self.dex_minus = False
            self.dex_extra = False
            n: Any = max(min(self._calc_base_dex() + (self.dex_plus + 999) * (1 + self._calc_power1() * 0.001),
                             999999999), 0)
            n *= self._state_rate("dex_rate")
            if self._true_red_blood(False):  # 真红血脉（dex 侧 ×0.9）
                n *= 0.9
                self.dex_minus = True
            if self._var(232) != 0:
                if self.get_buff_time(9) > 0 and 65 not in self.equip_id:  # 极限法球
                    self.dex_minus = True
                    if self.get_buff_time(9) > 30:
                        return 0
                    n *= self._rate_list_3(min(self.get_buff_time(9), 30))
                for j in self._var(232):
                    if j and j[0] == 16:  # 结晶
                        n += (self.dex_plus + 999) * _num(j[2]) * 0.01
                        self.dex_extra = True
                        break
        else:
            self.str_minus = False
            self.str_extra = False
            n = max(min(self._calc_base_str() + (self.str_plus + 999) * (1 + self._calc_power2() * 0.001),
                        999999999), 0)
            n *= self._state_rate("str_rate")
            if self._true_red_blood(True):  # 真红血脉（str 侧 ×1.1）
                n *= 1.1
                self.str_extra = True
            if self._var(232) != 0:
                if self.get_buff_time(9) > 0 and 65 not in self.equip_id:  # 极限法球
                    self.str_minus = True
                    if self.get_buff_time(9) > 30:
                        return 0
                    n *= self._rate_list_3(min(self.get_buff_time(9), 30))
        return min(max(int(n), 0), 999999999)

    def _calc_base_dex(self):
        """基本灵巧（★主角面板属性.rb:1674-1732）。"""
        n: Any = 0
        basedex = self.dex_plus + 999
        for i in self.equip_id:
            if i is not None:
                w = self._weapon(i)
                n += _num(self._wattr(w, "dex_plus")) if w is not None else 0
            w = self._weapon(i)
            if i is not None and w is not None:
                if self._wattr(w, "animation1_id") == 1:
                    continue
                for j in self._segments(i):
                    if j[:2] == "PT":
                        value = ruby_to_i(j[2:]) * 0.01
                        n += (self.dex_plus + 999) * value
        if self._var(226) != 0:  # 天赋开启
            if self._v226(26) is not None:
                n += basedex * _num(self._v226(26)) * 0.01
        if 198 in self.equip_id:  # 银月之晶
            if self._effect_alpha() > 50 or ASSUME_YMJL is not None:
                n += 0.4 * basedex
        if 29 in self.equip_id:  # 机械之心
            n += (0.25 * self.sp / self._calc_maxsp()) * basedex
        if (67 in self.equip_id or 186 in self.equip_id) and self.check_buff(25):
            n += _num(self._var(299))
        if 172 in self.equip_id:  # 纷争面纱
            n += 1.3 * self._calc_power3() * (self.dex_plus + 999) / 10000
            if self._v181(172) == -1:
                n += 0.333 * self._calc_magicpower()
        elif 75 in self.equip_id:  # 玲珑心
            n += 2.5 * self._calc_power3() * (self.dex_plus + 999) / 10000
        elif 89 in self.equip_id:  # 洞察烟斗
            n += min(_rdiv(self._calc_magicpower(), 3), 8000)
        if 212 in self.equip_id:  # 腐蚀之球
            if any(self.check_buff(b) for b in (8, 9, 10, 11, 12, 17, 23, 30, 34, 35)):
                n += 0.1 * basedex
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 2:
                        n += _rdiv(self.dex_plus + 999, 50)
                    elif i[0] == 102:
                        n += _rdiv(self.dex_plus + 999, 40)
                    elif i[0] == 206:  # 不灭钻石
                        n += _rdiv(self.dex_plus + 999, 20)
        return min(_num(n), 99999999999999999999999)

    def _calc_dex(self):
        """灵巧（★主角面板属性.rb:1476-1537），str 的镜像。"""
        if self.check_buff(14) or ASSUME_FANZHUAN:
            self.str_minus = False
            self.str_extra = False
            n: Any = max(min(self._calc_base_str() + (self.str_plus + 999) * (1 + self._calc_power2() * 0.001),
                             999999999), 0)
            n *= self._state_rate("str_rate")
            if self._true_red_blood(True):  # 真红血脉（str 侧 ×1.1）
                n *= 1.1
                self.str_extra = True
            if self._var(232) != 0:
                if self.get_buff_time(9) > 0 and 65 not in self.equip_id:  # 极限法球
                    self.str_minus = True
                    if self.get_buff_time(9) > 30:
                        return 0
                    n *= self._rate_list_3(min(self.get_buff_time(9), 30))
        else:
            self.dex_minus = False
            self.dex_extra = False
            n = max(min(self._calc_base_dex() + (self.dex_plus + 999) * (1 + self._calc_power1() * 0.001),
                        999999999), 0)
            n *= self._state_rate("dex_rate")
            if self._true_red_blood(False):  # 真红血脉（dex 侧 ×0.9）
                n *= 0.9
                self.dex_minus = True
            if self._var(232) != 0:
                if self.get_buff_time(9) > 0 and 65 not in self.equip_id:  # 极限法球
                    self.dex_minus = True
                    if self.get_buff_time(9) > 30:
                        return 0
                    n *= self._rate_list_3(min(self.get_buff_time(9), 30))
                for j in self._var(232):
                    if j and j[0] == 16:  # 结晶
                        n += (self.dex_plus + 999) * _num(j[2]) * 0.01
                        self.dex_extra = True
                        break
        return min(max(int(n), 0), 999999999)

    # ------------------------------------------------------------- MaxHP / MaxSP

    def _calc_maxhp(self):
        """MaxHP（★主角面板属性.rb:1286-1310）。"""
        value1 = _num(self._v226(25)) * 0.4
        value2 = _num(self._v226(26)) * 1
        aoman = value1 + value2  # 傲慢之心
        n: Any = min(max(self._calc_base_maxhp() + (self.maxhp_plus + 9999) * (1 + aoman), 1),
                     9999999999999999)
        total = 1
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "MK":
                        total += ruby_to_f(j[2:])
        n *= total
        if (67 in self.equip_id or 186 in self.equip_id) and self.check_buff(25):
            n += _num(self._var(271))
        n *= self._state_rate("maxhp_rate")
        return min(max(int(n), 1), 9999999999999999)

    def _calc_base_maxhp(self):
        """基本 MaxHP（★主角面板属性.rb:1314-1342）。"""
        n: Any = 0
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "MH":
                        value1 = _num(self._v226(25)) * 0.4
                        value2 = _num(self._v226(26)) * 1
                        pride = 1 + value1 + value2  # 傲慢之心
                        n += pride * ruby_to_i(j[2:])
        if self._var(199) in (5, 6):  # 灵魂支配
            for idx, k in enumerate(self.skills):
                if self._skill_name(k).startswith("灵魂支配"):
                    a = str(self._var_elem(180, idx)).split("-")
                    if not self._tuihua():
                        n += _num(self._var(197)) * ruby_to_i(a[2])
                    else:
                        n += max(_num(self._var(197)) - _num(self._var(198)), 0) * ruby_to_i(a[2])
        return min(max(int(_num(n)), 0), 99999999999999999)

    def _calc_maxsp(self):
        """MaxSP（★主角面板属性.rb:1363-1382）。"""
        n: Any = min(max(self._calc_base_maxsp() + (self.maxsp_plus + 9999) * (1 + self._calc_power3() * 0.01),
                         0), 9999999999999999)
        n2 = n
        if 40 in self.equip_id:  # 小风杖
            n += 0.3 * n2
        elif 192 in self.equip_id:  # 风杖
            n += 0.4 * n2
        elif 215 in self.equip_id:  # 大风杖
            n += 0.5 * n2
        if 130 in self.equip_id or 120 in self.equip_id:  # 净魂之刃/散魂剑
            n += 0.2 * n2
        n *= self._state_rate("maxsp_rate")
        return min(max(int(n), 0), 9999999999999999)

    def _calc_base_maxsp(self):
        """基本 MaxSP（★主角面板属性.rb:1392-1404）。"""
        n = 0
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "MS":
                        n += ruby_to_i(j[2:])
        return min(max(int(_num(n)), 0), 99999999999999999)

    # ------------------------------------------------------------- 护甲 / 攻速 / 闪避

    def _calc_shield(self):
        """角色护甲（★主角面板属性.rb:1834-1896）。注意没有 max(0)，可为负。"""
        n: Any = _num(self._var(158)) + self._calc_power2() // 10  # Ruby power2/10 整除
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:1] == "D":
                        n += ruby_to_f(j[1:])
        if 140 in self.equip_id and self._v181(140) == -1:  # 崎岖外衣
            n += 5
        if 154 in self.equip_id and self._v181(154) == -1:  # 崎岖外衣2
            n += 8
        if 86 in self.equip_id and self._v181(86) == -1:  # 炎阳纹章
            n -= 12
        if (67 in self.equip_id or 186 in self.equip_id) and self.check_buff(25):
            n += _num(self._var(300))
        if (25 in self.equip_id or 31 in self.equip_id) and 186 in self.equip_id:
            if self.get_buff_time(26) > 0:  # 能量掌控
                n += min(0.6 * _num(self._v181(186)), 30)
            else:
                n += min(0.3 * _num(self._v181(186)), 15)
        if (25 in self.equip_id or 31 in self.equip_id) and 67 in self.equip_id:
            if self.get_buff_time(26) > 0:
                n += min(0.6 * _num(self._v181(67)), 60)
            else:
                if 25 in self.equip_id:
                    n += min(0.3 * _num(self._v181(67)), 15)
                if 31 in self.equip_id:
                    n += min(0.3 * _num(self._v181(67)), 30)
        if self._bluehat_in_party() and not self._tuihua():  # 小蓝帽被动
            n += int(self._calc_power3() * 0.02)
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 5:
                        n += 6
                    elif i[0] == 102:
                        n += 7
                    elif i[0] == 202:
                        n += 30
        if 33 in self.equip_id:  # 毁灭灵球
            n *= 0.9
        return min(n, 99999999)

    def prshield(self, a=None):
        """玩家护甲减伤（★主角面板属性.rb:1897-1913）。"""
        if a is None:
            a = self._calc_shield()
        if a >= 0:
            a = (a * 0.06) / (1 + 0.06 * a)
            a = 1 - a
            if self._var(279) != 0:
                a *= self._var(279)
            if self._var(232) != 0:
                a *= 1 + self.get_buff_time(8) * 0.1
                a += self.get_buff_time(17) * 0.03
            return a
        return 1 + (-a * 0.06)

    def rshield(self, a=None):
        """怪物护甲减伤（★主角面板属性.rb:1914-1922）。"""
        if a is None:
            a = self._calc_shield()
        if a >= 0:
            return 1 - (a * 0.06) / (1 + 0.06 * a)
        return 1 + (-a * 0.06)

    def _calc_atkspeed(self, base: bool = False):
        """角色攻速（★主角面板属性.rb:1736-1830）。

        Ruby 侧会顺带写 $game_variables[351]/[352]/[130]，这里不复刻该副作用。
        """
        n: Any = _num(self._var(157)) + self._calc_power2()
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:1] == "C":
                        n += ruby_to_i(j[1:])
        if 140 in self.equip_id and self._v181(140) == -1:  # 崎岖外衣
            n -= 70
        if 154 in self.equip_id and self._v181(154) == -1:  # 崎岖外衣2
            n -= 100
        if 182 in self.equip_id and self.level >= 36:  # 超凡缚灵锁
            n += 2200
        if (217 in self.equip_id or self._weapon_number(217) > 0) and \
           (34 in self.equip_id or self._weapon_number(34) > 0):
            if self.level <= 31 and self._var(313) == 5:  # 铸件绑定
                n += 2880
        for s in self._calc_all_skill():
            if s == 396 and not self._tuihua():  # 疾步生风
                n += 1500
        atsp = 1
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 4:
                        n += 250
                    elif i[0] == 105:
                        n += 300
                    elif i[0] == 210:
                        atsp += 0.25
        if 193 in self.equip_id:  # 蝴蝶
            atsp += 0.2
        n *= atsp
        # ★主角面板属性:1786 $game_variables[351]=n（在 if !base 的 buffs 之前）。
        # 107 无影拳要读它：`@oldecombo[q] -= agi - $game_variables[351]*eskill[107]`
        self._atkspeed_351 = n
        if not base:
            if self._var(232) != 0:
                for j in self._var(232):
                    if j and j[0] == 20:  # 决斗家手套
                        if self.level < 26:
                            if self.level < 36:
                                n += 500
                        else:
                            if self.level < 36:
                                n += 1200
                    if j and j[0] == 1:  # 急速神符
                        n *= 3
        if self._var(232) != 0:
            for j in self._var(232):
                if j and j[0] == 16:  # 结晶
                    n *= 1 - 0.1 * self._calc_decelresi() * min(_num(j[2]), 10)
                    break
        if self._var(232) != 0:
            for j in self._var(232):
                if j and j[0] == 34:  # 猎手旋镖
                    n -= min(800 * self._calc_decelresi() * self.get_buff_time(34), 0.6 * n)
        if 84 in self.equip_id:  # 高阶加速手套
            n -= min(_num(self._var(217)), 400)
        else:
            n -= _num(self._var(217))
        if (67 in self.equip_id or 186 in self.equip_id) and self.check_buff(25):
            n += _num(self._var(301))
        return min(max(int(n), 0), 99999999)

    def _calc_miss(self, base: bool = False):
        """闪避率（★主角面板属性.rb:725-789）。"""
        n: Any = 1
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "MI":
                        n *= 1 - ruby_to_f(j[2:]) / 100.0
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                k = 0
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 11:
                        k += 0.04
                    elif i[0] == 105:  # 悠行自如
                        k += 0.05
                    elif i[0] == 209:  # 风驰电掣
                        k += 0.16
                n *= 1 - k
        if 86 in self.equip_id and self._v181(86) == -1:  # 炎阳纹章
            n = _rdiv(n, 0.75)
        if 38 in self.equip_id and self._v181(38) == -1:  # 骑士剑
            n = _rdiv(n, 0.88)
        elif 61 in self.equip_id and self._v181(61) == -1:  # 五锋长剑
            n = _rdiv(n, 0.8)
        if 87 in self.equip_id and not self._switch(199):  # 闪避护符
            n *= 0.82
        for s in self._calc_all_skill():
            if s == 396 and not self._tuihua():  # 疾步生风
                n *= 0.8
        if not base:
            if self._var(232) != 0:
                for j in self._var(232):
                    if j and j[0] == 1:  # 急速神符
                        n *= 0.65
        n = 1 - n
        if self._var(232) != 0:
            for j in self._var(232):
                if j and j[0] == 16:  # 结晶
                    n = n * max(1 - _num(j[2]) * 0.1, 0)
                    break
        return max(n, 0)

    # ------------------------------------------------------------- 回魔速度

    def _calc_sprecover(self):
        """回魔速度（★主角面板属性.rb:618-686）。"""
        if self._switch(274) or self._switch(183):  # 冰川难度
            return 0
        n: Any = _num(self._var(143))
        n *= 1 + self._calc_power3() * 0.01
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "SR":
                        n += ruby_to_f(j[2:])
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 9:
                        n += self._calc_power3() * 0.0008
                    elif i[0] == 103:
                        n += self._calc_power3() * 0.0012
                    elif i[0] == 208:  # 无尽能源
                        n += 3
        n2 = n
        if 134 in self.equip_id:  # 永恒之盘
            n += n2 * 0.2
        if 50 in self.equip_id or 165 in self.equip_id or 114 in self.equip_id:
            n += n2 * 0.25  # 卫士胫甲/海豹图腾/原力鞋
        if 159 in self.equip_id:  # 苍洋魔杖
            n += n2 * 0.1
        if 192 in self.equip_id or 215 in self.equip_id:  # 风杖
            n += n2 * 0.3
        if 40 in self.equip_id:  # 神圣法杖
            n += n2 * 0.15
        if 31 in self.equip_id:  # 暗影邪典
            n += n2 * 0.2
        if self._bluehat_in_party() and not self._tuihua():  # 小蓝帽被动
            n += n2 * 0.25
        if _num(self._v226(5)) >= 1:  # 理财天才
            n -= n2 * 0.04 * _num(self._v226(5))
        if self._var(226) != 0:  # 天赋开启 无垢仙体
            if _num(self._v226(21)) != 0:
                n -= n2 * _num(self._v226(21)) * 0.03
        n += self._jinmo(1)
        if self._switch(212):  # 疯子难度
            if n > 0:
                n *= 0.8
        if self._var(232) != 0:
            for j in self._var(232):
                if j and j[0] == 31:  # 净化药水
                    n += 10
        return n

    def _calc_sprecover2(self):
        """回魔速度2（★主角面板属性.rb:687-721）。"""
        if self._switch(274) or self._switch(183):
            return 0
        n: Any = _num(self._var(317))
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "SG":
                        n += ruby_to_f(j[2:])
        if 146 in self.equip_id or self._weapon_number(146) > 0:  # 奥术指环
            if self.level < 26:
                n += min(0.006 * self._calc_maxsp(), 8)
        if self._var(371) in (3, 5):  # 魔剑领悟
            n += min(0.1 * _num(self._var(309)), 20)
        if self._var(226) != 0:  # 回魔天赋
            if self.level >= 26:
                n += _num(self._v226(25)) * 2
            if self.level < 26:
                n += _num(self._v226(25))
        if _num(self._v226(5)) >= 1:  # 理财天才
            n -= _num(self._v226(5))
        if self._var(232) != 0:  # 辉煌之箭
            if self.get_buff_time(23) > 0 and self._var(371) != 2:
                n -= self.get_buff_time(23) * 0.02 * self._calc_maxsp()
        return n

    def _calc_skillminus(self, base: bool = False):
        """法力消耗减少（★主角面板属性.rb:922-962）。"""
        n: Any = 1
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "SM":
                        n -= ruby_to_f(j[2:]) / 100
        if not base:
            if self._var(232) != 0:
                for j in self._var(232):
                    if j and j[0] == 2:  # 奥术神符
                        n -= 0.4
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 8:
                        n -= 0.075
                    elif i[0] == 104:
                        n -= 0.1
                    elif i[0] == 208:  # 无尽能源
                        n -= 0.15
        if 172 in self.equip_id and self.level < 32:  # 纷争面纱
            n -= 0.3
        n += self._jinmo(0)
        return max(n, 0)

    # ------------------------------------------------------------- 吸血

    def _calc_vampire(self, base: bool = False):
        """吸血倍率（★主角面板属性.rb:966-1021）。"""
        if self._switch(274) or self.check_buff(37):
            return 0
        n: Any = 0
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "BL":
                        n += ruby_to_f(j[2:])
        if self._var(226) != 0:  # 天赋开启 自然之助
            if self._v226(16) is not None:
                n += _num(self._v226(16)) * 0.01
        if self._var(371) == 3:  # 魔剑领悟
            n += 0.05
            if _num(self._var(309)) >= 400:
                n += 0.05
        else:
            # Ruby 的 `else $game_variables[371]==5`：只要 var371!=3 就走这里
            if _num(self._var(309)) >= 400:
                n += 0.05
        if 161 in self.equip_id:  # 吸血鬼獠牙
            n += float(_num(self._v181(161))) / 100
        if not base:
            if self._var(232) != 0:
                for j in self._var(232):
                    if j and j[0] == 13:  # 吸血鬼獠牙 buff
                        n += 0.1
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 13:
                        n += 0.03
                    elif i[0] == 106:  # 血魔刻印
                        n += 0.05
                    elif i[0] == 207:  # 生命永存
                        if self.hp < 0.3 * self._calc_maxhp():
                            n += 0.15
        if 38 in self.equip_id:  # 骑士剑
            n *= 1.2
        elif 61 in self.equip_id:  # 五锋长剑
            n *= 1.3
        return n

    def _calc_magicvp(self):
        """技能吸血（★主角面板属性.rb:1022-1068）。"""
        n: Any = 0
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "MV":
                        n += ruby_to_f(j[2:])
        if not self._tuihua() and not self._switch(206):  # 暗影之境-川
            if _num(self._v226(32)) >= 5:
                n += 0.1
        if 120 in self.equip_id and self.check_buff(29):  # 散魂剑
            n += 0.25
        if self._var(371) == 3:  # 魔剑领悟
            n += 0.1
            if _num(self._var(309)) >= 300:
                n += 0.1
        else:
            if _num(self._var(309)) >= 300:
                n += 0.1
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for j in self._var(237):
                    if j and j[0] == 204:  # 至尊法师
                        n += 0.25
        if self._var(232) != 0:
            for j in self._var(232):
                if j and j[0] == 2:  # 奥术神符
                    n += 0.4
        if 38 in self.equip_id:  # 骑士剑
            n *= 1.2
        elif 61 in self.equip_id:  # 五锋长剑
            n *= 1.3
        return n

    # ------------------------------------------------------------- 技能伤害 / 命中

    def _calc_skilldam(self, base: bool = False):
        """技能伤害加成（★主角面板属性.rb:793-918）。"""
        n: Any = 1
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "SD":
                        n += ruby_to_f(j[2:]) / 100
        if self._var(199) == 6:  # 灵魂支配
            for idx, k in enumerate(self.skills):
                if self._skill_name(k).startswith("灵魂支配"):
                    a = str(self._var_elem(180, idx)).split("-")
                    if not self._tuihua():
                        n += _num(self._var(197)) * ruby_to_f(a[3]) / 10000
                    else:
                        n += max(_num(self._var(197)) - _num(self._var(198)), 0) * \
                            ruby_to_f(a[3]) / 10000
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                k = 0
                for i in self._var(237):
                    if not i:
                        continue
                    if i[0] == 7:
                        k += 0.1
                    elif i[0] == 104:
                        k += 0.1
                    elif i[0] == 204:
                        k += 0.44
                n += k
        if not self._tuihua() and self._switch(161) and self._switch(120):  # 冰潮2
            if self._var(284) in (253, 254):
                for idx, k in enumerate(self.skills):
                    if self._skill_name(k).startswith("冰海之潮"):
                        a = str(self._var_elem(180, idx)).split("-")
                        if self._var(284) == 253:
                            n += ruby_to_i(a[1]) * 0.02
                            if _num(self._v226(34)) >= 1:  # 仿生之潮
                                n += 0.05 + _num(self._v226(34)) * 0.03
                        elif self._var(284) == 254:
                            n += ruby_to_i(a[1]) * 0.01
        if 191 in self.equip_id or 184 in self.equip_id or 183 in self.equip_id:  # 邪恶镰刀
            if 131 in self.equip_id:  # 血棘
                n = 1 + min(0.03 * self._calc_power3() / 100, 0.3)
            elif 189 in self.equip_id:  # 绝刃
                n = 1 + 0.03 * self._calc_power3() / 100
            else:
                n = 1
        else:
            if 75 in self.equip_id:  # 玲珑心
                if self.level >= 36:
                    n += (self.level - 31) * 0.05
                else:
                    n += max((self.level - 30) * 0.05, 0)
            if 131 in self.equip_id:  # 血棘
                n += min(0.03 * self._calc_power3() / 100, 0.3)
            elif 189 in self.equip_id:  # 绝刃
                n += 0.03 * self._calc_power3() / 100
        if not base:
            if self._var(232) != 0:
                for j in self._var(232):
                    if j and j[0] == 2:  # 奥术神符
                        n *= 1.3
                    if j and j[0] == 13:  # 吸血鬼獠牙
                        n *= 1.2
        if self.check_buff(18):  # 玉璋崩陨
            for j in self._var(232):
                if j and j[0] == 18:
                    n *= 1 + _num(j[2]) * 0.05
        if 197 in self.equip_id:  # 斯嘉蒂之眼
            n *= 1.1
        if not self._switch(69) and not self._tuihua():  # 川潮悲歌
            if self._var(284) in (328, 331):
                for idx, k in enumerate(self.skills):
                    if self._skill_name(k).startswith("川潮悲歌"):
                        a = str(self._var_elem(180, idx)).split("-")
                        n *= 1 + ruby_to_i(a[1]) * 0.01
        n *= self._state_rate("int_rate")
        if self._var(232) != 0:  # 辉煌之箭
            if self.get_buff_time(23) > 0:
                sp2 = self._calc_sprecover2()
                if sp2 < 0 and self.sp < abs(sp2):
                    n *= 0.7
        return max(n, 0)

    def _calc_hitrate(self, base: bool = False):
        """命中（★主角面板属性.rb:1154-1211）。"""
        n: Any = 1
        if not base:
            if self._var(232) != 0:
                for j in self._var(232):
                    if j and j[0] == 3:  # 双倍神符
                        n += 1
                    if j and j[0] == 13:  # 吸血鬼獠牙
                        n += 0.2
        if self.check_buff(18):  # 玉璋崩陨
            for j in self._var(232):
                if j and j[0] == 18:
                    n += _num(j[2]) * 0.1
        if 193 in self.equip_id:  # 蝴蝶
            n += 0.1
        if 226 in self.equip_id:  # 散慧对剑
            n += 0.15
        if 163 in self.equip_id:  # 知识之书
            n += 0.05
        if (25 in self.equip_id or 31 in self.equip_id) and 186 in self.equip_id:
            if self.check_buff(26):  # 能量掌控
                n += min(0.004 * _num(self._v181(186)), 0.2)
            else:
                n += min(0.002 * _num(self._v181(186)), 0.1)
        if (25 in self.equip_id or 31 in self.equip_id) and 67 in self.equip_id:
            if self.check_buff(26):
                n += min(0.004 * _num(self._v181(67)), 0.4)
            else:
                if 25 in self.equip_id:
                    n += min(0.002 * _num(self._v181(67)), 0.1)
                if 31 in self.equip_id:
                    n += min(0.002 * _num(self._v181(67)), 0.2)
        if not self._switch(69) and not self._tuihua():  # 川潮悲歌
            if self._var(284) in (328, 331):
                for idx, k in enumerate(self.skills):
                    if self._skill_name(k).startswith("川潮悲歌"):
                        a = str(self._var_elem(180, idx)).split("-")
                        n += ruby_to_i(a[1]) * 0.01
        return n

    # ------------------------------------------------------------- 法术能量

    def _calc_magicpower(self):
        """法术能量（★主角面板属性.rb:1215-1282）。

        Ruby 侧会顺带写 $game_variables[379]，这里不复刻该副作用。
        """
        n: Any = _num(self._var(156))
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "MP":
                        n += ruby_to_f(j[2:])
        if self._v226(30) is not None:  # 腾焰斗篷
            n += self._calc_power3() * (self.dex_plus + 999) * _num(self._v226(30)) * 0.000001
        if 172 in self.equip_id:  # 纷争面纱
            cfeq = 0
            for j in self.equip_id:
                if j is not None and j != 0:
                    if _num(self._wattr(self._weapon(j), "price")) >= 720000:
                        cfeq = 1
            if cfeq == 0:
                n += min(_rdiv(self.str_plus + 999, 100), 10000)
            else:
                n += min(_rdiv(self.str_plus + 999, 100), 20000)
        elif 89 in self.equip_id:  # 洞察烟斗
            n += min(_rdiv(self.str_plus + 999, 50), 8000)
        if 124 in self.equip_id:  # A杖
            n += min(_rdiv(self.str_plus + 999, 100), 100000)
        elif 125 in self.equip_id:  # 大A杖
            n += 0.007 * (self.str_plus + 999)
        if self._var(371) in (2, 5):  # 法术领悟
            n += 60 * _num(self._var(309))
        fsnl: Any = 1
        if self._var(226) != 0:  # 天赋开启
            if self._v226(20) is not None:
                fsnl += _num(self._v226(20)) * 0.1
        if 75 in self.equip_id:  # 玲珑心
            fsnl += 0.3
        if self._weapon_number(121) > 0 and self.level < 31:  # 振魂石
            fsnl += 0.05 * self._weapon_number(121)
        n *= (1 + self._calc_power3() * 0.01) * fsnl
        if self._switch(183):  # 星界
            n *= 0.1
        if 172 in self.equip_id and self._v181(172) == -1:  # 纷争面纱
            n *= 0.75
        return min(max(int(n), 0), 99999999)

    # ------------------------------------------------------------- 普攻格挡 / 魔法抵挡

    def _calc_defence(self):
        """角色普攻伤害格挡（★主角面板属性.rb:1926-1981）。"""
        n: Any = 0
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "GD":
                        n += ruby_to_f(j[2:])
        if self._var(231) > 0 and self._var(231) in self.equip_id:  # 夜魔祭品
            if self._var(237) != 0:
                for i in self._var(237):
                    if i and i[0] == 102:
                        n += 500
        if 190 in self.equip_id:  # 梅肯
            n += min(_rdiv(self._calc_maxhp(), 35000), 10000 * (1 + 0.001 * self._calc_power1()))
        if 195 in self.equip_id or 74 in self.equip_id:  # 希瓦的守护/黑皇杖
            n += 0.012 * self._calc_dex()
        if 222 in self.equip_id:  # 先锋盾
            n += min(0.002 * self._calc_dex(), 10000)
        elif 223 in self.equip_id:  # 天堂之戟
            n += 0.003 * self._calc_dex()
        if 211 in self.equip_id:  # 永世法衣
            n += 0.003 * self._calc_dex()
        if 154 in self.equip_id:  # 二阶崎岖外衣
            n += min(0.008 * self._calc_dex(), 800)
        if 29 in self.equip_id:  # 机械之心
            n += 0.03 * self._calc_magicpower()
        elif 197 in self.equip_id:  # 斯嘉蒂之眼
            n += 0.02 * self._calc_magicpower()
        elif 32 in self.equip_id:  # 林肯法球
            n += 0.015 * self._calc_magicpower()
        for s in self._calc_all_skill():
            if s == 389:  # 神力恩泽
                n += 100000
        n *= self._state_rate("pdef_rate")
        return n

    def _calc_magicdef(self):
        """角色魔法抵挡（★主角面板属性.rb:1985-2034），返回 [固定值, 比例]。"""
        n1: Any = _num(self._var(175))
        a = self._calc_power3()
        if a > 500:
            a = (a - 500) / 10
            a = (a * 0.03) / (1 + 0.03 * a) * 0.4
            n2 = 1 * (1 - min(0.5 + a, 0.9))
        else:
            n2 = 1 * (1 - a * 0.001)
        for i in self.equip_id:
            if i is not None and self._weapon(i) is not None:
                for j in self._segments(i):
                    if j[:2] == "MD":
                        if j[2:3] == "%":
                            n2 *= 1 - ruby_to_f(j[3:]) / 100.0
                        else:
                            n1 += ruby_to_f(j[2:])
        if 136 in self.equip_id:  # 白银之锋
            n2 *= 1 - 0.9 * self._calc_miss()
        if (67 in self.equip_id or 186 in self.equip_id) and self.check_buff(25):
            n2 *= 1 - float(_num(self._var(302))) / 100.0
        if self._v226(35) is not None:  # 仿生之川
            if _num(self._v226(35)) >= 5:
                if not self._tuihua() and self._var(284) == 254:
                    n2 *= 0.9
        if self._var(232) != 0:
            n2 += self.get_buff_time(17) * 0.03
        if 29 in self.equip_id:  # 机械之心
            if self._v226(20) == 0 and self._v226(21) == 0:
                n1 += max(0.9 * self._calc_hprecover(), 0)
        elif 32 in self.equip_id:  # 林肯法球
            if self._v226(20) == 0 and self._v226(21) == 0:
                n1 += max(0.6 * self._calc_hprecover(), 0)
        if 195 in self.equip_id:  # 希瓦的守护
            n1 += 0.00018 * self._calc_maxhp()
        n1 = max(_num(n1), 0)
        return [n1, n2]

    # ------------------------------------------------------------- 速度 / 魔力

    def _calc_base_agi(self):
        """基本速度（★主角面板属性.rb:2085-2091）。

        唯一碰 RPG::Actor#parameters 的两个方法之一；第二维写死 1（不是 @level）。
        """
        n = self._parameters(4, 1)
        for i in self.equip_id:
            if i is not None:
                w = self._weapon(i)
                n += _num(self._wattr(w, "agi_plus")) if w is not None else 0
        return min(max(int(_num(n)), 0), 99999)

    def _calc_agi(self):
        """速度（▲Game_Battler 1.rb:100-107）。"""
        n: Any = min(max(self._calc_base_agi() + self.agi_plus, 0), 99999)
        n *= self._state_rate("agi_rate")
        return min(max(int(n), 0), 99999)

    def _calc_base_int(self):
        """基本魔力（★主角面板属性.rb:2095-2101）。"""
        n = self._parameters(5, 1)
        for i in self.equip_id:
            if i is not None:
                w = self._weapon(i)
                n += _num(self._wattr(w, "int_plus")) if w is not None else 0
        return min(max(int(_num(n)), 0), 999999999999999999999999999999999999)

    def _calc_int(self):
        """魔力（▲Game_Battler 1.rb:111-118）。"""
        huge = 999999999999999999999999999999999999
        n: Any = min(max(self._calc_base_int() + self.int_plus, 0), huge)
        n *= self._state_rate("int_rate")
        return min(max(int(n), 0), huge)

    def _calc_base_atk(self):
        """基本攻击力（★主角面板属性.rb:2105-2111）。"""
        n = 0
        for i in self.equip_id:
            if i is not None:
                w = self._weapon(i)
                n += _num(self._wattr(w, "atk_plus")) if w is not None else 0
        return min(max(int(_num(n)), 0), 99999999999999999999999)

    def _calc_base_mdef(self):
        """基本魔法防御（★主角面板属性.rb:2115-2121）。"""
        n = 0
        for i in self.equip_id:
            if i is not None:
                w = self._weapon(i)
                n += _num(self._wattr(w, "mdef_plus")) if w is not None else 0
        return min(max(int(_num(n)), 0), 99999999999999999999999)

    def _calc_base_eva(self):
        """基本回避修正（★主角面板属性.rb:2125-2131）。"""
        n = 0
        for i in self.equip_id:
            if i is not None:
                w = self._weapon(i)
                n += _num(self._wattr(w, "eva")) if w is not None else 0
        return min(max(int(_num(n)), 0), 99999999999999999999999)

    def _calc_hit(self):
        """命中率（▲Game_Battler 1.rb:172-178）。"""
        n: Any = 100
        n *= self._state_rate("hit_rate")
        return int(n)

    def _calc_eva(self):
        """回避修正（▲Game_Battler 1.rb:212-218）。"""
        return self._calc_base_eva() + self._state_add("eva")

    # ------------------------------------------------------------- 别名

    def bstr(self) -> int:
        """`@str_plus + 999`（★主角面板属性.rb:1470-1472）。"""
        return self.str_plus + 999

    def bdex(self) -> int:
        """`@dex_plus + 999`（★主角面板属性.rb:1538-1540）。"""
        return self.dex_plus + 999

    # ------------------------------------------------------- 属性风格暴露

    # battle_ref 的 --actor-attrs 与 EnemyProperty 都按「属性」访问这些名字，
    # 所以用 property 暴露；带 base/special 参数的变体用 *_base / *_ext 方法。

    @property
    def power1(self) -> int:
        return self._calc_power1()

    @property
    def power2(self) -> int:
        return self._calc_power2()

    @property
    def power3(self) -> int:
        return self._calc_power3()

    @property
    def armorbreak(self) -> int:
        return self._calc_armorbreak()

    @property
    def hprecover(self):
        return self._calc_hprecover()

    @property
    def sprecover(self):
        return self._calc_sprecover()

    @property
    def sprecover2(self):
        return self._calc_sprecover2()

    @property
    def base_str(self):
        return self._calc_base_str()

    @property
    def str(self):
        return self._calc_str()

    @property
    def base_dex(self):
        return self._calc_base_dex()

    @property
    def dex(self):
        return self._calc_dex()

    @property
    def maxhp(self) -> int:
        return self._calc_maxhp()

    @property
    def base_maxhp(self) -> int:
        return self._calc_base_maxhp()

    @property
    def maxsp(self) -> int:
        return self._calc_maxsp()

    @property
    def base_maxsp(self) -> int:
        return self._calc_base_maxsp()

    @property
    def shield(self):
        return self._calc_shield()

    @property
    def atkspeed(self) -> int:
        return self._calc_atkspeed()

    @property
    def atkspeed351(self):
        """`atkspeed` 中途写进 `$game_variables[351]` 的那个 n（`!_base` buff 前）。

        107 无影拳读它；它是**随配装变的**，不能读存档里旧的 var351。
        """
        self._calc_atkspeed()
        return self._atkspeed_351

    @property
    def miss(self):
        return self._calc_miss()

    @property
    def skilldam(self):
        return self._calc_skilldam()

    @property
    def skillminus(self):
        return self._calc_skillminus()

    @property
    def vampire(self):
        return self._calc_vampire()

    @property
    def magicvp(self):
        return self._calc_magicvp()

    @property
    def hitrate(self):
        return self._calc_hitrate()

    @property
    def defence(self):
        return self._calc_defence()

    @property
    def magicdef(self):
        return self._calc_magicdef()

    @property
    def magicpower(self) -> int:
        return self._calc_magicpower()

    @property
    def base_agi(self) -> int:
        return self._calc_base_agi()

    @property
    def base_int(self) -> int:
        return self._calc_base_int()

    @property
    def base_atk(self) -> int:
        return self._calc_base_atk()

    @property
    def base_mdef(self) -> int:
        return self._calc_base_mdef()

    @property
    def base_eva(self) -> int:
        return self._calc_base_eva()

    @property
    def agi(self) -> int:
        return self._calc_agi()

    @property
    def int(self) -> int:
        return self._calc_int()

    @property
    def hit(self) -> int:
        return self._calc_hit()

    @property
    def eva(self):
        return self._calc_eva()

    @property
    def decelresi(self) -> float:
        return self._calc_decelresi()

    @property
    def all_skill(self) -> list:
        return self._calc_all_skill()

    def atkspeed_base(self) -> int:
        return self._calc_atkspeed(True)

    def miss_base(self):
        return self._calc_miss(True)

    def skilldam_base(self):
        return self._calc_skilldam(True)

    def skillminus_base(self):
        return self._calc_skillminus(True)

    def vampire_base(self):
        return self._calc_vampire(True)

    def hitrate_base(self):
        return self._calc_hitrate(True)

    def all_skill_ext(self, special: bool = False) -> list:
        return self._calc_all_skill(special)


