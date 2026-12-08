"""`Enemy_property` 的 Python 复刻（M2）。

Ruby 侧的 `Enemy_property` 被 7 个脚本重复打开、合计 2.8 万行，其中
`battle_init` 之后是一长串 `if @mequip.include?(N)` / `have_skill(q, N)`
的特判。逐行翻译不现实，所以这里按「差分驱动」的方式推进：

1. 先实现基础属性（`$data_enemies` 的原始值 + 通用修正），
2. 用 `mota/core/tests/battle_ref.rb` 的 Ruby 结果当 gold，
3. 对不上的字段，照 `--trace` 给出的「哪一行改成了什么」逐段补。

角色侧（`str` / `dex` / `maxhp` / `maxsp` / `vampire` 等）依赖 `★主角面板属性`
里的几百行，M2 阶段先由外部传入（`ActorView`），不在本模块复刻。

单位与取整约定（和 Ruby 1.8 保持一致）：

* Ruby 的 `Float#to_i` 是向零截断，Python 用 `int()` 同义；
* Ruby 的整数除法 `/` 在两边都是整数时是向下取整，Python 用 `//`；
* 但游戏代码里大量 `*0.98` 之类是浮点运算，别随手换成整数运算。
* Ruby 的整数 `-a / b` 是 `(-a) // b`（向负无穷取整），别写成 `-(a // b)`。

怪物技能表直接用 `state.enemy_skills`（真实 `element_ranks` 语义）。注意
`Skills.rxdata` 里有些技能 `description == "txt"`，游戏在 `Monster.Load`
（`1212556:889-897`）里会从 `Info/Skill/<技能名>.txt` 读取并覆盖，
再 `description[3..]` 去掉前 3 个字符；`battle_init` 判断「描述里有没有 `\v`」
依赖这份覆盖后的文本，所以 `_skill_description` 也照做（只影响解析，不改 State）。
"""
from __future__ import annotations

import math
import os
from typing import Any, Iterable

from .marshal_reader import RubyObject
from .state import State

__all__ = ["EnemyProperty", "ActorView", "attr_of", "rshield"]


def rshield(a: float) -> float:
    """`Game_Actor#rshield`（★主角面板属性.rb:1914）：把护甲值转成减伤系数。

        a >= 0: 1 - (a*0.06)/(1 + 0.06*a)
        a <  0: 1 + (-a*0.06)

    实测：armor 18 / armorbreak 7 → a=11 → 0.6024，与 Ruby 一致。
    """
    if a >= 0:
        return 1 - (a * 0.06) / (1 + 0.06 * a)
    return 1 + (-a * 0.06)


def attr_of(obj: Any, key: str, default: Any = None) -> Any:
    """从 RubyObject / dict 里取字段（去掉 `@`）。"""
    if isinstance(obj, RubyObject):
        return obj.attrs.get(key, default)
    if isinstance(obj, dict):
        return obj.get(key, default)
    return default


def _truthy(value: Any) -> bool:
    """Ruby 真值：只有 nil / false 为假（0 和 "" 都为真）。"""
    return value is not None and value is not False


# `player_first_active`（37263335:1100-1398）里所有会改状态的装备分支。
# M2 只实现了 150 / 21；其余 id 一旦出现在 mequip 里就必须报错，
# 不能静默跳过（以后换装备组合时会立刻暴露）。
FIRST_ACTIVE_EQUIPS: dict[int, str] = {
    150: "1102-1114",
    139: "1115-1118",
    151: "1119-1124",
    166: "1119-1124",
    118: "1119-1124",
    75: "1119-1124",
    170: "1125-1129",
    180: "1125-1129",
    152: "1130-1137",
    21: "1138-1142",
    33: "1144-1153",
    221: "1166-1168",
    224: "1169-1177",
    225: "1169-1177",
    229: "1178-1180",
    42: "1181-1193",
    86: "1194-1198",
    64: "1199-1201",
    89: "1202-1204",
    196: "1205-1211",
    200: "1212-1218",
    63: "1219-1226",
    197: "1227-1238",
    130: "1239-1263",
    120: "1264-1284",
    9: "1285-1291",
    212: "1292-1304",
    226: "1305-1317",
    191: "1318-1332",
    233: "1333-1335",
    67: "1336-1338",
    31: "1342-1344",
}
FIRST_ACTIVE_IMPLEMENTED = frozenset({150, 21, 139, 42})


class ActorView:
    """当前出战角色的只读视图。

    M2 阶段这些值由参考计算器导出（`battle_ref.rb --actor-attrs`），
    等 M3/M4 再把 `★主角面板属性` 的公式搬过来。

    这里的字段名与 `battle_ref.rb` 的 `--actor-attrs` 输出对齐；
    `check_buff` / `get_buff_time` 只做「空状态」下的默认值，样本里
    actor 没有 buff（`states=[]`）。
    """

    FIELDS = (
        "level", "hp", "sp", "maxhp", "maxsp",
        "str", "dex", "agi", "int",
        "vampire", "magicvp", "sprecover2", "sprate",
        "equip_id", "skills", "states", "states_turn", "name",
        "armorbreak", "atkspeed", "hprecover", "sprecover", "shield",
        "hitrate", "miss", "defence", "magicdef", "skilldam",
        "decelresi", "all_skill", "base_str", "magicpower",
        "power2", "power3",
    )

    def __init__(self, data: dict | None = None, ruby_obj: Any = None) -> None:
        self._data: dict = dict(data or {})
        self._obj = ruby_obj
        if ruby_obj is not None and not self._data:
            for key in self.FIELDS:
                value = attr_of(ruby_obj, key)
                if value is not None:
                    self._data[key] = value
            for key in ("equip_id", "skills", "states"):
                if key not in self._data:
                    value = attr_of(ruby_obj, key)
                    if value is not None:
                        self._data[key] = value

    def __getattr__(self, item: str) -> Any:
        if item.startswith("_"):
            raise AttributeError(item)
        if item in self._data:
            return self._data[item]
        # 没提供的字段按 Ruby 的默认语义给 0 / 空数组，避免 AttributeError 到处炸
        return 0 if item not in ("equip_id", "skills", "states", "states_turn", "name",
                                 "all_skill") else (
            "" if item == "name" else []
        )

    # ------------------------------------------------------------ Game_Actor 方法

    @property
    def decelresi(self) -> float:
        value = self._data.get("decelresi")
        return 1 if value is None else value

    @property
    def all_skill(self) -> list:
        value = self._data.get("all_skill")
        if value is None:
            return list(self.skills)
        return list(value)

    def rshield(self, a: float | None = None) -> float:
        """★主角面板属性.rb:1914。"""
        if a is None:
            a = self.shield
        return rshield(a)

    def prshield(self, a: float | None = None) -> float:
        """★主角面板属性.rb:1897（var279 / var232 对样本都是 0）。"""
        if a is None:
            a = self.shield
        if a >= 0:
            a = 1 - (a * 0.06) / (1 + 0.06 * a)
            return a
        return 1 + (-a * 0.06)

    def check_buff(self, buff_id: int) -> bool:
        """`Game_Actor#check_buff`：样本 actor 的 `states` 为空，只做成员判断。"""
        states = self._data.get("states") or []
        return buff_id in states

    def get_buff_time(self, buff_id: int) -> int:
        turns = self._data.get("states_turn") or {}
        try:
            return int(turns.get(buff_id, 0) or 0)
        except AttributeError:
            return 0

    def get_buff_lv(self, buff_id: int) -> int:
        return self.get_buff_time(buff_id)

    def __repr__(self) -> str:
        return "ActorView(%s L%s hp=%s/%s str=%s dex=%s)" % (
            self._data.get("name", "?"), self._data.get("level"),
            self._data.get("hp"), self._data.get("maxhp"),
            self._data.get("str"), self._data.get("dex"),
        )


