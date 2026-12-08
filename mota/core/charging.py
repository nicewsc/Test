# -*- coding: utf-8 -*-
"""充能点数机制（``$game_variables[181]``）的 Python 复刻。

``$game_variables[181]`` 是「充能表」，按装备 id 记录两种状态：

    值 == -1   装备的「主动/充能效果」处于开启状态（is_active）
               例：42 勇气勋章、86 炎阳纹章、140 崎岖外衣、72 灵匣、
               171/182 缚灵锁、222 先锋盾 / 223 天堂之戟
    值 > 0     充能点数（可积累、可在战斗里消耗）
               169 / 55  仙灵之心系（上限 500 / 999，由开关 180 切换）
               186 / 67  神镜盾 / 巫师之刃系（基础上限 50 / 100，
                         支配领悟 ``$game_variables[371]==4`` 时 63 / 125）
               185       魔法芒果（hprecover 每点 +5）
    值 == nil  没有这件装备的记录

本档实测（battle_ref 同源验证）：181 存的是**稀疏 RubyArray**（按装备 id
做下标），不是 Hash；读越界下标等价于 nil。

Ruby 出处（mota/_archive/out/scripts/ 下的解包脚本；行号按 ``\\r\\n`` 切分，
与 ripgrep 一致。注意 ``75381327_主角技能.rb`` 的文件里混有孤立 ``\\r``，
用 PowerShell/文本编辑器按行数会翻倍，别被带偏）：

    59503850_★物品合成.rb:1211-1227     合成描述以「充能」开头的武器时，
                                        把描述里的数字累加进 181[武器id]
    59685100_战斗结算.rb:425-432        case 100 仙灵之心能量消耗
    59685100_战斗结算.rb:433-451        case 105 精神力（消耗 67/186 或 +1）
    59685100_战斗结算.rb:452-461        case 101 仙灵之心能量补充（击杀/施法积累）
    65115778_怪物技能.rb:704-720        怪物「灵魂超度」施放前的点数检查（@fairycost）
    75381327_主角技能.rb:468-469/1099-1100/1185-1186/1829-1830
                                        玩家技能施放前的点数门槛（35/30/20/80）
    75381327_主角技能.rb:829            巫师之刃系门槛（186<20 且 67<20）
    96098059_★战斗属性初始化.rb:1087    灵匣（72）开启判定
    96098059_★战斗属性初始化.rb:1121-1166  先手判定 + 黑皇杖/猎鹰战刃/神镜盾的开场消耗
    93706232_★主角面板属性.rb:527-530   魔法芒果：hprecover += 181[185]*5
    93706232_★主角面板属性.rb:990       吸血鬼獠牙：vampire += 181[161]/100
    93706232_★主角面板属性.rb:1616      纷争面纱（172==-1）：base_str += 0.333*magicpower
    93706232_★主角面板属性.rb:1636-1640 散魂剑（120）：base_str += (100000|40000)*181[120]

已知假设（不确定/读不到的地方，不猜）：

1. **字符串按 UTF-8 字符语义处理**。Ruby 侧（RGSS 的 Ruby 1.8 / battle_ref 的
   Ruby 3.3 binary 字符串）用字节切片：``description[0,6]=="充能"`` 在 UTF-8
   下等价于 Python 的 ``startswith("充能")``；地图名 ``name[0,12]=="绝望之塔"``
   等价于 ``startswith("绝望之塔")``。如果游戏运行时实际是 GBK 字节串，
   这两处字节长度不同——但解包脚本与 Data 均为 UTF-8，且机制实测有效，
   故按 UTF-8 处理。
2. **战斗结算 case 100 在记录缺失时 Ruby 会抛 NoMethodError**（``nil-=x``），
   游戏靠「装备存在 ⇒ 合成时已写入记录」保证不触发。Python 侧选择不抛异常，
   记录缺失时不扣点并在结果里注明。
3. **战斗结算 case 101 的 55 分支有一个原版 bug**（59685100_战斗结算.rb:459）：
   ``game_variables[181][55]=0`` 少写了 ``$``，Ruby 会抛 NameError（仅在开关
   180 开启且 181[55] 为 nil 时触发）。Python 按该行**意图**复刻（nil 时置 0）。
4. **面板 vampire（990 行）``181[161].to_f``**：Ruby 1.8 里 ``nil.to_f==0.0``，
   Ruby 1.9+ 会抛 NoMethodError。按 1.8 语义，nil 记 0。
5. **战斗结算 case 105 / 战斗初始化里硬编码 ``$game_actors[1]``**，而其余地方用
   ``$game_actors[$game_variables[1]+1]``。本档两份输入 ``$game_variables[1]``
   都是 0，两者一致；模块统一走 ``state.actor()``（= var[1]+1）。
6. ``$game_variables[181]`` 在极早期可能是标量 ``0``（面板 527 行有
   ``!=0`` 守卫）。读取一律按「空表」处理；写入时新建数组（原版此处依赖
   事件先初始化 181，不会走到）。
7. 战斗结果列表 ``$game_variables[193]`` 的元素是 ``[type, value]``；
   ``include?([1])`` 检查「余烬（重生）」。Python 侧由调用方直接传布尔参数，
   不复刻 193 列表本身。
"""
from __future__ import annotations

from typing import Any, Optional

from .marshal_reader import RubyArray, RubyObject
from .state import State

__all__ = [
    "ChargingState",
    "apply_battle_result",
    "ACTIVE_EQUIP_NAMES",
    "FAIRY_ORIGINAL",
    "FAIRY_ALT",
    "MANGO",
    "MIRROR_SHIELD",
    "WIZARD_BLADE",
    "FAIRY_CAP_ORIGINAL",
    "FAIRY_CAP_ALT",
    "SPIRIT_CAP_BASE",
    "SPIRIT_CAP_DOMINION",
]

# ---------------------------------------------------------------------------
# 常量（装备 id 与上限，均来自游戏脚本）
# ---------------------------------------------------------------------------

FAIRY_ORIGINAL = 169          # 仙灵之心（59685100:427）
FAIRY_ALT = 55                # 圣剑仙灵之心，开关 180 后使用（59685100:430）
MANGO = 185                   # 魔法芒果（93706232:530）
MIRROR_SHIELD = 186           # 神镜盾 / 充能盾系（59685100:440）
WIZARD_BLADE = 67             # 巫师之刃（59685100:436）

FAIRY_CAP_ORIGINAL = 500      # 59685100:457
FAIRY_CAP_ALT = 999           # 59685100:460

SPIRIT_CAP_BASE = {67: 100, 186: 50}          # 59685100:448-449
SPIRIT_CAP_DOMINION = {67: 125, 186: 63}      # 支配领悟 var371==4（59685100:445-446）

# 值 == -1 的「主动/充能效果」装备（任务描述 + 各处 is_active 判定汇总）
ACTIVE_EQUIP_NAMES = {
    38: "骑士剑",             # 96098059:1121 / 93706232:755
    42: "勇气勋章",
    61: "五锋长剑",           # 96098059:1122 / 93706232:757
    72: "灵匣",               # 96098059:1087
    74: "黑皇杖",             # 96098059:1141
    86: "炎阳纹章",           # 93706232:752/1852
    140: "崎岖外衣",          # 93706232:1747/1846
    154: "崎岖外衣2",         # 93706232:1750/1849
    156: "猎鹰战刃",          # 96098059:1149
    171: "缚灵锁",            # 96098059:1128
    172: "纷争面纱",          # 93706232:1276/1616
    182: "超凡缚灵锁",        # 96098059:1129
    195: "希瓦的守护",        # 96098059:1166
    218: "盛势闪光",          # 96098059:1123
    219: "秘奥闪光",          # 96098059:1124
    220: "迅疾闪光",          # 96098059:1125
    222: "先锋盾",            # 96098059:1126 / 93706232:204
    223: "天堂之戟",          # 96098059:1127 / 93706232:207
    233: "神镜盾",            # 96098059:1131
}