class EnemyProperty:
    """一只怪（或多只同时参战）的战斗属性容器。

    参数与 Ruby 的 `Enemy_property.new(enemyid, event_id, area, battlesw)` 对齐：

        eids      整数或整数列表（多怪同时参战时是列表）
        evids     整数或整数列表，与 eids 逐位对应
        area      范围光环参数（默认 []）
        battlesw  False 时只做 battle_init，不跑循环（等价于 --attrs）
    """

    def __init__(
        self,
        state: State,
        eids: int | Iterable[int],
        evids: int | Iterable[int] = 0,
        area: list | None = None,
        battlesw: bool = False,
        actor: ActorView | None = None,
    ) -> None:
        self.state = state
        self.elist = [eids] if isinstance(eids, int) else list(eids)
        if isinstance(evids, int):
            self.evlist = [evids]
        else:
            self.evlist = list(evids)
        if not self.elist:
            raise ValueError("eids 不能为空")
        # Ruby: @enemyid 取列表第一个，@eid 同理
        self.enemyid = self.elist[0]
        self.eid = self.evlist[0] if self.evlist else 0
        self.area = area or []
        self.battlesw = battlesw
        self.actor = actor or ActorView(ruby_obj=state.actor())

        # ---------------------------------------------------------- 实例变量
        # 以下名字与 Ruby 一一对应；battle_init 会重新初始化它们
        self.battlesw = battlesw
        self.mofang = 0
        self.animation: list = []
        self.emirror: list = []
        self.estatus: dict = {}
        self.afterevent: list = []
        self.fairycost = 0
        self.eskill: list[dict] = []
        self.mskill: list = []
        self.mdebuff: list = []

        self.mlevel = 0
        self.mequip: list = []
        self.mcthi = 0
        self.spcost: float = 0
        self.soulcost = 0
        self.mmaxhp = 0
        self.mhp = 0
        self.ma = 0
        self.md = 0
        self.devotion = False
        self.mvampire = 0
        self.magicvp = 0
        self.mdcskill = 0

        self.elevel: list = []
        self.ea: list = []
        self.eacomp: list = []
        self.espcomp: list = []
        self.ed: list = []
        self.ehp: list = []
        self.emaxhp: list = []
        self.emakedamage: list = []
        self.eskilldamage: list = []
        self.enopuredam: list = []
        self.enodamage: list = []
        self.enodamagecomp: list = []
        self.edecdamage: list = []
        self.edecdamagecomp: list = []
        self.enomagic: list = []
        self.enomagiccomp: list = []
        self.edecmagic: list = []
        self.edecmagiccomp: list = []
        self.evampire: list = []
        self.ecombo: list = []
        self.oldecombo: list = []
        self.ecrit: list = []
        self.ecritvalue: list = []
        self.ejianwu: list = []
        self.emiss: list = []
        self.emisszero: list = []
        self.ebkb: list = []
        self.emohu: list = []
        self.edead: list = []
        self.oldeshield: list = []
        self.oldeshieldcomp: list = []
        self.eshield: list = []
        self.eshieldcomp: list = []
        self.epoxie: list = []
        self.ehudun: list = []
        self.epassskill: list = []
        self.epassbreak: list = []
        self.ecanattack: list = []
        self.ecanspell: list = []
        self.edizzy: list = []
        self.edebuff: list = []
        self.firstmiss: list = []
        self.eturn: list = []
        self.eturnr: list = []
        self.efight: list = []
        self.efightvalue: list = []
        self.lsvar: list = []
        self.haveally = False
        self.firstdizzy = False
        self.firstxiwa = False

        self.mcombo = 0.0
        self.mcomboini = 0.0
        self.mmiss = 0.0
        self.mmisszero = 0
        self.mhpre = 0.0
        self.mmanare = 0.0
        self.mhprerate = 1
        self.msprerate = 1
        self.oldmshield = 0.0
        self.mshield = 0.0
        self.oldmcombo = 0
        self.mphysicaldef = 1.0
        self.mdecdamage = 0
        self.mmagicdef = [0, 0]
        self.mskilldef = 1.0
        self.mskilldam = 1.0
        self.mpuredef = 1.0
        self.mskillcount = 0
        self.mallbuffsave: list = []
        self.poison = 0
        self.mcrit = 1.0
        self.mhitrate = 1.0
        self.mdecelresi = 1.0
        self.kind: list = []
        self.summon0 = None
        self.summon1 = None
        self.summon2 = None
        self.summon3 = None

        self.edamage: float = 0
        self.alldamage = 0
        self.havedamage = False
        self.mturn = 0
        self.mturnr = 0
        self.mfight: list = []
        self.mfightvalue: list = []
        self.mcanattack = 0
        self.mcanspell = 0
        self.mdizzy = 0
        self.matked = False
        self.eatked = False
        self.rtarget = 0
        self.target = self.enemyid
        self.first_sign = True
        self.turncount = 0
        self.nowin = 0
        self.jgbcheck = False

    # ------------------------------------------------------------------ 工具

    def enemy_data(self, index: int) -> Any:
        return self.state.enemy_data(self.elist[index])

    def mequip_has(self, item_id: int) -> bool:
        return item_id in self.mequip

    def _var(self, index: int) -> Any:
        """`$game_variables[index]`：存档里 nil 也会被 `Game_Variables#[]` 变成 0。"""
        return self.state.var(index, 0)

    def _switch(self, index: int) -> bool:
        return self.state.switch(index)

    def _var_elem(self, index: int, sub: int) -> Any:
        """`$game_variables[index][sub]`（如 `$game_variables[181][42]`）。

        181 在存档里是「装备开关表」，list 取元素；若整张表是整数（没初始化），
        Ruby 的 `Integer#[]` 是取二进制位，这里照做。
        """
        value = self._var(index)
        if isinstance(value, dict):
            return value.get(sub)
        if isinstance(value, (list, tuple)):
            return value[sub] if 0 <= sub < len(value) else None
        if isinstance(value, int) and not isinstance(value, bool):
            return (value >> sub) & 1 if sub >= 0 else 0
        return None

    def _v226(self, key: int) -> Any:
        """`$game_variables[226][key]`。226 在样本里是 0（Ruby Integer#[] 取二进制位）。"""
        value = self._var(226)
        if isinstance(value, dict):
            return value.get(key, 0)
        if isinstance(value, (list, tuple)):
            return value[key] if 0 <= key < len(value) else 0
        if isinstance(value, int) and not isinstance(value, bool):
            if key < 0:
                raise NotImplementedError("Integer#[] 负数下标：%d" % key)
            return (value >> key) & 1
        return 0

    def _v232(self) -> list:
        """`$game_variables[232]`：0 表示空，否则是一个 buff 列表。"""
        value = self._var(232)
        if isinstance(value, (list, tuple)):
            return list(value)
        if value in (0, None, False):
            return []
        raise NotImplementedError("var232 不是数组：%r" % (value,))

    def _est(self, key: int) -> Any:
        return self.estatus.get(key)

    def _est_q(self, key: int, q: int) -> Any:
        """`@estatus[key][q]`：列表状态按 q 取，没填的位置视为 nil。"""
        value = self.estatus.get(key)
        if value is None:
            return None
        if isinstance(value, (list, tuple)):
            return value[q] if 0 <= q < len(value) else None
        return value

    def _add_edamage(self, delta: float) -> None:
        """`Self#edamage+=`（5552905:18-38）：护盾吸收 + 记录 `@havedamage`。

        Ruby 里 `self.edamage += x` 走 setter，而 `@edamage -= x` 走实例变量。
        只有 setter 会更新 `@havedamage` / `@alldamage`，所以这里的区分很重要
        （227 样本的 `havedamage=true` 就是靠这个）。
        """
        new = self.edamage + delta
        if new > self.edamage:
            dam = new - self.edamage
            if self._est(333):
                new -= dam
            elif self.mofang > 0:
                if dam < self.mofang:
                    self.mofang -= dam
                    new -= dam
                else:
                    new -= self.mofang
                    self.mofang = 0
            if new > self.edamage:
                self.alldamage += dam
                self.havedamage = True
        self.edamage = new

    def _est_set(self, key: int, value: Any) -> None:
        self.estatus[key] = value

    def _assert_skill_set(self, where: str, q: int, checked: Iterable[int]) -> None:
        """这些技能都会让参考分支产生额外伤害/状态，M2 没复刻时明确报错。"""
        for sid in checked:
            if self.have_skill(q, sid):
                raise NotImplementedError(
                    "%s 用到技能 %d 的特判，M2 未复刻（q=%d）" % (where, sid, q))

    def _enemy_skill_ids(self, index: int) -> list[int]:
        """`$enemies_skills[eid]`（`State` 已从真实 `element_ranks` 建好）。"""
        eid = self.elist[index]
        skills = self.state.enemy_skills
        return list(skills[eid]) if 0 <= eid < len(skills) else []

    def _name_parts(self, index: int) -> list[str]:
        name = attr_of(self.enemy_data(index), "name", "")
        return str(name).split(":")

    def _skill_description(self, sid: int) -> str:
        """复刻 `Monster.Load` 对 `description == "txt"` 的技能描述覆盖。

        `1212556_怪物属性拓展.rb:889-897`：

            if i.description=="txt"
              file=File.open("Info/Skill/#{i.name.split("Lv")[0].split(":")[0]}.txt")
              i.description=file.read()
              i.description=i.description[3,i.description.size-3]
            end

        `battle_init` 只需要判断描述里有没有 `\\v`（决定 `name.split(':')[kk]` 的
        `kk` 自增），所以把文本读出来即可；文件不存在时明确报错。
        """
        skill = self.state.skill(sid)
        desc = attr_of(skill, "description", "")
        desc = "" if desc is None else str(desc)
        if desc != "txt":
            return desc
        name = str(attr_of(skill, "name", ""))
        base = name.split("Lv")[0].split(":")[0]
        path = os.path.join(self.state.game_dir, "Info", "Skill", base + ".txt")
        if not os.path.exists(path):
            raise NotImplementedError(
                "Monster.Load 需要 %s（1212556:889-897），文件不存在" % path)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        return text[3:]

    # ------------------------------------------------------------ battle_init

    def _reset_battle_state(self) -> None:
        """把 battle_init 会 append 的数组清空，保证可以重复调用。"""
        for name in (
            "elevel", "ea", "eacomp", "espcomp", "ed", "ehp", "emaxhp",
            "emakedamage", "eskilldamage", "enopuredam", "enodamage",
            "enodamagecomp", "edecdamage", "edecdamagecomp", "enomagic",
            "enomagiccomp", "edecmagic", "edecmagiccomp", "evampire", "ecombo",
            "oldecombo", "ecrit", "ecritvalue", "ejianwu", "emiss", "emisszero",
            "ebkb", "emohu", "edead", "oldeshield", "oldeshieldcomp", "eshield",
            "eshieldcomp", "epoxie", "ehudun", "epassskill", "epassbreak",
            "ecanattack", "ecanspell", "edizzy", "edebuff", "firstmiss",
            "eturn", "eturnr", "efight", "efightvalue", "lsvar", "mskill",
            "mdebuff", "emirror", "kind",
        ):
            setattr(self, name, [])
        self.estatus = {}
        self.afterevent = []
        self.animation = []
        self.summon0 = self.summon1 = self.summon2 = self.summon3 = None

    def battle_init(self) -> None:
        """对应 `★战斗属性初始化.rb:5` 的 `battle_init`（M2 子集）。

        已实现：基础属性、玩家侧派生量、怪物技能表（`$enemies_skills` →
        `@eskill` / `@efight`）、样本里实际走到的通用被动。
        没走到的特判（装备 / 技能）在条件成立时抛 `NotImplementedError`，
        注释里写了 Ruby 文件:行号，不返回假值。
        """
        self._reset_battle_state()
        actor = self.actor
        self.mofang = 0
        self.animation = []
        self.emirror = []
        self.estatus = {}
        self.afterevent = []
        self.fairycost = 0
        # 上帝之手（area 372）会往 elist 里塞召唤物；样本 area=[]，不涉及
        if self.area:
            raise NotImplementedError(
                "@area 非空（范围光环/上帝之手）未复刻：96098059:28-37")

        # ---------------------------------------------------------- 玩家快照
        self.mskill = [0] * len(actor.skills)
        self.mdebuff = []
        self.mlevel = actor.level
        self.mequip = list(actor.equip_id or [])
        self.mcthi = 0
        self.spcost = 0
        self.soulcost = 0
        self.mmaxhp = actor.maxhp
        self.mhp = actor.hp
        self.ma = actor.str
        self.md = actor.dex
        self.devotion = False
        self.mvampire = actor.vampire
        self.magicvp = actor.magicvp
        self.mdcskill = 0

        n = len(self.elist)
        # ---------------------------------------------------------- 怪物基础值
        for i in range(n):
            e = self.enemy_data(i)
            self.elevel.append(attr_of(e, "str", 0))
            self.ea.append(attr_of(e, "atk", 0))
            self.eacomp.append(1)
            self.espcomp.append(0)
            self.ed.append(attr_of(e, "pdef", 0))
            self.ehp.append(attr_of(e, "maxhp", 0))
            self.ecombo.append(attr_of(e, "agi", 0))
            self.enomagiccomp.append(1)
            self.oldeshieldcomp.append(0)
            if self.elevel[i] >= 16:
                self.oldeshield.append(attr_of(e, "eva", 0))
                self.enomagic.append((100 - attr_of(e, "mdef", 0)) / 100.0)
            else:
                self.oldeshield.append(0)
                self.enomagic.append(1)
            # 暗绘 / 崩裂禁锢（96098059:190-211）：样本 var388/var303 是空 Hash
            dark = self._var(388)
            if isinstance(dark, dict) and dark:
                raise NotImplementedError("暗绘（var388）未复刻：96098059:190-201")
            crack = self._var(303)
            if isinstance(crack, dict) and crack:
                raise NotImplementedError("崩裂禁锢（var303）未复刻：96098059:203-211")
            if self.mequip_has(200):     # 圣剑 96098059:222-228
                base = attr_of(e, "eva", 0)
                ratio = 0.36 if (self.mequip_has(137) or self.mequip_has(115)) else 0.3
                self.oldeshield[i] -= ratio * base
            if self.mequip_has(31) and self._switch(232):  # 暗影邪典
                base = attr_of(e, "eva", 0)
                ratio = 0.06 if (self.mequip_has(137) or self.mequip_has(115)) else 0.05
                self.oldeshield[i] -= ratio * base
            self.oldeshield[i] -= actor.armorbreak
            self.eshield.append(rshield(self.oldeshield[i]))
            self.eshieldcomp.append(0)
            self.emaxhp.append(self.ehp[i])
            self.emakedamage.append(1)
            self.eskilldamage.append(1)
            self.enopuredam.append(1)
            self.enodamage.append(1)
            self.enodamagecomp.append(1)
            self.edecdamage.append(0)
            self.edecdamagecomp.append(0)
            self.edecmagic.append(0)
            self.edecmagiccomp.append(0)
            self.evampire.append(0)
            self.ecrit.append(1)
            self.ecritvalue.append(1)
            self.ejianwu.append(1)
            self.emiss.append(1)
            self.emisszero.append(0)
            self.ebkb.append(0)
            self.emohu.append(0)
            self.edead.append(False)
            self.ehudun.append(0)
            if i < len(self.emirror) and self.emirror[i] is not None:
                raise NotImplementedError("幻象属性（@emirror）未复刻：96098059:259-270")

        # ---------------------------------------------------------- 玩家派生量
        self.mcombo = actor.atkspeed
        self.mcomboini = math.sqrt(max(actor.atkspeed, 0)) / 10.0
        self.mmiss = 1 - actor.miss
        self.mmisszero = 0
        self.mhpre = actor.hprecover
        self.mmanare = actor.sprecover
        self.mhprerate = 1
        self.msprerate = 1
        self.oldmshield = actor.shield
        self.mshield = actor.rshield()
        self.mphysicaldef = 1
        self.mdecdamage = actor.defence
        self.mmagicdef = list(actor.magicdef or [0, 0])
        self.mskilldef = 1
        self.mskilldam = actor.skilldam
        self.mpuredef = 1
        self.mskillcount = 0
        if self._v232():
            self.mallbuffsave = self._v232()
        self.poison = 0
        self.mcrit = 1
        self.mhitrate = actor.hitrate
        self.mdecelresi = actor.decelresi
        self.kind = []
        self.summon0 = None
        self.summon1 = None
        self.summon2 = None
        self.summon3 = None

        if self._switch(193):  # 休闲模式 96098059:305-308
            self.mphysicaldef *= 0.7
            self.mskilldef *= 0.7

        # ---------------------------------------------------------- 怪物技能表
        self.eskill = [{} for _ in range(n)]
        self.kind = [0] * n
        zdskill: list[list[int]] = [[] for _ in range(n)]
        zdvalue: list[list[str]] = [[] for _ in range(n)]
        zdnum: list[list[int]] = [[] for _ in range(n)]
        for q in range(n):
            kk = 0
            for sid in self._enemy_skill_ids(q):
                self.kind[q] += 1
                skill = self.state.skill(sid)
                if skill is None:
                    raise NotImplementedError("找不到技能数据：%d" % sid)
                scope = attr_of(skill, "scope", 0)
                desc = self._skill_description(sid)
                has_v = "\\v" in desc
                if scope == 5:
                    raise NotImplementedError(
                        "scope==5 的召唤/分队技能未复刻：96098059:323、技能 %d" % sid)
                if scope in (3, 4):
                    if has_v:
                        kk += 1
                        parts = self._name_parts(q)
                        if kk >= len(parts):
                            raise NotImplementedError(
                                "技能 %d 的 name.split(':')[%d] 越界：96098059:331"
                                % (sid, kk))
                        self.eskill[q][sid] = parts[kk]
                    else:
                        self.eskill[q][sid] = 0
                if scope <= 2:
                    if has_v:
                        kk += 1
                        parts = self._name_parts(q)
                        if kk >= len(parts):
                            raise NotImplementedError(
                                "技能 %d 的 name.split(':')[%d] 越界：96098059:339"
                                % (sid, kk))
                        s = parts[kk]
                        num = s.split("&")[1] if len(s.split("&")) > 1 else None
                        zdnum[q].append(999 + len(zdskill[q]) if num is None else int(num))
                    else:
                        s = ""
                        zdnum[q].append(999 + len(zdskill[q]))
                    zdskill[q].append(sid)
                    zdvalue[q].append(s.split("&")[0] if has_v else "")
            # Ruby 的冒泡排序（96098059:357-371）；样本每组最多 1 个，排序无歧义
            order = sorted(range(len(zdskill[q])), key=lambda j: zdnum[q][j])
            zdskill[q] = [zdskill[q][j] for j in order]
            zdvalue[q] = [zdvalue[q][j] for j in order]

        self.oldmcombo = self.mcombo          # 96098059:373
        self.oldecombo = list(self.ecombo)    # 96098059:374-377

        # ---------------------------------------------------------- 玩家装备被动
        # 96098059:378-477。已实现：31/25（崎岖法袍 -> devotion）、18（寒铁钢爪）；
        # 其余会改属性的装备显式列出来，命中就报错。
        if self.mequip_has(31) or self.mequip_has(25):
            self.devotion = True            # 96098059:379-380 崎岖法袍
        if self.mequip_has(18):             # 96098059:382-388 寒铁钢爪
            for q in range(n):
                if self.mlevel >= self.elevel[q] and self.elevel[q] < 12:
                    self.enodamage[q] *= 1.4
        if self.mequip_has(31) and self._switch(232):
            raise NotImplementedError(
                "暗影邪典（装备 31 + switch232）未复刻：96098059:405-412")
        for eid in (75, 89, 172, 228, 152, 63, 51, 216, 131, 189,
                    222, 125, 124, 118, 229, 170, 166, 151, 197, 114, 165, 174):
            if self.mequip_has(eid):
                raise NotImplementedError(
                    "装备 %d 的 battle_init 被动未复刻：96098059:378-477" % eid)
        self.firstmiss = [0] * n
        self.edamage = 0
        self.alldamage = 0
        if self._var(337) != 0 and self._switch(281):
            raise NotImplementedError("荆棘迷宫解除（var337）未复刻：96098059:481-483")
        self.havedamage = False
        self.eturn = [0] * n
        self.eturnr = [0] * n
        self.efight = [[] for _ in range(n)]
        self.efightvalue = [[] for _ in range(n)]
        self.ecanattack = [0] * n
        self.epassbreak = [0] * n
        self.ecanspell = [0] * n
        self.edizzy = [0] * n
        self.edebuff = [[] for _ in range(n)]
        self.lsvar = []
        self.epassskill = [[] for _ in range(n)]
        self.konghe()

        # ------------------------------------------------ 怪物永久被动 96098059:498-978
        # 样本/静态属性用例用到的：203 → 72（剑舞），227 → 6（闪避），
        # 226 → 31（混沌一击）；其它没复刻的命中就报错。
        passive_ids = (
            99, 252, 341, 289, 297, 151, 306, 344, 107, 149, 250, 294, 295,
            390, 228, 3, 4, 5, 6, 54, 14, 55, 32, 9, 13, 18, 31, 21, 45, 46,
            352, 68, 206, 72, 362, 378, 86, 104, 153, 155, 157, 191, 189, 239,
            203, 280, 210, 261, 212, 244, 66, 70, 217, 223, 373, 245, 309, 323,
            293,
        )
        implemented_passives = (6, 31, 72)
        for q in range(n):
            self.edebuff[q] = []
            self.firstmiss[q] = 0
            self.epassskill[q] = []
            self.epassbreak[q] = 0
            for sid in passive_ids:
                if not self.have_skill(q, sid):
                    continue
                if sid in implemented_passives:
                    self.enemy_new_pass(q, sid)
                else:
                    raise NotImplementedError(
                        "怪物被动 %d 未复刻：96098059:503-978" % sid)
            # 96098059:951-978
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
            self.eturn[q] = 0
            self.eturnr[q] = 0
            self.efight[q] = []
            self.efightvalue[q] = []
            self.ecanattack[q] = 0
            self.ecanspell[q] = 0
            self.edizzy[q] = 0
            if self.have_skill(q, 293):
                raise NotImplementedError("天煞归位未复刻：96098059:959-977")

        # 96098059:980-1003（结阵作战）
        if self._est(135) is not None:
            raise NotImplementedError("结阵作战（@estatus[135]）未复刻：96098059:980-1003")

        self.mturn = 0
        self.mturnr = 0
        self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        self.mfight = []
        self.mfightvalue = []
        self.mcanattack = 0
        self.mcanspell = 0
        self.mdizzy = 0

        # 生成玩家行动列表（96098059:1013-1041）：样本 var183 全 0
        if not self.actor.check_buff(35):
            order = self._var(183)
            if not isinstance(order, (list, tuple)):
                order = []
            sign = -1
            for i in range(len(order)):
                idx = len(order) - 1 - i
                value = order[idx]
                if value > 0 and (value in self.actor.all_skill or self._switch(274)):
                    sign = idx
                    break
            for i in range(sign + 1):
                value = order[i]
                if value > 0 and (value not in self.actor.all_skill) and not self._switch(274):
                    self.mfight.append(0)
                    self.mfightvalue.append("")
                    continue
                self.mfight.append(value)
                pushed = False
                for j in range(len(self.actor.skills)):
                    if self.actor.skills[j] == value:
                        self.mfightvalue.append(self._var_list(180, j, ""))
                        pushed = True
                        break
                if value == 0 or not pushed:
                    self.mfightvalue.append("")

        for eid in (228, 67, 126, 119):
            if self.mequip_has(eid):
                raise NotImplementedError("装备 %d 的玩家被动未复刻：96098059:1042-1054" % eid)
        if self.actor.get_buff_time(35) > 0:
            raise NotImplementedError("上古封印（buff35）未复刻：96098059:1052-1053")
        if self.actor.get_buff_time(23) > 0:
            raise NotImplementedError("查克拉魔法（buff23）未复刻：96098059:1055-1058")
        if self.mequip_has(self._var(231)) and self._var(231) > 0:
            raise NotImplementedError("夜魔祭品（var231）未复刻：96098059:1061-1086")
        if self.mequip_has(72) and self._var_list(181, 72, None) == -1:
            raise NotImplementedError("灵匣未复刻：96098059:1087-1089")
        if self._var(226) != 0:
            raise NotImplementedError("天赋（var226）未复刻：96098059:1095-1105")
        if self.mequip_has(194):
            raise NotImplementedError("超凡否决挂饰未复刻：96098059:1106-1109")
        if self.actor.check_buff(7):
            raise NotImplementedError("微光披风/蝴蝶/幽冥披巾未复刻：96098059:1110-1116")

        # 先手判定（96098059:1117-1137）：样本装备都不在列表里
        # 跳刀/黑皇杖/猎鹰/希瓦/永世法衣（96098059:1138-1187）
        for eid in (74, 156, 195, 211, 233):
            if self.mequip_has(eid) and self._var_list(181, eid, None) == -1:
                raise NotImplementedError(
                    "先手装备 %d 未复刻：96098059:1138-1187" % eid)

        # 我方核心被动（96098059:1188-1260）：var284=227（冰川1）
        if self._switch(206):
            raise NotImplementedError("switch206 下的冰潮被动未复刻：96098059:1189-1221")
        core = self._var(284)
        if core in (227, 254):
            try:
                check = self.actor.skills.index(core)
            except ValueError:
                check = None
            if check is not None and not self._tuihua():
                raw = self._var_list(180, check, "0-0")
                a = str(raw).split("-")
                self.mphysicaldef *= 1 - int(a[0]) * 0.01
                self.mskilldef *= 1 - int(a[1]) * 0.01
                if core == 254 and self._v226(35) >= 1:
                    raise NotImplementedError("冰川2 仿生之川未复刻：96098059:1237-1240")
        elif core in (226, 253, 328, 331):
            raise NotImplementedError("冰潮/真红/川潮被动未复刻：96098059:1190-1259")

        # 我方通用被动（96098059:1262-1292）
        for sid in self.actor.all_skill:
            if sid in (150, 301, 330):
                raise NotImplementedError("玩家被动 %d 未复刻：96098059:1262-1291" % sid)

        if self._v232():
            for j in self._v232():
                if j and j[0] in (4, 18, 33, 16):
                    raise NotImplementedError("恢复神符/玉璋/幻象/结晶 未复刻：96098059:1293-1317")

        self._wulidec = self.mphysicaldef
        self._mofadec = self.mskilldef
        self.area_skill()
        self.map_dam()
        self.support_skill(zdskill, zdvalue)
        if self._v232():
            raise NotImplementedError("昏睡红茶（var232）未复刻：96098059:1323-1333")

        mzmcheck = bool(self.mequip_has(29) and not self.firstdizzy)
        if mzmcheck:
            self.mturn = 0

        # -------------------------------------------- 怪物行动列表 96098059:1337-1621
        for q in range(n):
            if q < len(self.emirror) and self.emirror[q] is not None:
                parts = str(self.emirror[q]).split("-")
                if len(parts) <= 5:
                    continue
            for pair, sid in enumerate(zdskill[q]):
                skilldmg = 0.0
                self.efight[q].append(sid)
                self.efightvalue[q].append(zdvalue[q][pair])
                if sid in (7, 12, 16, 58, 211, 241, 393):
                    # 这些技能会在行动列表里展开成多次；样本不涉及
                    raise NotImplementedError(
                        "怪物技能 %d 的行动列表展开未复刻：96098059:1347-1586" % sid)
                self._add_edamage(float(skilldmg))
            if not self.efight[q]:
                self.efight[q].append(0)

        # 绝对先手（96098059:1624-1661）
        for q in range(n):
            for sid in (114, 259, 298):
                if self.have_skill(q, sid):
                    raise NotImplementedError(
                        "先手/无限精力技能 %d 未复刻：96098059:1625-1660" % sid)
            if self.got_p(288):
                raise NotImplementedError("分则能成（288）未复刻：96098059:1635-1641")

        if self.mequip_has(170) or self.mequip_has(180):
            raise NotImplementedError("金箍棒/黯灭未复刻：96098059:1665-1669")
        if self.mequip_has(217) or self.mequip_has(229):
            raise NotImplementedError("阿哈利姆之书/怪蛇未复刻：96098059:1667-1672")
        if self.mequip_has(171) or self.mequip_has(182):
            raise NotImplementedError("缚灵锁未复刻：96098059:1673-1677")
        if self.mequip_has(68):
            raise NotImplementedError("闪烁匕首未复刻：96098059:1731-1742")

        self.first_sign = True
        self.turncount = 0
        if not self.mfight:
            self.mfight = [0]
        self.checktarget()
        self.support_skill2(zdskill, zdvalue)
        if self._switch(166):
            for q in range(n):
                self.emaxhp[q] *= 1.2
                self.ehp[q] *= 1.2
        if not self.battlesw:
            return
        # battle_finished 之后的先手附加（96098059:1808-1945）样本用不到
        if self.mequip_has(182) or self.mequip_has(171) or self.mequip_has(173):
            raise NotImplementedError("缚灵锁/阿托斯先手未复刻：96098059:1808-1818")
        if self.mequip_has(114):
            raise NotImplementedError("突破速度未复刻：96098059:1819-1824")
        if self.actor.check_buff(6):
            raise NotImplementedError("诡计之雾破隐未复刻：96098059:1826-1830")
        for eid in (188, 194, 136, 155, 193, 128):
            if self.mequip_has(eid):
                raise NotImplementedError(
                    "破隐/否决装备 %d 未复刻：96098059:1834-1945" % eid)

    # ------ battle_init 内部工具

    def _tuihua(self) -> bool:
        return bool(self.state.__dict__.get("tuihua", False))

    def _var_list(self, index: int, key: int, default: Any) -> Any:
        value = self._var(index)
        if isinstance(value, (list, tuple)):
            return value[key] if 0 <= key < len(value) else default
        if isinstance(value, dict):
            return value.get(key, default)
        return default

    def konghe(self) -> None:
        """`75381327_主角技能.rb:16-28`：地图事件施加的「恐吓/蛇毒」。

        **共享假设（不是精确复刻）**：`Game_Event#rape?` / `#enemy_snake` 是
        脚本在实时地图事件上算的，快照里没有；`battle_ref.rb` 的
        `patch_nilclass` 把缺失事件的方法补成 false，这里同样按「事件不存在
        → false」处理。样本 evid 38/24 在 battle_init 后 ehp 没变化，与该假设
        一致；如果以后的事件真的带 rape?/enemy_snake，这里会静默漏效果，
        需要先用 `--var`/真实事件补上。
        """
        return

    def area_skill(self) -> None:
        """`65115778_怪物技能.rb:2302`：@area 为空时是空循环。"""
        if self.area:
            raise NotImplementedError("范围光环 @area 非空未复刻：65115778:2302")
        return

    def map_dam(self) -> None:
        """`75381327_主角技能.rb:3-15`：战前地图事件伤害。

        **共享假设（不是精确复刻）**：`Game_Event#hunt` 是脚本实时算的，
        快照里没有；`battle_ref.rb` 的 `patch_nilclass` 给缺失事件补 `hunt=0`，
        这里也按 hunt=0 处理——除了把 `Integer - Float` 变成 Float
        （Ruby 里 `@ehp -= 0.0`），不改 ehp 的值。样本 evid=38/24 的
        `battle_init` 后 ehp 与 emaxhp 相等，可反证 hunt=0。
        """
        for q in range(len(self.elist)):
            if self.evlist[q] in (0, None):
                continue
            self.ehp[q] = self.ehp[q] - 0.0

    def support_skill(self, zdskill, zdvalue) -> None:
        """`65115778_怪物技能.rb:2119`：只遍历 `$supskill`，样本为空。"""
        if self.state.supskill:
            raise NotImplementedError("支援技能 $supskill 未复刻：65115778:2119")

    def support_skill2(self, zdskill, zdvalue) -> None:
        """`65115778_怪物技能.rb:2075`：样本 $supskill 为空。"""
        if self.state.supskill:
            raise NotImplementedError("精气光环 support_skill2 未复刻：65115778:2075")

    # ------------------------------------------------------------------ 取数

    def have_skill(self, q: int, sid: int) -> bool:
        """`5552905_战斗流程定义.rb:2148`：`@eskill[q][sid] != nil`。"""
        if self.epassbreak[q] > 0:
            return False
        return sid in self.eskill[q]

    def got_p(self, val: int) -> bool:
        """`5552905_战斗流程定义.rb:2341`：`element_ranks[val] == 1`。"""
        table = attr_of(self.state.enemy_data(self.enemyid), "element_ranks")
        if not hasattr(table, "data"):
            return False
        try:
            return table[val] == 1
        except IndexError:
            return False

    def got_p_val(self, eid: int, val: int) -> bool:
        """`5552905_战斗流程定义.rb:2344`：`$enemies_skills[id].include?(val)`。"""
        skills = self.state.enemy_skills
        return 0 <= eid < len(skills) and val in skills[eid]

    # ------------------------------------------------------------- 战斗循环

    def cal_enemy(self) -> None:
        """`5552905_战斗流程定义.rb:58` 的 `cal_enemy`（M2 子集）。"""
        self.battle_init()
        if not self.battlesw:
            return
        guard = 0
        while (
            self.mturn < len(self.mfight) or not self.eall_fin()
            or len(self.mdebuff) + self.ealldebuff() > 0
            or self.mcanattack + self.mcanspell + self.eallcan() > 0
        ) and self.ealive():
            guard += 1
            if guard > 10000:
                raise RuntimeError("cal_enemy 循环没有收敛（>10000 回合）")
            if self.myactive():
                self.matked = False
                if self.mturn == 0 and self.first_sign:
                    self.player_first_active()
                if self.mcanspell == 0:
                    result = self.my_skill() if self.mturn < len(self.mfight) else None
                    if not _truthy(result):
                        self.mturn -= 1
                else:
                    if self.mcanspell > 0:
                        self.mcanspell -= 1
                    if self.mcanspell == -1:
                        if len(self.mdebuff) + self.ealldebuff() == 0 and self.eall_fin():
                            self.mturn = len(self.mfight)
                    self.mturn -= 1
                self.checktarget()
                if self.mcanattack == 0 and self.ehp[self.rtarget] > 0 \
                        and self._est(308) is None:
                    self.matked = True
                    if self.mturnr == 0:
                        if not (self.firstmiss[self.rtarget] >= 1
                                and self.emisszero[self.rtarget] < 1
                                and self._est(209) is None):
                            attackcount = 1
                            if any(self.mequip_has(x) for x in (224, 225, 208)):
                                if self.emiss[self.rtarget] > 0:
                                    attackcount += 1
                            if any(self.mequip_has(x) for x in (79, 221)):
                                if self.emiss[self.rtarget] > 0:
                                    attackcount += 2
                            while attackcount > 0:
                                attackcount -= 1
                                self._add_edamage(self.counterskill(self.rtarget))
                                self.ehp[self.rtarget] += self.lsvar[self.rtarget]
                                dam = min(
                                    self.mrealdam(
                                        self.rtarget,
                                        self.mturn_damage(self.rtarget)
                                        - self.mtd_extra(self.rtarget)),
                                    self.ehp[self.rtarget])
                                self.ehp[self.rtarget] -= dam
                                if self.mvampire > 0:
                                    self.edamage -= self.mrecover2(self.mvampire * dam)
                                if self.mequip_has(180) or self.mequip_has(201):
                                    raise NotImplementedError(
                                        "生命偷盗未复刻：5552905:101-105")
                                self.ehp[self.rtarget] -= self.mrealdam(
                                    self.rtarget, self.mtd_extra(self.rtarget))
                            for eid in (79, 221, 156, 189, 200):
                                if self.mequip_has(eid):
                                    raise NotImplementedError(
                                        "装备 %d 的普攻附加未复刻：5552905:108-139" % eid)
                    else:
                        self._add_edamage(self.counterskill(self.rtarget))
                        self.ehp[self.rtarget] += self.lsvar[self.rtarget]
                        dam = min(
                            self.mrealdam(
                                self.rtarget,
                                self.mturn_damage(self.rtarget)
                                - self.mtd_extra(self.rtarget)),
                            self.ehp[self.rtarget])
                        self.ehp[self.rtarget] -= dam
                        if self.mvampire > 0:
                            self.edamage -= self.mrecover2(self.mvampire * dam)
                        if self.mequip_has(180) or self.mequip_has(201):
                            raise NotImplementedError("生命偷盗未复刻：5552905:147-150")
                        self.ehp[self.rtarget] -= self.mrealdam(
                            self.rtarget, self.mtd_extra(self.rtarget))
                    if self.mequip_has(85) or self.mequip_has(182):
                        raise NotImplementedError(
                            "漩涡闪电链/超凡缚灵锁未复刻：5552905:154-182")
                    self.ehp[self.rtarget] -= self.mturn_damageyuri(self.rtarget)
                else:
                    if self.mcanattack > 0:
                        self.mcanattack -= 1
                    if self.mdizzy > 0:
                        self.mdizzy -= 1
                    self.ehp[self.rtarget] -= self.mturn_damageyuri(self.rtarget)
                if (self.summon0 is not None or self.summon1 is not None
                        or self.summon2 is not None or self.summon3 is not None):
                    raise NotImplementedError("召唤物回合伤害未复刻：5552905:191-193")
                if len(self.mdebuff) > 0:
                    self.mcleardebuff()
                self.edamage -= self.mrecover(self.mhpre)
                self.spcost -= self.manareply(self.mmanare)
            self.checktarget()

            q = len(self.elist) - 1
            while q >= 0:
                self.eatked = False
                if self.ehp[q] > 0 or self._est(312) is True:
                    if self.eskill[q].get(221) is not None:
                        raise NotImplementedError("抗性皮肤未复刻：5552905:205-215")
                    self.ehp[q] -= self.mrealdam(q, self.enemy_selfdamage(q))
                    if self.have_skill(q, 245):
                        raise NotImplementedError("心控自杀未复刻：5552905:218-226")
                    if self.ehp[q] > 0 or self._est(312) is True:
                        if self.ecanspell[q] == 0 or self.eskill_cant_stop(q):
                            if self.eturn[q] < len(self.efight[q]):
                                self.enemy_skill(q)
                        else:
                            if self.ecanspell[q] > 0:
                                self.ecanspell[q] -= 1
                            if self.ecanspell[q] == -1:
                                if (len(self.mdebuff) + self.ealldebuff() == 0
                                        and self.mturn >= len(self.mfight)):
                                    self.eturn[q] = len(self.efight[q])
                            self.eturn[q] -= 1
                        if self.ehp[q] > 0 or self._est(312) is True:
                            if self._est(104) is not None:
                                raise NotImplementedError("狂战士之血未复刻：5552905:240-242")
                            if self.ecanattack[q] == 0:
                                self.first_attack_debuff(q)
                                if not (self.summon0 is not None or self.summon1 is not None
                                        or self.summon2 is not None or self.summon3 is not None):
                                    a = self.player_counter_skill(q)
                                    if self._v226(45) >= 1:
                                        raise NotImplementedError(
                                            "荆棘迷宫未复刻：5552905:247-255")
                                    if not self.have_skill(q, 245):
                                        self.ehp[q] -= self.mrealdam(q, a)
                                if self.eturnr[q] == 0:
                                    if self.summon0 is not None or self.summon1 is not None \
                                            or self.summon2 is not None or self.summon3 is not None:
                                        raise NotImplementedError(
                                            "召唤物暴击未复刻：5552905:259-262")
                                    a = self.eturn_damage(q, True)
                                    a2 = self.eturn_damageyuri(q)
                                else:
                                    if self.summon0 is not None or self.summon1 is not None \
                                            or self.summon2 is not None or self.summon3 is not None:
                                        raise NotImplementedError(
                                            "召唤物伤害未复刻：5552905:269-272")
                                    a = self.eturn_damage(q)
                                    a2 = self.eturn_damageyuri(q)
                            if self.got_p_val(self.elist[q], 143):
                                self._est_set(143, self.ehp[q])
                            if self.ecanattack[q] == 0:
                                self.eatked = True
                                mofang2 = self.mofang
                                evamd = a - self.enormal_attack(q) - self.eturn_damage2(q)
                                if self._est(333):
                                    evamd = 0
                                elif mofang2 >= evamd and evamd > 0:
                                    mofang2 -= evamd
                                    evamd = 0
                                elif evamd > 0:
                                    evamd -= mofang2
                                    mofang2 = 0
                                if self._est(301) is None:
                                    self.ehp[q] += self.erecover(q, evamd * self.evampire[q])
                                if self.have_skill(q, 37):
                                    raise NotImplementedError("盛宴未复刻：5552905:298-320")
                                a = self.summon_injured(a)
                                self._add_edamage(a)
                                if self.have_ally_for_skill():
                                    raise NotImplementedError("心控挡刀未复刻：5552905:323-334")
                                for sid in (78, 154, 141, 217):
                                    if self.have_skill(q, sid):
                                        raise NotImplementedError(
                                            "怪物技能 %d 未复刻：5552905:335-417" % sid)
                            else:
                                tdam = self.summon_injured(self.eturn_damage2(q))
                                self._add_edamage(tdam)
                                if self.ecanattack[q] > 0:
                                    self.ecanattack[q] -= 1
                                if self.edizzy[q] > 0:
                                    self.edizzy[q] -= 1
                            self.check_sumalive()
                            for key, label in ((102, "治愈图腾"), (309, "固定回血"),
                                               (256, "再装填"), (287, "生命献祭"),
                                               (315, "自然之助")):
                                if self._est(key) is not None:
                                    raise NotImplementedError(
                                        "%s未复刻：5552905:426-460" % label)
                            if self.epassbreak[q] > 0:
                                self.epassbreak[q] -= 1
                                if self.epassbreak[q] == 0:
                                    for j in self.epassskill[q]:
                                        self.enemy_gain_pass(q, j)
                    if self._est(104) is not None:
                        raise NotImplementedError("狂战士之血还原未复刻：5552905:473-475")
                    if self.edamage >= self.mhp:
                        if self.actor.check_buff(7) and self.mturn >= 0:
                            raise NotImplementedError("影刃破隐未复刻：5552905:476-497")
                    if self.ehp[q] <= 0 and not self.edead[q]:
                        self.enemy_dead(q)
                    if self.edebuff[q] and (self.ehp[q] > 0 or self._est(312) is True):
                        self.ecleardebuff(q)
                    if self.ehp[q] <= 0 and not self.edead[q]:
                        self.enemy_dead(q)
                self.eturn[q] += 1
                self.eturnr[q] += 1
                q -= 1
            self.checktarget()
            self.mturn += 1
            self.mturnr += 1
            self.turncount += 1

        self.animation = list(dict.fromkeys(self.animation))
        if not self.ealive():
            self.nowin = 0
            self.edamage = int(self.edamage)
            self.battle_end()
            return
        self._post_loop()

    # ------------------------------------------------- 主循环之后的「对 A」阶段

    def _post_loop(self) -> None:
        """`5552905:521-764`：主循环里没死完的怪物，进入互相平 A 阶段。

        样本 227（481 回合）走的就是这里：主循环只打了 4 回合（等
        522/1 的 buff 到期），剩下 476 下在一次 `while ealive?` 里结算。
        """
        n = len(self.elist)
        for q in range(n):
            if self.ehp[q] > 0:
                self.first_attack_debuff(q)
        self.etd = [0] * n
        self.etdc = [0] * n
        for q in range(n):
            if self.ehp[q] > 0:
                if self.ecanattack[q] != 0:
                    self.etd[q] = self.eturn_damage2(q)
                else:
                    self.etd[q] = self.eturn_damage(q)
                self.etdc[q] = self.counterskill(q)
        self.eatimes = [0] * n
        self.eatimes2 = [0] * n
        self.eatimesyuri = [0] * n
        self.eatimesyuri2 = [0] * n
        self.eathudun = [0] * n
        self.getd = [0] * n
        self.esd = [0] * n
        self.pcs = [0] * n
        self.mtd = [0] * n
        self.mtd2 = [0] * n
        self.speical_init()
        for q in range(n - 1, -1, -1):
            if self.ehp[q] <= 0:
                continue
            self.esd[q] = self.enemy_selfdamage(q)
            self.pcs[q] = self.player_counter_skill(q)
            self.getd[q] = self.after_battle(q)
            ftd = self.mturn_damage(q) + self.esd[q] + self.pcs[q]
            self.mtd[q] = ftd + self.getd[q]
            ftd2 = ftd + self.mturn_damageyuri(q)
            self.mtd2[q] = ftd2 + self.getd[q]
            if self.have_skill(q, 104):
                raise NotImplementedError("狂战士之血对 A 未复刻：5552905:561-568")
            if self.haveally:
                raise NotImplementedError("心控对 A 未复刻：5552905:569-608")
            limit = self.ehp[q] + self.ehudun[q]
            if ftd > limit:
                self.eatimes[q] = 0
            elif self.mtd[q] > 0 and self.mturn_combo_ok(q) > 0:
                self.eatimes[q] = int((limit - ftd) / self.mtd[q]) + 1
                if (self.eatimes[q] - 1) * self.mtd[q] + ftd >= limit:
                    self.eatimes[q] -= 1
                if self.eatimes[q] < 0:
                    self.eatimes[q] = 0
            elif self.have_skill(q, 245):
                self.edamage = 0
            else:
                self.edamage = 9999999999999
                self.nowin = 1
                self.battle_end()
                return
            if self.ehudun[q] > 0:
                raise NotImplementedError("护盾补偿对 A 未复刻：5552905:624-626")
            if self.pcs[q] + self.esd[q] > 0:
                total = self.pcs[q] + self.esd[q]
                self.eatimes2[q] = int((self.ehp[q] + self.ehudun[q]) / total)
                if self.eatimes2[q] * total >= self.ehp[q] + self.ehudun[q]:
                    self.eatimes2[q] -= 1
                if self.eatimes2[q] < 0:
                    self.eatimes2[q] = 0
            else:
                self.eatimes2[q] = -1

        while self.ealive():
            self.checktarget()
            rt = self.rtarget
            if self.have_skill(rt, 245):
                raise NotImplementedError("心控对 A 目标未复刻：5552905:639-648")
            self.edamage -= self.mrecover(self.mhpre)
            self.spcost -= self.manareply(self.mmanare)
            val = self.etdc[rt] + (self.etd[rt] + self.etdc[rt]) * self.eatimes[rt]
            self._add_edamage(val)
            self.edamage -= self.mrecover(self.mhpre) * self.eatimes[rt]
            self.spcost -= self.manareply(self.mmanare) * self.eatimes[rt]
            if self.mvampire > 0:
                raise NotImplementedError("对 A 吸血未复刻：5552905:655-656")
            if self.ehudun[rt] > 0:
                raise NotImplementedError("对 A 护盾吸血未复刻：5552905:657-659")
            if self.mequip_has(180) or self.mequip_has(201):
                raise NotImplementedError("对 A 生命偷盗未复刻：5552905:660-666")
            if self._v226(45) >= 1:
                raise NotImplementedError("对 A 荆棘迷宫未复刻：5552905:667-682")
            self.normal_battle_eattack(rt, self.eatimes[rt])
            self.turncount += 1 + self.eatimes[rt]
            if self.edamage >= self.mhp:
                if self.actor.check_buff(7) and self.mturn >= 0:
                    raise NotImplementedError("对 A 影刃破隐未复刻：5552905:685-708")
            self.ehp[rt] = 0
            saver = rt
            self.speical_init()
            for q in range(n):
                if self.ehp[q] > 0 and q != rt:
                    raise NotImplementedError("多怪对 A 未复刻：5552905:712-754")
            self.enemy_dead(saver)
        self.nowin = 0
        if self.soulcost > self._var(197):
            self._add_edamage(self.mmaxhp * 3)
        self.edamage = int(self.edamage)
        self.battle_end()

    def speical_init(self) -> None:
        """`5552905:2157`。"""
        self.lighthammer = 0

    def after_battle(self, q: int) -> float:
        """`5552905:1161`：对 A 前的吸血/回血修正。样本没有吸血。"""
        d = 0
        if self.evampire[q] > 0 and not self.have_skill(q, 104):
            raise NotImplementedError("after_battle 吸血未复刻：5552905:1165-1177")
        self.counterskill(q)
        d -= self.lsvar[q]
        if self.have_skill(q, 37):
            raise NotImplementedError("after_battle 盛宴未复刻：5552905:1180-1202")
        if self.have_skill(q, 141):
            raise NotImplementedError("after_battle 吸魂未复刻：5552905:1203-1216")
        for key in (102, 309, 256, 287, 315):
            if self._est(key) is not None:
                raise NotImplementedError("after_battle 回血未复刻：5552905:1217-1235")
        return d

    def normal_battle_eattack(self, q: int, turns: int) -> None:
        """`5552905:1239`：对 A 阶段怪物攻击的附加法球。样本技能表没有。"""
        if self.ecanattack[q] != 0:
            return
        for sid in (78, 154, 141, 217):
            if self.have_skill(q, sid):
                raise NotImplementedError(
                    "对 A 法球技能 %d 未复刻：5552905:1241-1299" % sid)


    # ---------------------------------------------------------- 循环子方法

    def have_ally_for_skill(self) -> bool:
        return any(self.have_skill(q, 245) for q in range(len(self.elist)))

    def myactive(self) -> bool:
        return self.mturn >= 0

    def my_skill(self, first: int = 1) -> Any:
        """`75381327_主角技能.rb:33`：样本 @mfight[0]==0，直接走到 `return true`。"""
        if self.mfight[self.mturn] > 0:
            raise NotImplementedError("玩家主动技能未复刻：75381327:34-1847")
        return True

    def player_first_active(self) -> None:
        """`37263335_技能效果处理.rb:1100`：第一回合的装备触发。

        只实现了 150（妖精长枪）和 21（相位鞋）。`FIRST_ACTIVE_EQUIPS` 里
        其余装备任何一个出现在 mequip 里都会带行号报错——Ruby 在这些分支里
        会改 `@ea/@ed/@ehp/@ecombo/@mdebuff/...`，静默跳过会算出错值。
        """
        self.first_sign = False
        for eid, lines in FIRST_ACTIVE_EQUIPS.items():
            if eid in FIRST_ACTIVE_IMPLEMENTED:
                continue
            if self.mequip_has(eid):
                raise NotImplementedError(
                    "装备 %d 的第一回合效果未复刻：37263335:%s" % (eid, lines))
        if self._var(226) != 0:
            raise NotImplementedError(
                "第一回合天赋（var226）未复刻：37263335:1345-1398")
        if self.mequip_has(150):            # 37263335:1102-1114 妖精长枪
            self.mhitrate += 0.6
            if self.mequip_has(137) or self.mequip_has(115):
                self.oldeshield[self.rtarget] -= 6
                self.oldeshieldcomp[self.rtarget] += 6
            else:
                self.oldeshield[self.rtarget] -= 5
                self.oldeshieldcomp[self.rtarget] += 5
            dem = (1 - (1 - self.emiss[self.rtarget]) * 0.75) / self.emiss[self.rtarget]
            self.emiss[self.rtarget] *= dem
            self.mdebuff.append([4, 522, dem, self.rtarget, True])
            self.eshield[self.rtarget] = self.actor.rshield(self.oldeshield[self.rtarget])
        elif self.mequip_has(139):          # 37263335:1115-1118 魔童之爪（与 150 互斥）
            self.mdebuff.append([3, 521, 24, 0, True])
            self.mhitrate += 0.6
        if self.mequip_has(42) and self._var_elem(181, 42) == -1:  # 37263335:1181-1193 勇气勋章
            self.mdebuff.append([5 + 1, 3, 24, self.rtarget, True])
            self.oldmshield -= 5
            self.mshield = self.actor.rshield(self.oldmshield)
            if self.mequip_has(137) or self.mequip_has(115):
                self.oldeshield[self.rtarget] -= 6
                self.oldeshieldcomp[self.rtarget] += 6
            else:
                self.oldeshield[self.rtarget] -= 5
                self.oldeshieldcomp[self.rtarget] += 5
            self.eshield[self.rtarget] = self.actor.rshield(self.oldeshield[self.rtarget])
        if self.mequip_has(21):
            self.mdebuff.append([3 + 1, 1, 24, 0, True])
            self.mmiss *= 0.76

    def first_attack_debuff(self, i: int) -> None:
        """`65115778_怪物技能.rb:1916`：样本技能 72/6/75 都不在里面的列表。"""
        if self.epassbreak[i] > 0:
            return
        for sid in (1, 29, 31, 113, 193, 70, 119, 267, 268, 276, 310):
            if self.have_skill(i, sid):
                raise NotImplementedError(
                    "首发法球技能 %d 未复刻：65115778:1916-2074" % sid)

    def enemy_skill(self, q: int, first: int = 0) -> None:
        """`65115778_怪物技能.rb:3`：只复刻了 `when 77` 与「无技能(0)」。"""
        if self._est_q(356, q) is not None:  # Ruby: @estatus[356]!=nil && [q]!=nil
            raise NotImplementedError("沉默（estatus356[q]）未复刻：65115778:4")
        skilldmg = 0.0
        sid = self.efight[q][self.eturn[q]]
        if sid > 0 and first == 0:
            for passive in (23, 63, 117, 298):
                if self.have_skill(q, passive):
                    raise NotImplementedError(
                        "怪物技能前置 %d 未复刻：65115778:7-43" % passive)
        if sid == 77:
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:
                self._est_set(233, None)
            else:
                self.mdebuff.append([
                    int(a[0]), 77, self.efightvalue[q][self.eturn[q]], q])
                tail = int(a[1]) if len(a) > 1 and a[1] != "" else 0
                self.afterevent.append([3, tail])
        elif sid == 0:
            pass
        else:
            raise NotImplementedError(
                "怪物主动技能 %d 未复刻：65115778:46-1734" % sid)
        if self._v226(30) is not None:
            if self._v226(21) > 0:
                skilldmg *= 1 - self._v226(30) * 0.05
        if self._est(333):
            skilldmg = 0
        elif self.mofang >= skilldmg and skilldmg > 0:
            self.mofang -= skilldmg
            skilldmg = 0
        elif skilldmg > 0:
            skilldmg -= self.mofang
            self.mofang = 0
        if self.mequip_has(163):
            raise NotImplementedError("知识之书未复刻：65115778:1756-1758")
        if self.actor.check_buff(28):
            raise NotImplementedError("玩家 buff28 未复刻：65115778:1759-1765")
        self._add_edamage(float(skilldmg))

    def enemy_selfdamage(self, i: int) -> float:
        """`65115778_怪物技能.rb:3583`。"""
        if self.have_skill(i, 21):
            raise NotImplementedError("过载未复刻：65115778:3585-3587")
        for eid in (120, 31):
            if self.mequip_has(eid):
                raise NotImplementedError("装备 %d 的自损未复刻：65115778:3588-3606" % eid)
        if self.mequip_has(self._var(231)) and self._var(231) > 0:
            raise NotImplementedError("夜魔祭品自损未复刻：65115778:3607-3630")
        return 0

    def enemy_dead(self, q: int) -> None:
        """`65115778_怪物技能.rb:3633`。"""
        if self._est(312) is True:
            self.ehp[q] = 1
            return
        self.edead[q] = True
        if self.have_skill(q, 65):
            raise NotImplementedError("超新星未复刻：65115778:3639-3716")
        if self._est(210) is not None:
            raise NotImplementedError("回溯共鸣未复刻：65115778:3718-3745")
        if self.got_p(294):
            raise NotImplementedError("余烬（294）未复刻：65115778:3746-3748")

    def ecleardebuff(self, q: int) -> None:
        if self.edebuff[q]:
            raise NotImplementedError("怪物 debuff 结算未复刻：65115778:2618")

    def enemy_new_pass(self, q: int, sid: int) -> None:
        """`79368735_怪物非永久被动.rb:2`：登记 + 立刻生效。"""
        self.epassskill[q].append(sid)
        self.enemy_gain_pass(q, sid)

    def enemy_gain_pass(self, q: int, sid: int) -> None:
        """`79368735_怪物非永久被动.rb:6`：只实现了样本用到的 6 / 72。"""
        if sid == 6:  # 闪避
            value = float(self.eskill[q][6])
            self.emiss[q] *= 1 - value / 100
            return
        if sid == 31:  # 混沌一击
            a = str(self.eskill[q][31]).split("-")
            b = float(a[0]) / 100
            ratio = float(a[1])
            if self.mcthi == 0:
                self.ecrit[q] *= 1 + b * (ratio - 1)
                self.ecritvalue[q] *= ratio
            return
        if sid == 72:  # 剑舞
            a = str(self.eskill[q][72]).split("-")
            b = float(a[0]) / 100
            ratio = float(a[1])
            if ratio * self.ea[q] > self.md:
                save = self.ea[q]
                status = self.estatus.get(72)
                if status is None:
                    status = []
                    self.estatus[72] = status
                while len(status) <= q:
                    status.append(None)
                if status[q] is None:
                    status[q] = save
                self.ea[q] = (
                    self.md
                    + max(ratio * self.ea[q] - self.md, 0) * b
                    + max(self.ea[q] - self.md, 0) * (1 - b)
                )
                self.ejianwu[q] *= (save * ratio - self.md) / (self.ea[q] - self.md)
            return
        raise NotImplementedError(
            "恢复怪物被动 %d 未复刻：79368735:6-522" % sid)

    def ephysicaldam0(self, q: int, dam: float) -> float:
        """`5552905_战斗流程定义.rb:1479`：怪物打玩家本体的物理伤害。"""
        dam *= max(self.mshield * self.mphysicaldef * self.emakedamage[q], 0)
        if self._est(374) is not None:
            raise NotImplementedError("estatus374 未复刻：5552905:1481-1483")
        if self._est(398) is True and dam > 0:
            dam = min(dam, 0.01 * self.mmaxhp)
        return dam

    def counterskill(self, i: int) -> float:
        """`65115778_怪物技能.rb:1769`。样本 227 命中「反击」（75）。"""
        mofang4 = self.mofang
        while len(self.lsvar) <= i:
            self.lsvar.append(0)
        self.lsvar[i] = 0
        d = 0
        self._est_set(230, 2)
        for sid in (11, 139, 82, 83, 221, 290):
            if self.have_skill(i, sid):
                raise NotImplementedError(
                    "反击技能 %d 未复刻：65115778:1781-1846" % sid)
        if self.have_skill(i, 75):  # 反击
            if self.ecanattack[i] == 0:
                a = self.ephysicaldam0(
                    i, max(self.ea[i] - self.md, 0) * self.ecrit[i]
                ) * self.mturn_combo_ok(i)
                vama = a
                if self._est(333):
                    vama = 0
                elif mofang4 >= vama and vama > 0:
                    mofang4 -= vama
                    vama = 0
                elif vama > 0:
                    vama -= mofang4
                    mofang4 = 0
                self.lsvar[i] += vama * self.evampire[i]
                d += a
                d += self.enormal_attack(i, self.mturn_combo_ok(i))
                self.first_attack_debuff(i)
        if self.got_p_val(self.elist[i], 312):
            raise NotImplementedError("不可侵犯 Untouchable 未复刻：5552905:205-214")
        return d

    def player_counter_skill(self, q: int) -> float:
        """`75381327_主角技能.rb:1851`：样本没有 27/85/182 等。"""
        if self.have_skill(q, 66):
            return 0
        for sid in (27,):
            if sid in self.actor.skills:
                raise NotImplementedError("奋勇反击未复刻：75381327:1858-1868")
        if self._v226(45) >= 1:
            raise NotImplementedError("荆棘迷宫反击未复刻：75381327:1870-1875")
        for eid in (85, 182):
            if self.mequip_has(eid):
                raise NotImplementedError("闪电链/缚灵锁反击未复刻：75381327:1876-1893")
        return 0

    def summon_injured(self, dam: float) -> float:
        return dam

    def check_sumalive(self) -> None:
        return

    def mturn_damageyuri(self, i: int) -> float:
        """`5552905:1353`：`@haveally` 为 false 时是 0。"""
        if not self.haveally:
            return 0
        raise NotImplementedError("心控友军伤害未复刻：5552905:1353-1371")

    def mturn_combo_ok(self, i: int) -> float:
        mcombo = self.mcombo
        if self._est(87) is not None:
            raise NotImplementedError("攻速 debuff estatus87 未复刻：5552905:1375-1377")
        if self.mequip_has(84):
            mcombo = max(mcombo, 1)
        elif self.mequip_has(137):
            mcombo = max(mcombo, 2)
        elif self.mequip_has(115):
            mcombo = max(mcombo, 3)
        return mcombo

    def enemy_miss(self, q: int) -> float:
        atp = 1
        if self._est(376) == 1:
            atp = 0.05
        if self.emisszero[q] > 0 or self._est(209) is not None:
            return atp
        if self.emisszero[q] < 0:
            return 0
        if self.edizzy[q] != 0:
            if not self.have_skill(q, 259):
                return atp
            return atp * min(max(self.emiss[q], 0), 1)
        return atp * min(max(self.emiss[q], 0), 1)

    def player_miss(self, q: int) -> float:
        ehit = 1
        if self.mequip_has(215):
            ehit -= 0.2
        if self.actor.check_buff(21) and self.mequip_has(188):
            raise NotImplementedError("否决挂坠命中未复刻：5552905:1833-1836")
        if self.actor.check_buff(21) and self.mequip_has(194):
            raise NotImplementedError("超凡否决挂坠命中未复刻：5552905:1838-1840")
        if self._est(169) is not None:
            raise NotImplementedError("estatus169 命中未复刻：5552905:1841")
        if self.have_skill(q, 107):
            return ehit
        if self.mmisszero > 0 or self._est(308) is not None:
            return ehit
        if self.mmisszero < 0:
            return 0
        if self.mdizzy != 0:
            return ehit
        return ehit * self.mmiss

    def mrecover(self, value: float) -> int:
        """`5552905:1763`。样本：var192=0、mhprerate=1、无中毒/状态。"""
        value = value + self._var(192)
        if value > 0:
            value *= self.mhprerate
        if value > 0 and self._est(198) is not None:
            raise NotImplementedError("壮烈成仁未复刻：5552905:1766-1768")
        if value > 0 and self._est(322) is not None:
            value = 0
        if value > 0 and self._est(29):
            raise NotImplementedError("淬毒攻击未复刻：5552905:1772-1778")
        value -= self._var(192)
        value -= self.poison
        if value < 0 and self._v232():
            raise NotImplementedError("生命流失加成未复刻：5552905:1781-1790")
        if self._est(528) is not None:
            return 0
        return int(value)

    def mrecover2(self, value: float) -> float:
        if value > 0 and self._est(198) is not None:
            raise NotImplementedError("壮烈成仁未复刻：5552905:1875")
        return value

    def manareply(self, val: float) -> float:
        """`5552905:1749`。样本：var 状态为空，msprerate=1。"""
        val0 = val
        if val > 0 and self._est(156) is not None:
            raise NotImplementedError("禁魔光环未复刻：5552905:1752")
        if val > 0:
            if self._est(250) is not None:
                raise NotImplementedError("枯竭未复刻：5552905:1755")
            if self.actor.check_buff(16):
                raise NotImplementedError("结晶回蓝未复刻：5552905:1756")
        if val > 0:
            val *= self.msprerate
        return val

    def erecover(self, q: int, value: float) -> float:
        """`5552905:1794`。样本没有治疗削弱装备。"""
        if self._est(273) is not None:
            raise NotImplementedError("estatus273 未复刻：5552905:1795-1797")
        for eid in (161, 197, 213):
            if self.mequip_has(eid):
                raise NotImplementedError("装备 %d 的治疗削弱未复刻：5552905:1798-1806" % eid)
        if self._est(537) is not None:
            raise NotImplementedError("estatus537 未复刻：5552905:1807-1809")
        if value < 0:
            value = 0
        if self._est(48) is not None:
            raise NotImplementedError("estatus48 未复刻：5552905:1811")
        return value

    def mcleardebuff(self) -> None:
        """`37263335_技能效果处理.rb:2`。

        当前样本的 @mdebuff 出现 id 1（相位鞋）、521（魔童之爪）、522（妖精长枪）：
        这三在 mcleardebuff 的 case 里没有逐回合效果（521 是例外，见下），
        只在持续时间归零时调 `player_end_debuff`。id 77（恶念瞥视）的归零
        分支仍保留着（`player_end_debuff` 的 `when 77`），但修复 Table 偏移后
        227 的真实技能是 `[6,75]`，77 已经不在样本里，属于暂时走不到的死分支。
        其它 id 的逐回合/归零效果没复刻，命中会 raise。
        """
        skilldmg = 0.0
        for i in self.mdebuff:
            i[0] -= 1
            if i[0] >= 50 or i[0] < 0:
                raise NotImplementedError("mdebuff 时长越界：37263335:6-9（%r）" % (i,))
            if i[1] not in (1, 521, 522, 77):
                raise NotImplementedError(
                    "mdebuff 技能 %r 的逐回合效果未复刻：37263335:11-665" % (i[1],))
            if i[1] == 521 and i[0] == 0:         # 37263335:794-795 魔童之爪
                # 只有「到期」这一回合才扣 mhitrate。用 DSH_LOOP_TRACE 跑 Ruby 实测：
                # 前 3 回合 @mhitrate 一直是 1.6，第 4 回合（i[0] 归零）才变 1.0。
                self.mhitrate -= 0.6
            if i[0] == 0:
                self.player_end_debuff(i)
        if self.actor.get_buff_time(34) > 0:
            raise NotImplementedError("buff34 未复刻：37263335:666-668")
        if self._v226(30) is not None and self._v226(21) > 0:
            raise NotImplementedError("腾焰斗篷未复刻：37263335:669-671")
        if self._est(333):
            skilldmg = 0
        elif self.mofang >= skilldmg and skilldmg > 0:
            self.mofang -= skilldmg
            skilldmg = 0
        elif skilldmg > 0:
            skilldmg -= self.mofang
            self.mofang = 0
        if self.mequip_has(163):
            raise NotImplementedError("知识之书未复刻：37263335:687-689")
        if self.actor.check_buff(28):
            raise NotImplementedError("buff28 未复刻：37263335:690-696")
        self._add_edamage(float(skilldmg))
        self.mdebuff = [x for x in self.mdebuff if x[0] != 0]

    def player_end_debuff(self, i: list) -> None:
        """`37263335_技能效果处理.rb:706`：持续时间归零时的效果。"""
        sid = i[1]
        if sid == 1:      # 相位鞋
            self.mmiss /= 0.76
        elif sid == 521:  # 魔童之爪：Ruby 的 player_end_debuff 里没有 when 521，到期是 no-op
            pass
        elif sid == 522:  # 妖精长枪
            self.mhitrate -= 0.6
            a = i[3]
            epoxie_a = self.epoxie[a] if a < len(self.epoxie) else None
            if epoxie_a is not True:
                if self.mequip_has(137) or self.mequip_has(115):
                    self.oldeshield[a] += 6
                    self.oldeshieldcomp[a] -= 6
                else:
                    self.oldeshield[a] += 5
                    self.oldeshieldcomp[a] -= 5
                self.emiss[a] /= i[2]
                self.eshield[a] = self.actor.rshield(self.oldeshield[a])
        elif sid == 77:   # 恶念瞥视
            if self.ehp[i[3]] > 0:
                self.animation = list(dict.fromkeys(self.animation))
                self.nowin = 0
                self.edamage = int(self.edamage)
                self.afterevent.append([2])
                for j in range(len(self.elist)):
                    self.ehp[j] = 0
                    while len(self.emirror) <= j:
                        self.emirror.append(None)
                    self.emirror[j] = "100-100"
                if self.edamage < 0:
                    self.edamage = 0
                    self.mhpre = 0
        else:
            raise NotImplementedError(
                "player_end_debuff 技能 %r 未复刻：37263335:706-1410" % (sid,))

    def checktarget(self) -> None:
        """`5552905:2106`。"""
        while self.have_skill(self.rtarget, 245) and self.rtarget >= 1:
            self.rtarget -= 1
        while self.ehp[self.rtarget] <= 0 and self._est(312) is not True:
            if self.rtarget > 0:
                self.rtarget -= 1
            else:
                if self.ealive():
                    self.rtarget = len(self.elist) - 1
                else:
                    break
            self.target = self.elist[self.rtarget]

    def ealive(self) -> bool:
        for i in range(len(self.elist)):
            if self.ehp[i] > 0 or self._est(312) is True:
                return True
        return False

    def eall_fin(self) -> bool:
        for i in range(len(self.elist)):
            if self.eturn[i] < len(self.efight[i]) and self.ehp[i] > 0:
                return False
            if self.have_skill(i, 312) and self._est(312) is None and self.ehp[i] > 0:
                return False
        return True

    def ealldebuff(self) -> int:
        d = 0
        for i in range(len(self.elist)):
            if self.ehp[i] > 0:
                d += len(self.edebuff[i])
            if self._est(312) is True:
                d += 1
        return d

    def eallcan(self) -> int:
        d = 0
        for i in range(len(self.elist)):
            if self.ehp[i] > 0:
                d += max(self.ecanattack[i], 0) + max(self.ecanspell[i], 0) \
                    + max(self.epassbreak[i], 0)
        return d

    def eskill_cant_stop(self, q: int) -> bool:
        if self.ecanattack[q] != 0 or self.eturn[q] >= len(self.efight[q]):
            return False
        skill = self.state.skill(self.efight[q][self.eturn[q]])
        occasion = attr_of(skill, "occasion", None)
        return bool(self.efight[q][self.eturn[q]] > 0 and occasion == 0)

    def battle_end(self) -> None:
        self.turncount = max(1, self.turncount)
        if self._v232():
            raise NotImplementedError("battle_end 的 var232 保存未复刻：5552905:767-769")

    # ------------------------------------------------------- 伤害/恢复公式

    def mturn_damage(self, i: int) -> float:
        """`5552905:1303`。"""
        mcombo = self.mturn_combo_ok(i)
        d = max(
            max(self.ma - self.ed[i], 0) * self.enodamage[i] * self.mhitrate
            * self.mcrit * self.enemy_miss(i) * self.eshield[i]
            - self.edecdamage[i], 0) * mcombo
        d += self.mtd_extra(i)
        if self.have_skill(i, 66):
            raise NotImplementedError("最低伤害未复刻：5552905:1307-1314")
        return d

    def mtd_extra(self, i: int) -> float:
        """`5552905:1387`：玩家普攻法球。"""
        if self.have_skill(i, 66):
            return 0
        d = 0
        if self.mequip_has(43) and self.elevel[i] < 26:
            raise NotImplementedError("淬毒之珠未复刻：5552905:1392-1394")
        if self.mequip_has(150) and self.elevel[i] < 26:  # 妖精长枪
            d += self.emagicdam2(i, self.mhitrate * min(self.ma * 0.016, 1600))
        if self.mequip_has(31):
            raise NotImplementedError("暗影邪典法球未复刻：5552905:1398-1401")
        if self.mequip_has(170) or self.mequip_has(180):
            raise NotImplementedError("金箍棒/黯灭法球未复刻：5552905:1402-1404")
        if self.mequip_has(120):
            raise NotImplementedError("散魂剑法球未复刻：5552905:1405-1407")
        if self._var(231) > 0 and self._var(231) in self.mequip:
            raise NotImplementedError("夜魔祭品法球未复刻：5552905:1425-1442")
        d *= self.mturn_combo_ok(i)
        return d

    def mtd_steal(self, i: int) -> float:
        if self.have_skill(i, 66):
            return 0
        if self.mequip_has(180):
            raise NotImplementedError("黯灭偷取未复刻：5552905:1446-1455")
        return 0

    def mrealdam(self, q: int, dam: float) -> float:
        """`5552905:1727`：护盾抵消。样本 @ehudun=0。"""
        if self.ehudun[q] > 0:
            raise NotImplementedError("护盾 @ehudun 未复刻：5552905:1728-1736")
        return dam

    def emagicdam2(self, q: int, dam: float) -> float:
        """`5552905:1640`：玩家固定魔法伤害。"""
        if self.ebkb[q] > 0:
            return 0
        if self._est(108) is not None:
            raise NotImplementedError("火焰壁垒未复刻：5552905:1642-1648")
        if self.mequip_has(134) and attr_of(self.enemy_data(q), "dex", 0) >= 998:
            raise NotImplementedError("永恒之盘未复刻：5552905:1649-1651")
        if self.mequip_has(151) or self.mequip_has(166):
            raise NotImplementedError("蕙心兰质未复刻：5552905:1652-1654")
        if self.mequip_has(67) or self.mequip_has(126):
            raise NotImplementedError("统御/铁意头盔未复刻：5552905:1655-1659")
        if self._v226(34) >= 1:
            raise NotImplementedError("仿生之潮未复刻：5552905:1660-1664")
        enomagic = max(self.enomagic[q], 0)
        dam = max(dam * enomagic - self.edecmagic[q], 0)
        if self._switch(183):
            dam = min(dam, 100000)
        if self.have_skill(q, 390):
            raise NotImplementedError("魔法护盾未复刻：5552905:1674-1676")
        return dam

    def eturn_damage(self, q: int, crit: bool = False) -> float:
        """`5552905:773`：怪物对玩家的回合伤害。"""
        if not crit:
            d = max(
                max(self.ea[q] - self.md, 0) * self.mshield * self.mphysicaldef
                * self.emakedamage[q] * self.ecrit[q] * self.player_miss(q)
                - self.mdecdamage, 0) * self.ecombo[q]
        else:
            d = max(self.ea[q] - self.md, 0)
            if self.have_skill(q, 72):  # 剑舞
                d = d * self.ejianwu[q] - self.md
            d = max(
                d * self.ecritvalue[q] * self.mshield * self.mphysicaldef
                * self.emakedamage[q] * self.player_miss(q)
                - self.mdecdamage, 0) * self.ecombo[q]
        if self.eskill[q].get(206) is not None:
            raise NotImplementedError("恩赐解脱未复刻：5552905:782-784")
        if self._est(374) is not None:
            raise NotImplementedError("estatus374 未复刻：5552905:785-787")
        if self._est(398) is True and d > 0:
            d = min(d, 0.01 * self.mmaxhp)
        d += self.enormal_attack(q)
        d += self.eturn_damage2(q)
        return d

    def enormal_attack(self, q: int, combo: float | None = None) -> float:
        """`5552905:903`：怪物的普攻附带法球。样本技能表 72/6/75 都不命中。"""
        if combo is None:
            combo = self.ecombo[q]
        if self.have_skill(q, 104):
            raise NotImplementedError("狂战士之血未复刻：5552905:905-908")
        for sid in (2, 154, 26, 153, 364, 295, 29, 37, 96, 119, 175, 233, 276):
            if self.have_skill(q, sid):
                raise NotImplementedError(
                    "怪物法球技能 %d 未复刻：5552905:924-1057" % sid)
        if self._var(231) > 0:
            raise NotImplementedError("夜魔祭品法球未复刻：5552905:967-981")
        if self._est(350) is not None:
            raise NotImplementedError("赎罪未复刻：5552905:1058-1064")
        return 0

    def eturn_damage2(self, i: int) -> float:
        """`5552905:1112`：怪物每回合被动伤害。"""
        d = 0
        for sid in (17, 268):
            if self.have_skill(i, sid):
                raise NotImplementedError("回合被动技能 %d 未复刻：5552905:1115-1125" % sid)
        for key in (287, 305, 108):
            if self._est(key) is not None:
                raise NotImplementedError("estatus%d 回合伤害未复刻：5552905:1118-1137" % key)
        if self.got_p_val(self.elist[i], 118):
            raise NotImplementedError("飓风未复刻：5552905:1138-1158")
        return d

    def eturn_damageyuri(self, q: int) -> float:
        """`5552905:886`：心控相关，样本 @haveally=false。"""
        if not self.haveally:
            return 0
        raise NotImplementedError("eturn_damageyuri 未复刻：5552905:886-901")

    # ------------------------------------------------------------------ 取数

    def got_damage(self) -> int | float:
        """`5552905:2167`。"""
        val = 0
        if self.mequip_has(181) and not self.havedamage:
            raise NotImplementedError("恐鳌之心未复刻：5552905:2169-2170")
        elif self.mequip_has(158) and not self.havedamage:
            raise NotImplementedError("二阶恐鳌之戒未复刻：5552905:2171-2172")
        if self._v226(25) >= 1 and not self.actor.check_buff(4) and not self.mequip_has(75):
            val2 = max(self.edamage, -self.actor.maxhp // 20)
        else:
            val2 = max(self.edamage, -self.actor.maxhp // 10)
        val2 = val2 - val
        if [1] in self.afterevent:
            val2 = max(val2, 0)
        return val2

    def got_spcost(self) -> int:
        """`5552905:2188`：返回玩家的总回蓝。"""
        if self.nowin == 1:
            return 0
        val = 0.0
        if self._switch(183):
            if self.nowin == 0:
                val += max(90 - self.turncount * 10, 0) * self.msprerate
        val += self.actor.sprecover2 * self.msprerate
        if self._switch(274):
            val = 0
        self.spcost -= val
        if [1] in self.afterevent or [2] in self.afterevent:
            self.spcost = max(0, self.spcost)
        self.spcost = min(self.actor.sp, self.spcost)
        if self.spcost > 0:
            return math.ceil(self.spcost)
        if self._var(284) == 226 and not self._tuihua():
            return max(int(1.000001 * self.spcost), -(self.actor.maxsp // 5))
        elif self._v226(33) > 1 and not self.actor.check_buff(4):
            return max(
                int(1.000001 * self.spcost),
                -int((1 - 0.1 * self._v226(33)) * self.actor.maxsp / 10))
        return max(int(1.000001 * self.spcost), -(self.actor.maxsp // 10))

    def got_nowin(self) -> int:
        return self.nowin

    def got_ea(self) -> int:
        """`5552905:2229`。"""
        if self.enemyid in self.elist:
            return int(self.ea[0])
        return 0

    def got_ed(self) -> int:
        """`5552905:2270`。"""
        if self.enemyid in self.elist:
            return int(self.ed[0])
        return 0

    def have_damage(self) -> bool:
        return self.havedamage

    def attrs(self) -> dict:
        """静态属性快照，字段名与 `battle_ref.rb --attrs` 对齐。"""
        def first(seq: list) -> Any:
            return seq[0] if seq else None

        return {
            "eid": self.enemyid,
            "evid": self.eid,
            "ea": first(self.ea),
            "ed": first(self.ed),
            "emaxhp": first(self.emaxhp),
            "ehp": first(self.ehp),
            "emiss": first(self.emiss),
            "edex": None,  # Ruby 里 @edex 从未被赋值，永远是 nil
            "eshield": first(self.eshield),
            "enomagic": first(self.enomagic),
            "ecombo": first(self.ecombo),
            "espcomp": first(self.espcomp),
            "turncount": self.turncount,
            "elist": list(self.elist),
            "evlist": list(self.evlist),
            "kind": first(self.kind),
            "bkb": first(self.ebkb),
        }