# 自动夺取先手的装备（96098059:1130，不需要 181 记录）
AUTO_FIRST_STRIKE_EQUIPS = (170, 180, 217, 229)

# 玩家技能的仙灵点数门槛（75381327_主角技能.rb）
PLAYER_FAIRY_GATES = {
    468: 35,    # 468-469（技能 283）
    1099: 30,   # 1099-1100（技能 374 太虚之愿）
    1185: 20,   # 1185-1186（技能 302/303 邪恶 Flavor，施放后 [100,20]）
    1829: 80,   # 1829-1830（技能 326）
}


def _ruby_to_i(text: Any) -> int:
    """Ruby ``String#to_i``：解析前导整数（容许符号），解析不出返回 0。"""
    s = str(text).strip() if text is not None else ""
    i = 0
    n = len(s)
    if i < n and s[i] in "+-":
        i += 1
    start = i
    while i < n and s[i].isdigit():
        i += 1
    if i == start:
        return 0
    return int(s[:i])


class ChargingState:
    """读写 ``state.var(181)`` 充能表的门面。

    所有读写在 ``state`` 里就地生效（181 存的是 RubyArray / dict 等可变容器，
    原地修改即可被同一个 State 的后续计算看到）。
    """

    def __init__(self, state: State):
        self.state = state

    # ------------------------------------------------------------------ 表

    def _table_obj(self) -> Any:
        """底层容器（RubyArray 或 dict）；不存在 / 是标量（如 0）返回 None。"""
        value = self.state.var(181)
        if isinstance(value, (dict, list)):
            return value
        return None

    def _get_raw(self, equip_id: int) -> Optional[int]:
        tbl = self._table_obj()
        if tbl is None:
            return None
        idx = int(equip_id)
        if isinstance(tbl, list):
            if 0 <= idx < len(tbl):
                return tbl[idx]
            return None  # Ruby Array 越界读 = nil
        return tbl.get(idx)

    def _write_var(self, index: int, value: Any) -> bool:
        """把 value 写回 ``state.variables`` 的第 index 槽（Game_Variables#[]= 语义）。"""
        variables = self.state.variables
        data = None
        if isinstance(variables, RubyObject):
            data = variables.attrs.get("data")
        elif isinstance(variables, (list, tuple)):
            data = variables
        if isinstance(data, list):
            idx = int(index)
            if 0 <= idx < len(data):
                data[idx] = value
            else:
                data.extend([None] * (idx + 1 - len(data)))
                data[idx] = value
            return True
        return False

    def set_raw(self, equip_id: int, value: Optional[int]) -> bool:
        """写单个记录；181 不是容器时新建稀疏数组（已知假设 6/7）。

        Ruby 的 ``$game_variables[181][id]=v`` 对短数组会自动扩容（nil 填充），
        这里保持同样语义。
        """
        idx = int(equip_id)
        tbl = self._table_obj()
        if tbl is None:
            tbl = RubyArray()
            if not self._write_var(181, tbl):
                return False
        if isinstance(tbl, list) and idx >= len(tbl):
            tbl.extend([None] * (idx + 1 - len(tbl)))
        tbl[idx] = value
        return True

    # ------------------------------------------------------------------ 读

    def raw(self, equip_id: int) -> Optional[int]:
        """原始值；没有记录（nil / 越界 / 表不存在）返回 None。"""
        return self._get_raw(equip_id)

    def points(self, equip_id: int) -> int:
        """充能点数；没有记录返回 0（任务接口约定）。

        注意：开启状态（-1）会原样返回 -1，调用方应该用 is_active 区分。
        """
        value = self._get_raw(equip_id)
        return 0 if value is None else int(value)

    def is_active(self, equip_id: int) -> bool:
        """装备的主动/充能效果是否处于开启状态（值 == -1）。"""
        value = self._get_raw(equip_id)
        return value is not None and int(value) == -1

    def table(self) -> dict:
        """整张表的非 nil 项，``{装备id: 值}``（用于对账 / 调试输出）。"""
        tbl = self._table_obj()
        out: dict = {}
        if isinstance(tbl, list):
            for i, v in enumerate(tbl):
                if v is not None:
                    out[i] = v
        elif isinstance(tbl, dict):
            for k, v in tbl.items():
                try:
                    key = int(k)
                except (TypeError, ValueError):
                    continue
                if v is not None:
                    out[key] = v
        return out

    # ------------------------------------------------------------ 环境读取

    def fairy_id(self, switch180: Optional[bool] = None) -> int:
        """当前生效的仙灵之心 id：开关 180 关 -> 169，开 -> 55（59685100:426/455）。"""
        if switch180 is None:
            switch180 = bool(self.state.switch(180))
        return FAIRY_ALT if switch180 else FAIRY_ORIGINAL

    def fairy_cap(self, switch180: Optional[bool] = None) -> int:
        """仙灵之心点数上限：169 -> 500，55 -> 999（59685100:457/460）。"""
        return FAIRY_CAP_ALT if self.fairy_id(switch180) == FAIRY_ALT else FAIRY_CAP_ORIGINAL

    def actor_equips(self) -> list:
        """当前角色的 equip_id 列表（战斗结算 105 行为 Ruby 硬编码 $game_actors[1]，
        见已知假设 5）。拿不到角色时返回空表。"""
        try:
            actor = self.state.actor()
        except Exception:  # noqa: BLE001  StateError 或缺角色
            return []
        equips = actor.attrs.get("equip_id") if isinstance(actor, RubyObject) else None
        if equips is None:
            return []
        return [e for e in equips]

    def _has_equip(self, equip_id: int) -> bool:
        return int(equip_id) in [int(e) for e in self.actor_equips() if e is not None]

    def _dominion(self) -> bool:
        """支配领悟：$game_variables[371]==4（59685100:444）。"""
        return self.state.var(371) == 4

    def _map_name(self) -> Optional[str]:
        """当前地图名（$data_mapname[$game_map.map_id].name）。"""
        mapinfos = self.state.data.get("mapinfos")
        if not mapinfos or not (0 <= self.state.map_id < len(mapinfos)):
            return None
        info = mapinfos[self.state.map_id]
        if info is None:
            return None
        name = info.attrs.get("name") if isinstance(info, RubyObject) else None
        return None if name is None else str(name)

    # ------------------------------------------------------------ 合成初始化

    def craft_weapon(self, weapon_id: int) -> Optional[int]:
        """复刻 59503850_★物品合成.rb:1211-1227。

        合成武器后，若描述以「充能」开头（且不止前缀），把描述余下的数字
        累加进 ``181[武器id]``：没有记录就写入，有记录就累加。

        返回写入后的点数；不是充能武器返回 None。
        """
        weapons = self.state.data.get("weapons") or []
        if not (0 <= int(weapon_id) < len(weapons)):
            raise StateError2("武器不存在：id=%d" % int(weapon_id))
        weapon = weapons[int(weapon_id)]
        if weapon is None:
            return None
        description = weapon.attrs.get("description") if isinstance(weapon, RubyObject) else None
        if description is None:
            return None
        text = str(description)
        # Ruby: description[0,6]=="充能" && description.size>6（UTF-8 字节语义，
        # 等价于 startswith("充能") 且前缀之后还有内容），见已知假设 1。
        if not text.startswith("充能") or len(text) <= 2:
            return None
        amount = _ruby_to_i(text[2:])
        current = self._get_raw(int(weapon_id))
        new_value = amount if current is None else int(current) + amount
        self.set_raw(int(weapon_id), new_value)
        return new_value

    # ------------------------------------------------------------ 派生效果

    def refresh_effects(self) -> dict:
        """复刻 93706232_★主角面板属性.rb:527-530（魔法芒果 -> hprecover）。

        - 表存在且 181[185] 为 nil 时先置 0（527-528 行，带 ``$game_variables[181]!=0``
          守卫；181 是标量 0 时整段跳过）。
        - 芒果加成 = ``181[185] * 5``，**加在 hprecover 的 smhf 乘区之前**
          （530 行加进 n，586 行 ``n*=smhf``）。实测 battle_ref --actor-attrs：
          本档 actor（装 147 恐鳖之戒1，smhf=1.2），185: 0->7 时
          hprecover 63.6 -> 105.6，差 42 = 7*5*1.2。

        返回 ``{"mango_points", "hprecover_bonus", "table_exists"}``。
        """
        tbl = self._table_obj()
        mango = 0
        bonus = 0
        if tbl is not None:
            mango = self._get_raw(MANGO)
            if mango is None:
                # 面板 527-528：nil 先置 0（写回底层数组，原版同样有这个副作用）
                self.set_raw(MANGO, 0)
                mango = 0
            bonus = int(mango) * 5
        return {
            "mango_points": int(mango),
            "hprecover_bonus": bonus,
            "table_exists": tbl is not None,
        }

    def vampire_bonus(self) -> float:
        """复刻 93706232:990（吸血鬼獠牙 161）：``181[161].to_f/100``。

        nil 按 Ruby 1.8 的 ``nil.to_f==0.0`` 处理（已知假设 4）。
        """
        value = self._get_raw(161)
        return float(value) / 100.0 if value is not None else 0.0

    def sanhun_str_bonus(self, level: int) -> int:
        """复刻 93706232:1636-1640（散魂剑 120）：base_str += (100000|40000)*181[120]。

        181[120] 为 nil 时先置 0（1636-1637 行，同样有写回副作用）。
        level>32 用 100000，否则 40000（1639/1640 两行互斥）。
        """
        value = self._get_raw(120)
        if value is None:
            self.set_raw(120, 0)
            value = 0
        rate = 100000 if int(level) > 32 else 40000
        return rate * int(value)

    def veil_str_bonus(self, magicpower: float) -> float:
        """复刻 93706232:1616（纷争面纱 172==-1）：base_str += 0.333*magicpower。"""
        if self._get_raw(172) is not None and int(self._get_raw(172)) == -1:
            return 0.333 * magicpower
        return 0.0

    # ------------------------------------------------------------ 战斗结算

    def battle_cost(self, amount: int, switch180: Optional[bool] = None) -> dict:
        """复刻 59685100_战斗结算.rb:425-432（case 100 仙灵之心能量消耗）。

        从当前生效的仙灵 id（169 / 55，由开关 180 决定）扣 amount 点，
        扣完钳到 0。原版**不检查装备是否在场**，也不给 nil 记录兜底
        （nil 时 Ruby 抛 NoMethodError，见已知假设 2）——本实现选择
        记录缺失时不扣点，在 note 里注明。

        返回 ``{"id", "delta", "points", "note"}``，delta 为负数。
        """
        target = self.fairy_id(switch180)
        current = self._get_raw(target)
        if current is None:
            return {
                "id": target,
                "delta": 0,
                "points": 0,
                "note": "181[%d] 无记录，未扣点（原版 Ruby 此处会 NoMethodError）" % target,
            }
        current = int(current)
        after = max(current - int(amount), 0)  # 428/431 行：扣完钳 0
        self.set_raw(target, after)
        return {"id": target, "delta": after - current, "points": after, "note": ""}

    def spirit_cost(self, amount: int) -> dict:
        """复刻 59685100_战斗结算.rb:433-442（case 105 消耗分支，i[1]!=0）。

        只扣**已装备**的巫师之刃系（67）和神镜盾系（186），各自独立钳 0。
        返回 ``{"67": delta, "186": delta}``（未装备的项 delta 为 None）。
        """
        out = {WIZARD_BLADE: None, MIRROR_SHIELD: None}
        for eid in (WIZARD_BLADE, MIRROR_SHIELD):
            if not self._has_equip(eid):
                continue
            current = self._get_raw(eid)
            if current is None:
                # 原版 nil-=x 会 NoMethodError；选择不扣（同已知假设 2）
                out[eid] = 0
                continue
            after = max(int(current) - int(amount), 0)
            self.set_raw(eid, after)
            out[eid] = after - int(current)
        return out

    def spirit_gain(self, times: int = 1) -> dict:
        """复刻 59685100_战斗结算.rb:443-451（case 105 积累分支，i[1]==0）。

        原 Ruby：``elsif !$game_variables[193].include?([1])`` —— 余烬检查在
        case 105 里只有这一个分支条件，余烬状态由调用方通过 ``ember`` 控制。
        每次给**已装备**的 67/186 各 +1，上限：基础 100/50，支配领悟
        （var371==4）125/63。上限判断是「加之前 < 上限」。
        返回 ``{"67": gained, "186": gained}``。
        """
        caps = SPIRIT_CAP_DOMINION if self._dominion() else SPIRIT_CAP_BASE
        out = {WIZARD_BLADE: 0, MIRROR_SHIELD: 0}
        for eid, cap in caps.items():
            for _ in range(max(int(times), 0)):
                if not self._has_equip(eid):
                    break
                current = self._get_raw(eid)
                if current is None:
                    current = 0  # 原版 nil<cap 会 NoMethodError；按 0 处理（已知假设 2）
                if int(current) < cap:
                    self.set_raw(eid, int(current) + 1)
                    out[eid] += 1
                else:
                    break  # 已到上限，原版其余次数同样不会加
        return out

    def on_kill(
        self,
        count: int = 1,
        ember_in_result: bool = False,
        map_name: Optional[str] = None,
        switch180: Optional[bool] = None,
    ) -> dict:
        """复刻 59685100_战斗结算.rb:452-461（case 101 仙灵之心能量补充）。

        每次触发给当前生效的仙灵 id +1（上限 500/999），触发前先给 nil 记录
        兜底置 0（456 行）。守卫：

        - 地图名以「绝望之塔」开头（453 行，UTF-8 字节前缀语义，已知假设 1）；
        - 战斗结果含 ``[1]``（余烬/重生，454 行）→ ``ember_in_result=True``。

        注意 459 行原版 bug（``game_variables[181][55]=0`` 少 ``$``，开关 180
        开启且 55 为 nil 时 Ruby 抛 NameError）；Python 按该行意图复刻
        （已知假设 3）。

        ``map_name=None`` 时从 ``state`` 的 MapInfos 解析当前地图名；解析不到
        则不做该守卫。返回 ``{"id", "points", "gained", "skipped"}``。
        """
        target = self.fairy_id(switch180)
        cap = self.fairy_cap(switch180)
        skipped = None
        if ember_in_result:
            skipped = "余烬（战斗结果含 [1]）"
        else:
            name = map_name
            if name is None:
                name = self._map_name()
            if name is not None and name.startswith("绝望之塔"):
                skipped = "地图名以绝望之塔开头"
        gained = 0
        if skipped is not None:
            current = self._get_raw(target)
            return {
                "id": target,
                "points": 0 if current is None else int(current),
                "gained": 0,
                "skipped": skipped,
            }
        for _ in range(max(int(count), 0)):
            current = self._get_raw(target)
            if current is None:
                # 456 行：nil 先置 0；55 分支的原版 bug 见已知假设 3
                self.set_raw(target, 0)
                current = 0
            if int(current) < cap:  # 457/460 行：加之前 < 上限才加
                self.set_raw(target, int(current) + 1)
                gained += 1
        final = self._get_raw(target)
        return {
            "id": target,
            "points": 0 if final is None else int(final),
            "gained": gained,
            "skipped": None,
        }

    # ------------------------------------------------------------ 技能门槛

    def monster_fairy_insufficient(self, cost: int, fairycost: int = 0,
                                   switch180: Optional[bool] = None) -> bool:
        """复刻 65115778_怪物技能.rb:704-716（技能 95 灵魂超度的施放检查）。

        返回 True 表示**点数不够**（效果被替换成纯伤害）：记录为 nil，
        或 ``cost > 当前点数 - @fairycost``（本回合已累计的 @fairycost 由
        调用方传入，705/711 行）。
        """
        target = self.fairy_id(switch180)
        current = self._get_raw(target)
        if current is None:
            return True
        return int(cost) > int(current) - int(fairycost)

    def player_fairy_insufficient(self, threshold: int, fairycost: int = 0) -> bool:
        """复刻 75381327_主角技能.rb:468-469（同型：1099-1100/1185-1186/1829-1830）。

        返回 True 表示**不能施放**：``([169]==nil || [169]-@fairycost<threshold)
        && ([55]==nil || [55]-@fairycost<threshold)`` —— 两个 id 都不够才拦
        （角色只会装一种仙灵之心，另一种恒为 nil，因此实际等价于检查已装备那把）。
        """
        ok_any = False
        for target in (FAIRY_ORIGINAL, FAIRY_ALT):
            current = self._get_raw(target)
            if current is None:
                continue  # 这个 id 视为不满足
            if int(current) - int(fairycost) >= int(threshold):
                ok_any = True
        return not ok_any

    def mirror_gate_insufficient(self) -> bool:
        """复刻 75381327_主角技能.rb:829（技能 356）：
        ``181[186]<20 && 181[67]<20`` → True 表示不能施放。
        原版没有 nil 兜底（nil<20 会 NoMethodError）；这里 nil 记 0，
        效果一致（不够 20 点）。
        """
        return self.points(MIRROR_SHIELD) < 20 and self.points(WIZARD_BLADE) < 20

    # ------------------------------------------------------ 战斗初始化充能效果

    def has_first_strike(self, equips: Optional[list] = None) -> bool:
        """复刻 96098059_★战斗属性初始化.rb:1118-1130（先手判定）。

        装备下列之一且充能开启（-1）即先手：38/61/218/219/220/222/223/171/182；
        装备 170/180/217/229 之一即自动先手（无需 181 记录）。
        """
        if equips is None:
            equips = self.actor_equips()
        ids = [int(e) for e in equips if e is not None]
        for eid in (38, 61, 218, 219, 220, 222, 223, 171, 182):
            if eid in ids and self.is_active(eid):
                return True
        return any(eid in ids for eid in AUTO_FIRST_STRIKE_EQUIPS)

    def battle_init_charge_events(self, equips: Optional[list] = None) -> list:
        """复刻 96098059_★战斗属性初始化.rb:1131-1165 的开场充能消耗。

        - 神镜盾 233 开启且 186/67 至少一项 >=20：push ``[105,20]``（结算时
          spirit_cost 扣），并置 estatus[233]（1131-1137）。
        - 黑皇杖 74 开启且仙灵点数（非 nil）>=66：push ``[100,66]``，
          @fairycost += 66（1141-1148）。
        - 猎鹰战刃 156 开启且仙灵点数（非 nil）>=66：push ``[100,66]``，
          @fairycost += 66（吸血翻倍在战斗侧，1149-1164）。

        返回事件列表，元素 ``{"type", "value", "source", "fairycost", "note"}``；
        type/value 即 ``@afterevent.push([type, value])`` 的入参，交由
        :meth:`battle_cost` / :meth:`spirit_cost` 在结算时执行。
        """
        if equips is None:
            equips = self.actor_equips()
        ids = [int(e) for e in equips if e is not None]
        events: list = []
        if 233 in ids and self.is_active(233) and (
            self.points(MIRROR_SHIELD) >= 20 or self.points(WIZARD_BLADE) >= 20
        ):
            events.append({
                "type": 105, "value": 20, "source": 233, "fairycost": 0,
                "note": "神镜盾先手（estatus[233]=true）",
            })
        fairy_ready = (
            (self._get_raw(FAIRY_ORIGINAL) is not None and self.points(FAIRY_ORIGINAL) >= 66)
            or (self._get_raw(FAIRY_ALT) is not None and self.points(FAIRY_ALT) >= 66)
        )
        if fairy_ready:
            if 74 in ids and self.is_active(74):
                events.append({
                    "type": 100, "value": 66, "source": 74, "fairycost": 66,
                    "note": "黑皇杖（estatus[333]=true，debuff 531）",
                })
            if 156 in ids and self.is_active(156):
                events.append({
                    "type": 100, "value": 66, "source": 156, "fairycost": 66,
                    "note": "猎鹰战刃（vampire×2）",
                })
        return events

    # ------------------------------------------------------------ 汇总

    def summary(self) -> dict:
        """调试摘要：整表 + 开启装备 + 关键点数。"""
        tbl = self.table()
        actives = {eid: name for eid, name in ACTIVE_EQUIP_NAMES.items()
                   if eid in tbl and int(tbl[eid]) == -1}
        return {
            "table": tbl,
            "actives": actives,
            "fairy_id": self.fairy_id(),
            "fairy_points": {i: self.points(i) for i in (FAIRY_ORIGINAL, FAIRY_ALT)},
            "spirit_points": {i: self.points(i) for i in (WIZARD_BLADE, MIRROR_SHIELD)},
            "mango_points": self.points(MANGO),
        }


class StateError2(Exception):
    """充能表操作的数据问题（与 state.StateError 区分开，避免改动 state.py）。"""


# ---------------------------------------------------------------------------
# 战斗结果纯函数（任务接口）
# ---------------------------------------------------------------------------


def apply_battle_result(
    c: ChargingState,
    killed: int,
    spent: int,
    ember_in_result: bool = False,
    map_name: Optional[str] = None,
) -> tuple:
    """把一场战斗的结果套到充能表上（复刻 59685100_战斗结算.rb:425-461）。

    - ``spent``：本次战斗通过 case 100 消耗的仙灵点数（技能/装备开场效果的
      ``[100, n]`` 事件合计）。
    - ``killed``：触发 case 101 积累的次数（击杀/施法成功次数）。
    - ``ember_in_result``：战斗结果含 ``[1]``（余烬），case 101 跳过。
    - ``map_name``：当前地图名；None 则由 ``c`` 从 MapInfos 解析。

    返回 ``(点数变化, 说明)``：点数变化是 ``{仙灵id: 净变化}``（只含被 case
    100/101 触碰的 id）；说明是给报表用的一句话。巫师之刃系（67/186）的
    ``[105, n]`` 事件不在本函数范围内，请直接用 :meth:`spirit_cost` /
    :meth:`spirit_gain`（需要装备在场信息）。
    """
    target = c.fairy_id()
    before = c.raw(target)
    before = 0 if before is None else int(before)

    cost = c.battle_cost(spent)
    gain = c.on_kill(killed, ember_in_result=ember_in_result, map_name=map_name)
    after = c.raw(target)
    after = 0 if after is None else int(after)

    delta = after - before
    notes = []
    if cost["note"]:
        notes.append(cost["note"])
    if gain["skipped"]:
        notes.append("case 101 跳过（%s）" % gain["skipped"])
    notes.append(
        "case 100 扣 %d 点、case 101 积累 %d 点（上限 %d），181[%d] %d -> %d"
        % (-cost["delta"], gain["gained"], c.fairy_cap(), target, before, after)
    )
    return {target: delta}, "；".join(notes)
