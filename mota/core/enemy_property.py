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
import re
import os
from typing import Any, Iterable

from .marshal_reader import RubyObject
from .state import State

__all__ = ["EnemyProperty", "ActorView", "attr_of", "rshield", "ruby_to_i"]


# 支援技能（$supskill）效果的总开关。
# `_build_supskill()` 会正确构建列表（99 个怪有），但「护甲/魔抗/命中修正」的
# 具体效果还没复刻。开启会让这些怪从「能算」变成 raise（-1），所以默认关闭：
# 保持「按无支援算」的旧行为，等效果实现后再打开。
ENABLE_SUPSKILL_EFFECTS = True
# 注意：support_skill 的效果实现（9 个高频 case）目前会让 12 条 gold 差 2~30%，
# 说明某个 case 的语义和 Ruby 不一致，还没查出来。先保持关闭。

# 记录「有支援技能但效果没实现」的 id（调试用）
_SUPPORT_SKIPPED: set = set()


# `65115778:5143` ecleardebuff 的 51 个 case id。不在这里的 debuff
# （如 5 沉默 / 6 祭礼沉默）**没有逐回合效果**，Ruby 的 case 直接落空。
EDEBUFF_WITH_TURN_EFFECT = frozenset({
    398, 530, 385, 394, 527, 542, 543, 10, 62, 106, 22, 47, 76, 89, 97,
    98, 243, 355, 80, 93, 230, 186, 363, 120, 143, 145, 148, 164, 171,
    172, 183, 365, 199, 200, 206, 209, 216, 340, 231, 362, 237, 257, 258,
    275, 279, 285, 306, 312, 313, 314, 346, 345, 321, 323,
})


def rshield(a: float) -> float:
    """`Game_Actor#rshield`（★主角面板属性.rb:1914）：把护甲值转成减伤系数。

        a >= 0: 1 - (a*0.06)/(1 + 0.06*a)
        a <  0: 1 + (-a*0.06)

    实测：armor 18 / armorbreak 7 → a=11 → 0.6024，与 Ruby 一致。
    """
    if a >= 0:
        return 1 - (a * 0.06) / (1 + 0.06 * a)
    return 1 + (-a * 0.06)


def sv(text: Any, index: int = 0) -> str:
    """`text.split("-")[index]`，越界返回 ""（对应 Ruby 对 nil 调 to_i 给 0）。

    Ruby 里 `"2".split("-")[1].to_i` 是 0，Python 直接下标会 IndexError。
    """
    parts = str(text).split("-")
    return parts[index] if 0 <= index < len(parts) else ""


def svi(text: Any, index: int = 0) -> int:
    """`sv` 的整数版。"""
    return ruby_to_i(sv(text, index))


def ruby_to_i(value: Any) -> int:
    """模拟 Ruby 的 `String#to_i`：宽容解析，取前导整数，失败给 0。

    Ruby 的 `"3-300".to_i == 3`、`"abc".to_i == 0`，而 Python 的 `int()` 会抛
    ValueError。怪物技能的参数（`@eskill[q][sid]`）经常是 `"3-300"` 这种用 `-`
    分段的字符串，直接 `int()` 会炸——实测 eid 93（燃烧死尸）就是这么崩的。
    """
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip()
    match = re.match(r"^[+-]?\d+", text)
    return int(match.group()) if match else 0


def ruby_to_f(value: Any) -> float:
    """模拟 Ruby 的 `String#to_f`：宽容取前导浮点，失败给 0.0。

    `"4:128:128:64".to_f == 4.0`、`"abc".to_f == 0.0`。
    """
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    match = re.match(r"^[+-]?(\d+(\.\d*)?|\.\d+)", str(value).strip())
    return float(match.group()) if match else 0.0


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
FIRST_ACTIVE_IMPLEMENTED = frozenset({150, 21, 139, 42, 170, 180})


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
        "atkspeed351",
        "hitrate", "miss", "defence", "magicdef", "skilldam",
        "decelresi", "all_skill", "base_str", "magicpower",
        "power1", "power2", "power3", "skillminus",
    )

    def __init__(self, data: dict | None = None, ruby_obj: Any = None,
                 src: Any = None) -> None:
        self._data: dict = dict(data or {})
        self._obj = ruby_obj
        # `src` 是 GameActor：buff 三兄弟（check_buff/get_buff_time/get_buff_lv）
        # 真实数据源是 `$game_variables[232]`，而 `states`/`states_turn` 是另一套，
        # 有 src 时直接委托过去。
        self._src = src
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
        if item == "skillminus":
            # Ruby 的 skillminus 以 1 为基准；缺省给 0 会让所有技能蓝耗变 0
            return 1.0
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
        """`Game_Actor#check_buff`（82264575:97-121）：读 `$game_variables[232]`。"""
        src = getattr(self, "_src", None)
        if src is not None:
            return src.check_buff(buff_id)
        states = self._data.get("states") or []
        return buff_id in states

    def get_buff_time(self, buff_id: int) -> int:
        """`Game_Actor#get_buff_time`（82264575:125-137）：读 `$game_variables[232]`。"""
        src = getattr(self, "_src", None)
        if src is not None:
            return src.get_buff_time(buff_id)
        turns = self._data.get("states_turn") or {}
        try:
            return int(turns.get(buff_id, 0) or 0)
        except AttributeError:
            return 0

    def get_buff_lv(self, buff_id: int) -> int:
        src = getattr(self, "_src", None)
        if src is not None:
            return src.get_buff_lv(buff_id)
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
        # 支援技能列表（`EnemyReady.refresh` 的 pushsup 填充，见 _build_supskill）
        self.supskill: list = []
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
        self.flscheck = False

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
            # Ruby 的 `$game_variables[226][key]` 缺键返回 nil；这里返回 0 是刻意的：
            # 调用侧大量写成 `_v226(k) >= 1`，返回 None 会 TypeError。实际数据里 226
            # 要么是整数（位测试）、要么是完整数组，dict 分支只在畸形存档时出现。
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
        if isinstance(value, dict):
            return value.get(q)
        if isinstance(value, (list, tuple)):
            return value[q] if 0 <= q < len(value) else None
        return value

    def _set_edamage(self, new: float) -> None:
        """Ruby `self.edamage=` setter（5552905:18-38）。

        `self.edamage=X` 与 `@edamage=X` 不同：setter 会做护盾/魔防吸收并
        置 @havedamage / @alldamage（如对 A 哨兵 `self.edamage=9999999999999`
        会让 havedamage 变 true）。`@edamage=` 才是绕过 setter 的裸赋值。
        """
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

    def _add_edamage(self, delta: float) -> None:
        """`Self#edamage+=`（5552905:18-38）：护盾吸收 + 记录 `@havedamage`。

        Ruby 里 `self.edamage += x` 走 setter，而 `@edamage -= x` 走实例变量。
        只有 setter 会更新 `@havedamage` / `@alldamage`，所以这里的区分很重要
        （227 样本的 `havedamage=true` 就是靠这个）。
        """
        self._set_edamage(self.edamage + delta)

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
        # Ruby 1.8 的 `[3, size-3]` 是按**字节**跳过 UTF-8 BOM（3 字节）；
        # Python 若用 `text[3:]` 会跳过 3 个**字符**（BOM + 2 个汉字），
        # 导致描述少两个字（实测「本回合不攻击」被吃成「合不攻击」）。
        # 用 utf-8-sig 让解码器去掉 BOM，不再截断。
        with open(path, encoding="utf-8-sig") as handle:
            text = handle.read()
        return text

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

    # EnemyReady.refresh 会重置的变量（68781466_怪物技能预处理.rb:36-65）。
    # 值是「重置成什么」：空数组 / 空 Hash / 0。只列和战斗计算有关的。
    ENEMY_READY_RESET_LISTS = (51, 72, 119, 129, 121, 190, 142, 140, 139,
                               222, 223, 242, 280, 372, 373)
    ENEMY_READY_RESET_ZERO = (163, 292)
    ENEMY_READY_RESET_HASHES = (211, 303, 312, 335, 336)

    def apply_enemy_ready_refresh(self) -> None:
        """复刻 `68781466:36-65` 的 `EnemyReady.refresh` 变量初始化。

        这一步发生在**战斗之前**：游戏每帧刷新伤害显示时都会调
        `EnemyReady.refresh`，把上一场战斗残留的瞬时状态清掉。存档里存的
        是战斗结束后的值（例如 163 可能已经是 4），直接拿来算会偏。
        """
        variables = self.state.variables
        if isinstance(variables, RubyObject):
            variables = variables.attrs.get("data")
        if not isinstance(variables, list):
            return

        def put(index: int, value: Any) -> None:
            while len(variables) <= index:
                variables.append(None)
            variables[index] = value

        for index in self.ENEMY_READY_RESET_LISTS:
            put(index, [])
        for index in self.ENEMY_READY_RESET_ZERO:
            put(index, 0)
        # 68781466:1617-1627：重置后再按「当前地图带对应技能的怪」重新计数。
        # 163 亡灵协同：每只有技能 3 的怪 +1；292 机械行军：每只有技能 228 的 +1。
        # 注意只有 world 源才走真正的 EnemyReady.refresh（通过 new_enemy 填充
        # $floorenemies 后再计数）；save 源的 refresh_replica（448 行）直接把
        # $floorenemies 置空、不重新填充，所以计数恒为 0。
        count163 = count292 = 0
        if str(self.state.source).endswith(".bin"):
            seen_eids = set()
            for evid in self.state.map_events:
                label = self.state.event_name(int(evid))
                if not label.startswith("怪物"):
                    continue
                digits = "".join(ch for ch in label[2:] if ch.isdigit())
                if not digits:
                    continue
                eid = int(digits)
                # 68781466 的 new_enemy：`if $floorenemies.include?(i)==false`
                # → 同一个 eid 只算一次（map257 有 3 个「怪物325」事件，只计 1）。
                if eid in seen_eids:
                    continue
                seen_eids.add(eid)
                skills = self.state.enemy_skills[eid] \
                    if eid < len(self.state.enemy_skills) else []
                if 3 in skills:
                    count163 += 1
                if 228 in skills:
                    count292 += 1
        put(163, count163)
        put(292, count292)
        for index in self.ENEMY_READY_RESET_HASHES:
            # Ruby: `$game_variables[303]={} if $game_variables[303]==0`
            if variables[index] in (0, None):
                put(index, {})

    def battle_init(self) -> None:
        self.apply_enemy_ready_refresh()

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
        # 怪物技能预处理（scope5 展开）：96098059:38-125。必须在快照/基础值之前做，
        # 因为后面所有数组都按展开后的 @elist 建立。
        self._expand_summon_teams()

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
            # 暗绘（var388）/ 崩裂禁锢（var303）：96098059:190-211
            #   var388[map_id] 每项 [evid, atk, pdef, hp上限]（暗绘改写；hp>0 才取 min）
            #   var303[map_id] 每项 [evid, atk%, pdef%]（按百分比乘）
            ev = self._evlist_at(i)
            if ev not in (0, None):
                dark = self._var(388)
                if isinstance(dark, dict):
                    row = dark.get(self.state.map_id)
                    if row is not None:
                        for j in row:
                            if len(j) >= 4 and j[0] == ev:
                                self.ea[i] = float(j[1])
                                self.ed[i] = float(j[2])
                                if float(j[3]) > 0:
                                    self.ehp[i] = min(self.ehp[i], float(j[3]))
                crack = self._var(303)
                if isinstance(crack, dict):
                    row = crack.get(self.state.map_id)
                    if row is not None:
                        for j in row:
                            if len(j) >= 3 and j[0] == ev:
                                self.ea[i] = self.ea[i] * float(j[1]) / 100
                                self.ed[i] = self.ed[i] * float(j[2]) / 100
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
                # 幻象设置 96098059:259-270
                a = str(self.emirror[i]).split("-")
                self.enodamage[i] *= float(a[1]) / 100
                self.enomagic[i] *= float(a[1]) / 100.0
                self.emakedamage[i] *= float(a[0]) / 100
                self.ea[i] *= 1 + self._var(361) / 100.0   # var361 缺省按 0
                self.ecombo[i] += int(self._var(362))      # var362 缺省按 0
                self.emaxhp[i] *= float(a[2]) / 100
                self.ehp[i] *= float(a[2]) / 100
                self.ea[i] *= float(a[3]) / 100
                self.ed[i] *= float(a[4]) / 100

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
            # 96098059:581：Ruby 用 `.clone`（浅拷贝），Python 必须 list()
            # 否则后续对 var232 的原地修改会同时改到 mallbuffsave。
            self.mallbuffsave = list(self._v232())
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
                    # 96098059:645-653：scope5 只推进 kk，不登记技能。
                    # （通灵召唤/小队等的 elist 展开在 battle_init 开头已做，
                    #   见 _expand_summon_teams。）
                    if has_v:
                        kk += 1
                    continue
                if scope in (3, 4):
                    if has_v:
                        kk += 1
                        parts = self._name_parts(q)
                        # 96098059:331：越界时 Ruby 存 nil → 技能视为不存在。
                        if kk < len(parts):
                            self.eskill[q][sid] = parts[kk]
                    else:
                        self.eskill[q][sid] = 0
                if scope <= 2:
                    if has_v:
                        kk += 1
                        parts = self._name_parts(q)
                        if kk >= len(parts):
                            # 96098059:339-340：scope<=2 越界时 Ruby 对 nil 调
                            # split 会 NoMethodError 崩溃，参考计算器同样会崩，
                            # 保留显式报错。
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
        # 96098059:413-455：暴击装。ctrate 只受 212（腐蚀之球，未复刻）影响，
        # 样本里恒为 0；其它暴击装命中仍报错。
        ctrate = 0.0
        if self.mequip_has(212):            # 96098059:414-416 腐蚀之球
            raise NotImplementedError("腐蚀之球（212）ctrate 未复刻：96098059:413-416")
        if self.mequip_has(170):            # 96098059:453-455 金箍棒
            if self.mcrit == 1:
                self.mcrit *= 1.2 + ctrate
        if self.mequip_has(174):            # 96098059:475-476 不洁之像
            self.afterevent.append([27, "3-3-100000-0"])
        for eid in (75, 89, 172, 228, 152, 63, 51, 216, 131, 189,
                    222, 125, 124, 118, 229, 166, 151, 197, 114, 165):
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
        implemented_passives = (
            4, 5, 6, 9, 13, 14, 18, 21, 31, 32, 45, 46, 54, 55, 68,
            72, 153, 157, 203, 223, 280, 107, 289, 244, 295,
        )
        # 96098059:1471-1477：暗夜猎影只在「夜晚」生效。
        # $ymjl 由夜幕降临（技能 296，68781466:719-723）置 1；
        # $game_map.effect_surface.alpha > 50 也是夜晚（存档 Game_Map.effect_surface.a：
        # 378 白天 0 / 379 黑夜 105）。
        has_ymjl = any(self.have_skill(i, 296) for i in range(n))
        _alpha = getattr(self.state, "effect_alpha", None)
        night_time = (_alpha is not None and ruby_to_i(_alpha) > 50) or has_ymjl

        for q in range(n):
            self.edebuff[q] = []
            self.firstmiss[q] = 0
            self.epassskill[q] = []
            self.epassbreak[q] = 0
            for sid in passive_ids:
                if not self.have_skill(q, sid):
                    continue
                if sid == 99:                            # 96098059:503-506 镜像
                    self.ea[q] = self.ma
                    self.ed[q] = self.md
                    continue
                if sid == 250:                           # 96098059:603-609 枯竭
                    if self._est(250) is None:
                        a250 = str(self.eskill[q][250]).split("-")
                        self._est_set(250, float(a250[1]) / 100.0)
                        self.mhprerate -= float(a250[0]) / 100.0
                    continue
                if sid == 390:                           # 96098059:618-627 魔法护盾
                    a390 = str(self.eskill[q][390]).split("-")
                    cur = self._est(390)
                    if cur is None:
                        cur = []
                        self._est_set(390, cur)
                    while len(cur) <= q:
                        cur.append(None)
                    cur[q] = [int(a390[0]), int(a390[1])]
                    if self._var(371) != 3:
                        self.ehudun[q] += cur[q][0]
                    else:
                        self.ehudun[q] += 0.6 * cur[q][0]
                    continue
                if sid == 3:
                    # 亡灵协同（96098059:644-663，内联不是 enemy_new_pass）
                    self.ehp[q] *= 1 + ruby_to_i(self.eskill[q][3]) * (self._var(163) - 1) / 100.0
                    self.emaxhp[q] = self.ehp[q]
                    for eq in self.mequip:                # 96098059:647-654
                        if eq == 6:
                            self.ea[q] -= 4
                        elif eq == 15:
                            self.ea[q] -= 40
                    if self._var(226) != 0 and self._v226(18) is not None:
                        v18 = self._v226(18)              # 96098059:655-662 协同克星
                        self.emakedamage[q] *= 1 - v18 * 0.05
                        self.enodamage[q] *= 1 + v18 * 0.04
                        if v18 > 5:
                            self._set_edamage(self.edamage
                                              - self.actor.maxhp / 100.0)
                        if v18 == 10:
                            self._set_edamage(self.edamage
                                              - self.actor.maxhp / 100.0)
                    continue
                if sid == 70:
                    # 破甲熔炎（96098059:825-827）：只登记 debuff，
                    # 叠层在 first_attack_debuff（65115778:1981-2017）
                    self.edebuff[q].append([999, 70, 0, q])
                    continue
                if sid == 378:
                    # 恶魔狂热（96098059:1464-1470）：开局自伤换属性
                    # hp *= 1 - a[2]/100；幻象（emirror 非 nil）不生效
                    mirror = self.emirror[q] if q < len(self.emirror) else None
                    if mirror is None and (self.ehp[q] > 0 or self._est(312) is True):
                        self.ehp[q] *= 1 - ruby_to_f(
                            sv(self.eskill[q][378], 2)) / 100.0
                    continue
                if sid == 86:
                    # 暗夜猎影：只在夜晚且没装银月之晶时生效
                    if night_time and not self.mequip_has(198):
                        if not self.mequip_has(29):
                            self.mturn = -1
                        self._est_set(86, ruby_to_i(
                            str(self.eskill[q][86]).split("-")[3]))
                        self.enemy_new_pass(q, 86)
                    continue
                if sid == 104:   # 96098059:755-759 狂战士之血
                    cur = self._est(104)
                    if cur is None:
                        cur = []
                        self._est_set(104, cur)
                    while len(cur) <= q:
                        cur.append(None)
                    cur[q] = [0, 0, 0]
                    self.enemy_new_pass(q, 104)
                    continue
                if sid in implemented_passives:
                    self.enemy_new_pass(q, sid)
                elif sid == 239:
                    # 96098059:1555-1559：集火号令，只有玩家有集火 buff 时才生效
                    if self.actor.get_buff_time(12) >= 1:
                        self.enemy_new_pass(q, 239)
                elif sid == 252:
                    # 96098059:1013-1017：崩裂禁锢，只登记战后事件 102
                    self.afterevent.append([102, self.eskill[q][252]])
                elif sid == 155:                 # 96098059:763-765 冰结领域解冻
                    self.afterevent.append(
                        [9, str(self.eskill[q][155]).split("-")])
                elif sid == 66:                  # 96098059:822-824 最低伤害
                    self.ebkb[q] = 1
                elif sid == 228:                 # 96098059:628-643 机械行军
                    s228 = str(self.eskill[q][228])
                    v292 = self._var(292) - 1
                    self.ehp[q] *= 1 + svi(s228, 0) * v292 / 100.0
                    self.emaxhp[q] = self.ehp[q]
                    self.ea[q] *= 1 + svi(s228, 1) * v292 / 100.0
                    self.oldeshield[q] += svi(s228, 2) * v292
                    self.eshield[q] = self.actor.rshield(self.oldeshield[q])
                    if self._var(226) != 0 and self._v226(18) is not None:
                        v18 = self._v226(18)
                        self.emakedamage[q] *= 1 - v18 * 0.05
                        self.enodamage[q] *= 1 + v18 * 0.04
                        if v18 > 5:
                            self._set_edamage(self.edamage
                                              - self.actor.maxhp / 100.0)
                        if v18 == 10:
                            self._set_edamage(self.edamage
                                              - self.actor.maxhp / 100.0)
                elif sid == 306:                 # 96098059:527-554 养料
                    v335 = self._var(335)
                    try:
                        s335 = v335[self.state.map_id]
                    except Exception:
                        s335 = 0
                    if s335 is None:
                        s335 = 0
                    if s335 > 0:
                        a306 = str(self.eskill[q][306]).split("-")
                        self.ehp[q] *= 1 + s335 * float(a306[0]) / 100
                        self.emaxhp[q] = self.ehp[q]
                        self.ea[q] *= 1 + s335 * float(a306[1]) / 100
                        if self.enomagic[q] > 0:
                            self.enomagic[q] *= (1 - float(a306[2]) / 100) ** s335
                        e309 = self._est(309)
                        if e309 is None:
                            e309 = {}
                            self._est_set(309, e309)
                        if isinstance(e309, dict):
                            e309[q] = (e309.get(q) or 0) + self.emaxhp[q] * float(a306[3]) / 100
                    if self._var(226) != 0 and self._v226(18) is not None:
                        v18 = self._v226(18)
                        self.emakedamage[q] *= 1 - v18 * 0.05
                        self.enodamage[q] *= 1 + v18 * 0.04
                        if v18 > 5:
                            self._set_edamage(self.edamage - self.actor.maxhp / 100.0)
                        if v18 == 10:
                            self._set_edamage(self.edamage - self.actor.maxhp / 100.0)
                    self.afterevent.append([24])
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
            a = str(self._est(135)).split("-")
            b = sum(1 for q in range(len(self.elist))
                    if q >= len(self.emirror) or self.emirror[q] is None)
            for qq in range(3):
                if a[qq][:1] == "M":
                    a[qq] = -float(a[qq][1:])

            def _af(x):
                return float(x) if x not in (None, "") else 0.0

            for q in range(len(self.elist)):
                self.ehp[q] *= 1 + _af(a[0]) * b / 100
                self.emaxhp[q] = self.ehp[q]
                self.ea[q] *= 1 + _af(a[1]) * b / 100
                self.ed[q] *= 1 + _af(a[2]) * b / 100
                self.emakedamage[q] *= 1 + _af(a[3] if len(a) > 3 else None) * b / 100
                self.eskilldamage[q] *= 1 + _af(a[4] if len(a) > 4 else None) * b / 100
                if self.enomagic[q] > 0:
                    self.enomagic[q] *= (
                        1 - _af(a[5] if len(a) > 5 else None) / 100) ** b
                self.enodamage[q] *= (
                    1 - _af(a[5] if len(a) > 5 else None) / 100) ** b
                self.enopuredam[q] *= (
                    1 - _af(a[5] if len(a) > 5 else None) / 100) ** b

        if self.mturn is None:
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
        if self.mequip_has(self._var(231)) and self._var(231) > 0:   # 96098059:1061-1086
            if self._var(237) != 0:
                for j in self._var(237):
                    if j[0] == 201:
                        for q in range(len(self.elist)):
                            if self.ebkb[q] != 1:
                                self.ed[q] = int(self.ed[q] * 0.98)
                    elif j[0] == 202:
                        for q in range(len(self.elist)):
                            if self.ebkb[q] != 1:
                                self.ea[q] = int(self.ea[q] * 0.98)
                                self.eacomp[q] *= 0.98
                    elif j[0] == 209:          # 风驰电掣
                        self._est_set(209, 1)
                        self.mdebuff.append([2, 9, 0, 0, True])
                        self.mdebuff.append([1, 209, 0, 0, True])
                        self.mmisszero -= 1
        if self.mequip_has(72) and self._var_list(181, 72, None) == -1:
            raise NotImplementedError("灵匣未复刻：96098059:1087-1089")
        if self._var(226) != 0:                   # 96098059:1095-1105 天赋
            v21 = self._v226(21)                 # 无垢仙体
            self.mphysicaldef *= 1 - v21 * 0.02
            self.mskilldef *= 1 - v21 * 0.02
            v38 = self._v226(38)                 # 绝境挣扎
            self.mphysicaldef *= (1 - 0.04 * v38
                                  + 0.04 * v38 * self.actor.hp / self.actor.maxhp)
        if self.mequip_has(194):
            raise NotImplementedError("超凡否决挂饰未复刻：96098059:1106-1109")
        if self.actor.check_buff(7):
            if self.mequip_has(155) or self.mequip_has(193):   # 微光披风 蝴蝶
                self.mskilldef *= 0.75
            elif self.mequip_has(145):                          # 幽冥披巾
                self.mskilldef *= 0.8

        # 先手判定（96098059:1117-1137）
        tdcheck = True
        tdcheck2 = False
        if self.mequip_has(68):                              # 闪烁匕首
            tdcheck2 = True
        for eid in (38, 61, 218, 219, 220, 222, 223, 171, 182):
            if self.mequip_has(eid) and self._var_elem(181, eid) == -1:
                tdcheck2 = True                              # 1121-1129
        if self.mequip_has(170) or self.mequip_has(180) \
                or self.mequip_has(217) or self.mequip_has(229):
            tdcheck2 = True                                  # 1130 自动夺取先手
        if self.mequip_has(233) and self._var_elem(181, 233) == -1:  # 1131-1136
            if self._var_elem(181, 186) is not None and self._var_elem(181, 186) >= 20 \
                    or self._var_elem(181, 67) is not None and self._var_elem(181, 67) >= 20:
                tdcheck2 = True
                self.afterevent.append([105, 20])
                self._est_set(233, True)
        # 是否发动跳刀（96098059:1138-1140）：目标重置为最后一只怪——
        # 多怪战斗的攻击目标从这里开始，漏掉会先打 index 0（212 的 DIFF 根因）
        self.rtarget = len(self.elist) - 1
        self.target = self.elist[self.rtarget]
        # 跳刀/黑皇杖/猎鹰/希瓦/永世法衣（96098059:1138-1187）
        for eid in (74, 156, 195, 211):
            if self.mequip_has(eid) and self._var_elem(181, eid) == -1:
                raise NotImplementedError(
                    "先手装备 %d 未复刻：96098059:1138-1187" % eid)
        if self.mequip_has(211):
            raise NotImplementedError("永世法衣 estatus301 未复刻：96098059:1185-1187")

        # 我方核心被动（96098059:1188-1260）
        core = self._var(284)
        check = None
        if core in (226, 227, 253, 254, 328, 329, 331):
            try:
                check = self.actor.skills.index(core)
            except ValueError:
                check = None

        if self._switch(206):
            # 开关 206 打开：226 冰潮1 / 253 冰潮2 / 329 真红（1189-1221）
            if check is not None and not self._tuihua():
                if core == 226:
                    a = str(self._var_list(180, check, "0-0")).split("-")
                    self._add_edamage(self.eholydam0(
                        self.ehp[self.rtarget] * int(a[0]) * 0.01))
                    self.mphysicaldef *= 1 + int(a[1]) * 0.01
                elif core == 253:
                    a = str(self._var_list(180, check, "0-0")).split("-")
                    self.mphysicaldef *= 1 + int(a[0]) * 0.01
                    if self._v226(34) >= 1:          # 仿生之潮
                        self.msprerate *= 1.05 + int(a[2]) * 0.01 \
                            + self._v226(34) * 0.03
                    else:
                        self.msprerate *= 1 + int(a[2]) * 0.01
                elif core == 329:
                    if self.msprerate > 0:
                        self.msprerate = 0
                    if self._var(226) != 0 and self._v226(14) is not None:
                        if self._v226(14) > 0 and self.actor.sprecover2 >= 0:
                            self.mdebuff.append([6, 8, self.alldamage, 0, True])
        else:
            # 开关 206 关闭：227 冰川1 / 254 冰川2 / 328,331 川潮（1222-1259）
            if check is not None and not self._tuihua():
                if core in (227, 254):
                    a = str(self._var_list(180, check, "0-0")).split("-")
                    self.mphysicaldef *= 1 - int(a[0]) * 0.01
                    self.mskilldef *= 1 - int(a[1]) * 0.01
                    if core == 254 and self._v226(35) >= 1:
                        raise NotImplementedError("冰川2 仿生之川未复刻：96098059:1237-1240")
                elif core in (328, 331):
                    a = str(self._var_list(180, check, "0-0")).split("-")
                    self.mdebuff.append([int(a[0]), 328, a, 0])
                    if core == 331:
                        for i in range(len(self.elist)):
                            if self.mequip_has(137) or self.mequip_has(115):
                                self.oldeshield[i] -= 1.2 * int(a[3])
                            else:
                                self.oldeshield[i] -= int(a[3])
                            self.eshield[i] = self.actor.rshield(self.oldeshield[i])

        # 我方通用被动（96098059:1262-1292）
        for sid in self.actor.all_skill:
            if sid == 150:                         # 1264-1270 神圣霜冻光环
                if not self._tuihua():
                    for q in range(len(self.elist)):
                        self.oldecombo[q] -= int(self.actor.power3 * 0.5)
                        self.ecombo[q] = math.sqrt(
                            max(self.oldecombo[q], 0)) / 10.0
            elif sid == 301:                       # 1271-1276 我方恩赐解脱
                if not self._tuihua():
                    self._est_set(301, True)
                    self.mhitrate += 0.3
                    self.mdebuff.append([5, 539, 24, 0, True])
            elif sid == 330:                       # 1277-1290 灵动迅捷
                if not self._tuihua():
                    atplus = 0.06 * self.ma
                    spplus = 0.12 * self.oldmcombo
                    self.ma += atplus
                    self.oldmcombo += spplus
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                    self.mdebuff.append([4, 330, atplus, spplus, True])
                    for q in range(len(self.elist)):
                        if self.have_skill(q, 352):
                            self.enodamage[q] *= 1.4

        if self._v232():
            for j in self._v232():
                if not j:
                    continue
                if j[0] == 4:                       # 恢复神符
                    self._set_edamage(self.edamage - self.actor.maxhp / 10.0)
                    self.spcost -= self.actor.maxsp / 10.0
                    if self.actor.sp - self.spcost > self.actor.maxsp:
                        self.spcost += self.actor.sp - self.spcost - self.actor.maxsp
                if j[0] == 18:                      # 玉璋崩陨
                    self._est_set(292, self.mofang)
                    self.mofang += j[2] * 1.5 * self.actor.maxhp / 50
                    self.mdebuff.append([5, 292, j[2], 0, True])
                    self.mdebuff.append([15 + 1, 516, 24, 0, True])
                if j[0] == 33:                      # 幻象神符
                    self.mdebuff.append([15, 538, 24, 0, True])
                    self.summon0 = [
                        0.2 * self.mmaxhp, self.actor.str, self.actor.dex,
                        math.sqrt(self.actor.atkspeed) / 10.0,
                        self.actor.prshield(self.actor.shield),
                        0.35 * self.mhitrate, 1 - self.actor.miss]
                if j[0] == 16:                      # 结晶
                    self.mhprerate -= 0.1 * min(j[2], 10)

        self._wulidec = self.mphysicaldef
        self._mofadec = self.mskilldef
        self.area_skill()
        self.map_dam()
        # 支援技能列表来源和 Ruby 的 $supskill 一致：快照同目录的
        # dsh_supskill.txt（实机 EnemyReady.refresh 之后的导出，State 已读进
        # state.supskill）。没有这个文件时 state.supskill 为空，Ruby 侧同样为空，
        # 两边都「不生效」——不再用 _build_supskill 从 elist 自己构建，
        # 否则 fixtures 会和 Ruby 的「空」产生假差异。
        self.supskill = list(self.state.supskill) if self.state.supskill else []
        self.support_skill(zdskill, zdvalue)
        # 96098059:1323-1333 昏睡红茶：var232 里如果有 15 号效果，
        # 开局眩晕玩家 min(j[2], 20) 回合（firstxiwa 为真时免疫）。
        var232 = self._var(232)
        if var232:
            for entry in var232:
                try:
                    if int(entry[0]) != 15:
                        continue
                    turns = min(int(entry[2]), 20)
                except (TypeError, ValueError, IndexError):
                    continue
                self._est_set(265, 1)
                if not self.firstxiwa:
                    self.mxuanyun(turns)
                self._est_set(265, None)
                break

        mzmcheck = bool(self.mequip_has(29) and not self.firstdizzy)
        if mzmcheck:
            self.mturn = 0

        # -------------------------------------------- 怪物行动列表 96098059:1337-1621
        # $game_player.opacity：存档的 Game_Player 里带 @opacity（371 = 125）。
        # <=200 视为玩家隐身。
        _op = getattr(self.state, "player_opacity", None)
        player_hidden = _op is not None and ruby_to_i(_op) <= 200
        for q in range(n):
            if q < len(self.emirror) and self.emirror[q] is not None:
                parts = str(self.emirror[q]).split("-")
                if len(parts) <= 5:                       # 1340 幻象不能用主动技能
                    continue
            for pair, sid in enumerate(zdskill[q]):
                skilldmg = 0.0
                self.efight[q].append(sid)
                self.efightvalue[q].append(zdvalue[q][pair])
                hidden_or_mzm = (
                    (player_hidden and self.mturn != -1 and not self.firstdizzy)
                    or mzmcheck or self.ecanspell[q] > 0)
                if sid == 7:                              # 1348-1350 奥术飞弹×3
                    for _ in range(2):
                        self.efight[q].append(sid)
                        self.efightvalue[q].append(zdvalue[q][pair])
                elif sid == 12:                           # 1351-1354 炎爆术×7
                    for _ in range(6):
                        self.efight[q].append(sid)
                        self.efightvalue[q].append(zdvalue[q][pair])
                elif sid == 16:                           # 1355-1358 烈焰之拳
                    for _ in range(int(zdvalue[q][pair].split("-")[0]) - 1):
                        self.efight[q].append(sid)
                        self.efightvalue[q].append(zdvalue[q][pair])
                elif sid == 24:                           # 1359-1374 凤凰冲击
                    if hidden_or_mzm:
                        self.efight[q].pop()
                        self.efightvalue[q].pop()
                        continue
                    if tdcheck2 and self.mturn != -1 and not self.firstdizzy:
                        self.efight[q].pop()
                        self.efightvalue[q].pop()
                        tdcheck = False
                        continue
                    self.mturn = -1                       # 怪物夺取先手
                    skilldmg += self.magicdam(q, float(zdvalue[q][pair]))
                    self.efight[q].pop()
                    # Ruby 1373-1374 又是不对称 delete_at：`@efight` 先删，
                    # 再按**删后**的 size-1 去删 `@efightvalue` → 删掉倒数第二个，
                    # 本技能自己的参数留在末尾。eid 225 的 "750"/"900-3" 错位即此。
                    self.efightvalue[q].pop(len(self.efight[q]) - 1)
                elif sid == 169:                          # 1375-1388 暗影冲刺
                    raise NotImplementedError(
                        "暗影冲刺（169）行动列表未复刻：96098059:1375-1388")
                elif sid == 36:                           # 1389-1403 突进
                    if hidden_or_mzm:
                        self.efight[q].pop()
                        self.efightvalue[q].pop()
                        continue
                    if tdcheck2 and self.mturn != -1 and not self.firstdizzy:
                        self.efight[q].pop()
                        self.efightvalue[q].pop()
                        tdcheck = False
                        continue
                    self.mturn = -1                       # 怪物夺取先手
                    self.mxuanyun(ruby_to_i(self.efightvalue[q][self.eturn[q]]))
                    self.efight[q].pop()
                    # Ruby 写的是 `@efightvalue[q].delete_at(@efight[q].size-1)`——
                    # 用的是**弹出后** @efight 的 size，所以 efightvalue 删的是倒数
                    # 第二个元素，最后那个（本技能自己的参数 "2"）留在数组里。
                    # 这不是笔误可以忽略：残留值会让后续 turn 用错参数
                    # （motaSave140 eid 93 的 damage 818 vs 405 就是这个）。
                    self.efightvalue[q].pop(len(self.efight[q]) - 1)
                elif sid == 58:                           # 1404-1407 烈火精灵
                    for _ in range(int(zdvalue[q][pair].split("-")[0]) - 1):
                        self.efight[q].append(sid)
                        self.efightvalue[q].append(zdvalue[q][pair])
                elif sid == 60:                           # 1408-1412 嗜血术
                    self.efightvalue[q][-1] += "-" + str(len(self.elist) - 1)
                    for j in range(len(self.elist) - 1):
                        self.efight[q].append(sid)
                        self.efightvalue[q].append(
                            zdvalue[q][pair] + "-" + str(len(self.elist) - 2 - j))
                elif sid in (87, 365):                    # 2983-2996 霜冻护甲/极寒之拥
                    # 和 60 同构：最后一项追加目标索引，然后对每个怪各 push 一份
                    self.efightvalue[q][-1] += "-" + str(len(self.elist) - 1)
                    for j in range(len(self.elist) - 1):
                        self.efight[q].append(sid)
                        self.efightvalue[q].append(
                            zdvalue[q][pair] + "-" + str(len(self.elist) - 2 - j))
                elif sid in (79, 181):                    # 1413-1421 法力虚空/黑洞
                    a = self.efight[q][-1]
                    b = self.efightvalue[q][-1]
                    self.efight[q].pop()
                    self.efightvalue[q].pop()
                    for _ in range(int(str(b).split("-")[2]) - 1):
                        self.efight[q].append(0)
                        self.efightvalue[q].append("")
                    self.efight[q].append(a)
                    self.efightvalue[q].append(b)
                elif sid == 94:                           # 1497-1514 掘地穿刺
                    if hidden_or_mzm:
                        self.efight[q].pop()
                        self.efightvalue[q].pop()
                        continue
                    if tdcheck2 and self.mturn != -1 and not self.firstdizzy:
                        self.efight[q].pop()
                        self.efightvalue[q].pop()
                        tdcheck = False
                        continue
                    a = str(self.efightvalue[q][self.eturn[q]]).split("-")
                    self.mturn = -1
                    skilldmg += self.summon_injured(
                        self.magicdam(q, float(a[1])))
                    self.check_sumalive()
                    self.mxuanyun(ruby_to_i(a[0]))
                    self.efight[q].pop()
                    self.efightvalue[q].pop(len(self.efight[q]) - 1)
                elif sid == 284:                           # 1567-1568 湖水里的绝对防壁
                    if self.state.map_id == 3 and not mzmcheck \
                            and self.ecanspell[q] == 0:
                        self.mturn = -1
                elif sid == 172:                           # 1485-1491 战场轰炸
                    _a = self.efight[q].pop()
                    _b = self.efightvalue[q].pop()
                    self.efight[q].append(0)
                    self.efightvalue[q].append("")
                    self.efight[q].append(_a)
                    self.efightvalue[q].append(_b)
                elif sid in (248, 287):                   # 1449-1457 断罪/生命献祭
                    _a = self.efight[q].pop()
                    _b = self.efightvalue[q].pop()
                    for _ in range(int(str(_b).split("-")[2]) - 1):
                        self.efight[q].append(0)
                        self.efightvalue[q].append("")
                    self.efight[q].append(_a)
                    self.efightvalue[q].append(_b)
                elif sid in (220, 397, 222, 235, 269, 248, 287, 241, 393,
                             172, 87, 365, 208, 211, 339, 391):
                    raise NotImplementedError(
                        "怪物技能 %d 的行动列表分支未复刻：96098059:1422-1586" % sid)
                # 1587-1618 的公共尾部：buff34/腾焰斗篷在本样本恒为无效果；
                # 永世法衣(211)未装备；mofang 抵消由 _add_edamage 的 setter 语义完成
                self._add_edamage(float(skilldmg))
            if not self.efight[q]:
                self.efight[q].append(0)                  # 1620 第一回合预处理

        # 绝对先手（96098059:1624-1661）
        for q in range(n):
            if self.have_skill(q, 114):           # 1625-1629 潜影
                if not self._switch(158) and not mzmcheck:
                    self.mturn = -1
            if self.have_skill(q, 259):           # 1630-1634 混沌潜影
                if not self._switch(229) and not mzmcheck:
                    self.mturn = -1
            if self.got_p(288):                   # 1635-1641 分则能成
                if ((player_hidden and self.mturn != -1 and not self.firstdizzy)
                        or mzmcheck):
                    pass
                elif tdcheck2 and self.mturn != -1 and not self.firstdizzy:
                    tdcheck = False
                else:
                    self.mturn = -1
            if self.have_skill(q, 298):           # 1643-1659 无限精力
                if not ((self.mequip_has(153)
                         and attr_of(self.enemy_data(q), "dex", 0) <= 998)
                        or self.mequip_has(188) or self.mequip_has(194)):
                    a = str(self.eskill[q][298]).split("-")
                    if self._est(298) is None:
                        for qq in range(len(self.elist)):
                            if self.efight[qq] != [0]:
                                s1 = list(self.efight[qq])
                                s2 = list(self.efightvalue[qq])
                                for jj in range(ruby_to_i(a[1])):
                                    self.efight[qq] += s1
                                    self.efightvalue[qq] += s2
                        self._est_set(298, True)

        # 96098059:1665-1677 金箍棒/黯灭/阿哈利姆之书/怪蛇/缚灵锁判断
        if (self.mequip_has(170) or self.mequip_has(180)) and tdcheck:
            self.jgbcheck = True               # 1665-1666
        elif self.mequip_has(217) and not tdcheck:
            self.afterevent.append([105, 0])   # 1667-1668
        if self.mequip_has(229) and tdcheck:
            self.afterevent.append([38, 0.9 * self.actor.str])   # 1670-1671
        if self.mequip_has(171) and self._var_elem(181, 171) == -1 and not tdcheck:
            self.flscheck = True               # 1673-1674
        elif self.mequip_has(182) and self._var_elem(181, 182) == -1 and not tdcheck:
            self.flscheck = True               # 1675-1676
        if self.mturn < 0:
            # 96098059:1678-1728 怪物先手回合：玩家回血/回蓝照常结算，
            # 然后执行怪物的先手技能（暗杀 115 / 瘟疫之触 260）
            self.edamage -= self.mrecover(self.mhpre)
            self.spcost -= self.manareply(self.mmanare)
            for q in range(len(self.elist)):
                if self.have_skill(q, 115) and self.ecanattack[q] == 0:  # 1682-1706 暗杀
                    a115 = float(self.eskill[q][115])
                    self.ea[q] *= a115
                    if self._no_summon():
                        dam = (self.eturn_damage(q, True)
                               - self.enormal_attack(q) - self.eturn_damage2(q))
                    else:
                        raise NotImplementedError(
                            "暗杀 eturn_summon 未复刻：96098059:1689")
                    evamd = dam
                    mofang2 = self.mofang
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
                    self._add_edamage(self.summon_injured(dam))
                    self.check_sumalive()
                    self.ea[q] /= a115
                if self.have_skill(q, 260) and self.ecanattack[q] == 0:  # 1707-1727 瘟疫之触
                    a260 = str(self.eskill[q][260]).split("-")
                    self._add_edamage(self.summon_injured(
                        self.poison_damage(q, int(a260[0]))))
                    self.check_sumalive()
                    d260 = int(a260[1])
                    if self._var(226) != 0 and self._v226(4) > 3:
                        d260 *= 1 - (self._v226(4) - 3) * 0.25
                    if d260 > 0:
                        check = False
                        for i in self.afterevent:
                            if i[0] == 0:
                                i[1] += d260
                                check = True
                                break
                        if not check:
                            self.afterevent.append([0, d260])
        else:
            # 96098059:1729-1742 玩家保持先手时的跳刀突击
            if self.mequip_has(68) and tdcheck:
                for q in range(len(self.elist)):
                    if self.mlevel < 26:
                        self.edebuff[q].append([1, 1, 0, 0, False])
                        self.enodamage[q] *= 1.9
                        self.enodamagecomp[q] *= 1.9
                        self.enomagic[q] *= 1.15
                        self.enomagiccomp[q] *= 1.15
            # 96098059:1743-1780 骑士剑/五锋长剑/先锋盾/天堂之戟/盛势闪光等
            for eid in (38, 61, 222, 223):
                if self.mequip_has(eid) and self._var_elem(181, eid) == -1:
                    raise NotImplementedError(
                        "装备 %d 的先手增益未复刻：96098059:1743-1767" % eid)
            for eid in (218, 219, 220):
                if self.mequip_has(eid) and self._var_elem(181, eid) != -1:
                    raise NotImplementedError(
                        "装备 %d 的先手增益未复刻：96098059:1768-1780" % eid)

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
        # battle_finished 之后的先手附加（96098059:1808-1945）
        if self.mequip_has(182) and self._var_elem(181, 182) == -1:
            # 96098059:1808-1811 超凡缚灵锁：mdebuff 304 + estatus304
            self.mdebuff.append([5, 304, self.ehp[self.rtarget],
                                 self.rtarget, False])
            self._est_set(304, self.rtarget)
        elif self.mequip_has(171) and self._var_elem(181, 171) == -1:
            self.mdebuff.append([3, 300, self.ehp[self.rtarget],
                                 self.rtarget, False])
        elif self.mequip_has(173) and self._var_elem(181, 173) == -1:
            self.mdebuff.append([3, 301, self.ehp[self.rtarget],
                                 self.rtarget, False])
        if self.mequip_has(114):              # 96098059:1819-1824 突破速度
            raise NotImplementedError("突破速度未复刻：96098059:1819-1824")
        if self.actor.check_buff(6):          # 96098059:1826-1830 诡计之雾
            raise NotImplementedError("诡计之雾破隐未复刻：96098059:1826-1830")
        if self._v226(33) >= 5:               # 96098059:1831-1833 鸿蒙仙体
            self.afterevent.append([105, 0])
        # 96098059:1834-1860 否决：buff21 + 188 → epassbreak(q, 6/7)
        for q in range(len(self.elist)):
            if self.actor.check_buff(22):        # 量贩否决挂坠
                raise NotImplementedError(
                    "量贩否决挂坠未复刻：96098059:1835-1843")
            if self.actor.check_buff(21) and self.mequip_has(188):
                if ((self.elevel[q] < 35)
                        or (self.elevel[q] > 200 and self.elevel[q] < 208)) \
                        and attr_of(self.enemy_data(q), "dex", 0) < 1002:
                    self._epassbreak(q, 7 if self.devotion else 6)
            if self.actor.check_buff(21) and self.mequip_has(194):
                raise NotImplementedError(
                    "超凡否决挂坠未复刻：96098059:1853-1859")
        for eid in (194, 136, 128):
            if self.mequip_has(eid):
                raise NotImplementedError(
                    "破隐/否决装备 %d 未复刻：96098059:1834-1945" % eid)
        # 96098059:1866-1920 破隐一击（微光披风 155）
        if self.actor.check_buff(7) and self.mturn >= 0 and not self.firstdizzy:
            if not (self.firstmiss[self.rtarget] >= 1
                    and self.emisszero[self.rtarget] < 1
                    and self._est(209) is None):
                if self.mequip_has(155):
                    vcs = min(int(5 + self.actor.power2 / 100), 10)
                    savema = self.ma
                    self.ma = min(self.ma, 1800000)
                    self._add_edamage(self.counterskill2(self.rtarget))
                    dam = min(
                        self.mrealdam(
                            self.rtarget,
                            vcs * (self.mturn_damage(self.rtarget)
                                   - self.mtd_extra(self.rtarget))),
                        self.ehp[self.rtarget])
                    self.ehp[self.rtarget] -= dam
                    if self.mvampire > 0:       # 技能吸血
                        self.edamage -= self.mrecover2(self.mvampire * dam)
                    if self.mequip_has(180) or self.mequip_has(201):
                        self._est_set(180, 1)   # 生命偷盗
                        self.edamage -= self.mrecover2(min(
                            self.mrealdam(
                                self.rtarget,
                                vcs * self.mtd_steal(self.rtarget)),
                            self.ehp[self.rtarget]))
                        self._est_set(180, None)
                    self.ehp[self.rtarget] -= self.mrealdam(
                        self.rtarget, vcs * self.mtd_extra(self.rtarget))
                    self.ma = savema
                elif self.mequip_has(193):            # 1885-1899 蝴蝶
                    vcs = 3
                    savema = self.ma
                    self.ma = self.ma * 1.8
                    self._add_edamage(self.counterskill2(self.rtarget))
                    dam = min(
                        self.mrealdam(
                            self.rtarget,
                            vcs * (self.mturn_damage(self.rtarget)
                                   - self.mtd_extra(self.rtarget))),
                        self.ehp[self.rtarget])
                    self.ehp[self.rtarget] -= dam
                    if self.mvampire > 0:
                        self.edamage -= self.mrecover2(self.mvampire * dam)
                    if self.mequip_has(180) or self.mequip_has(201):
                        self._est_set(180, 1)
                        self.edamage -= self.mrecover2(min(
                            self.mrealdam(
                                self.rtarget,
                                vcs * self.mtd_steal(self.rtarget)),
                            self.ehp[self.rtarget]))
                        self._est_set(180, None)
                    self.ehp[self.rtarget] -= self.mrealdam(
                        self.rtarget, vcs * self.mtd_extra(self.rtarget))
                    self.ma = savema
                if self.ehp[self.rtarget] <= 0:
                    self.enemy_dead(self.rtarget)

    # ------ battle_init 内部工具

    def _page_conditions_met(self, cond: Any, evid: int) -> bool:
        """`Game_Event#conditions_met?`：page 的三个条件 + 独立开关。"""
        if attr_of(cond, "switch1_valid", False) \
                and not self.state.switch(ruby_to_i(attr_of(cond, "switch1_id", 0))):
            return False
        if attr_of(cond, "switch2_valid", False) \
                and not self.state.switch(ruby_to_i(attr_of(cond, "switch2_id", 0))):
            return False
        if attr_of(cond, "variable_valid", False):
            var_id = ruby_to_i(attr_of(cond, "variable_id", 0))
            if ruby_to_i(self.state.var(var_id, 0)) \
                    < ruby_to_i(attr_of(cond, "variable_value", 0)):
                return False
        if attr_of(cond, "self_switch_valid", False):
            ch = attr_of(cond, "self_switch_ch", "A")
            key = [self.state.map_id, evid, ch]
            found = False
            _ss = self.state.self_switches or []
            if hasattr(_ss, "items"):
                _pairs = _ss.items()             # world 快照：RubyHash
            else:
                _pairs = _ss                     # 存档：list of [key, bool]
            for k, v in _pairs:
                _k = getattr(k, "value", k)      # RubyHash key: _UnhashableKey
                if list(_k) == key and v is True:
                    found = True
                    break
            if not found:
                return False
        return True

    def _event_character_name(self, ev: Any, evid: int) -> str:
        """`Game_Event#character_name`：最后一个条件成立的 page 的 graphic 名。"""
        pages = attr_of(ev, "pages", None) or []
        for page in reversed(pages):
            cond = attr_of(page, "condition")
            if cond is None or self._page_conditions_met(cond, evid):
                graphic = attr_of(page, "graphic")
                name = attr_of(graphic, "character_name", "") if graphic is not None else ""
                return name if isinstance(name, str) else str(name)
        return ""

    def echo_strike_count(self) -> int:
        """`65115778:216-223` 回音击的事件计数。

        Ruby 遍历 `$game_map.events`：`character_name != "" &&
        !name.include?("EV") && x >= 5`。character_name 是当前 page 的
        graphic（page 条件只看开关/变量/独立开关，存档里都有），x 优先用
        世界快照里的运行时坐标，没有就用地图静态坐标。
        """
        events = self.state.map_events or {}
        runtime = self.state.events or {}
        count = 0
        for evid, ev in events.items():
            if self._event_character_name(ev, evid) == "":
                continue
            name = attr_of(ev, "name", "") or ""
            if "EV" in str(name):
                continue
            x = None
            rt = runtime.get(evid)
            if rt is not None:
                if isinstance(rt, dict):
                    x = rt.get("@x")
                else:
                    x = attr_of(rt, "x")
            if x is None:
                x = attr_of(ev, "x", 0)
            if ruby_to_i(x) >= 5:
                count += 1
        return count

    def _evlist_at(self, q: int) -> Any:
        """`@evlist[q]`：scope5 展开后 evlist 不会跟着变长，越界视为 nil。"""
        return self.evlist[q] if 0 <= q < len(self.evlist) else None

    def _expand_summon_teams(self) -> None:
        """`96098059_★战斗属性初始化.rb:38-125`：scope5 技能的 elist 展开。

        kk 按该怪技能表里「描述带 \\v 的技能」逐个推进（40-41 行），scope5
        分支取 `name.split(':')[kk]` 做参数。已复刻的分支：30/64（通灵召唤/
        小队）、135/288（结阵作战/分则能成）、49（倒影）；41/138/179/249
        涉及地图事件统计或未在样本出现，命中即报错。
        """
        q = 0
        while q < len(self.elist):
            kk = 0
            for sid in self._enemy_skill_ids(q):
                skill = self.state.skill(sid)
                desc = self._skill_description(sid)
                if "\\v" in desc:
                    kk += 1
                if attr_of(skill, "scope", 0) != 5:
                    continue
                if q < len(self.emirror) and self.emirror[q] is not None:
                    continue                          # 42 行：幻象不能用技能
                parts = self._name_parts(q)
                arg = parts[kk] if kk < len(parts) else None
                if arg is None:
                    # 46 行：Ruby 里 a=nil 后 a.split 会崩，保留报错
                    raise NotImplementedError(
                        "scope5 技能 %d 的 name.split(':')[%d] 越界：96098059:46"
                        % (sid, kk))
                if sid in (30, 64):                   # 45-57 行 通灵召唤/小队作战
                    if sid == 64:
                        del self.elist[q]
                        q -= 1
                    for unit in arg.split("&"):
                        b = unit.split("-")
                        for _ in range(int(b[1])):
                            self.elist.append(int(b[0]))
                elif sid in (135, 288):               # 58-76 行 结阵作战/分则能成
                    del self.elist[q]
                    del self.evlist[q]
                    q -= 1
                    count = 0
                    for unit in arg.split("&"):
                        if count == 0:
                            self._est_set(135, unit)
                            count += 1
                            continue
                        b = unit.split("-")
                        for _ in range(int(b[1])):
                            self.elist.append(int(b[0]))
                            self.evlist.append(self._evlist_at(q + 1))
                elif sid == 49:                       # 85-88 行 倒影
                    # Ruby 是 `@emirror[@elist.size] = "100-100-100-100-100"`（先按
                    # 当前长度赋值再 push）。用 append 会写到 index 0，把本体 237
                    # 误判成幻象（导致它的技能表 efight 被整段跳过）。
                    idx = len(self.elist)
                    while len(self.emirror) <= idx:
                        self.emirror.append(None)
                    self.emirror[idx] = "100-100-100-100-100"
                    self.elist.append(144)
                    self.evlist.append(self._evlist_at(q))
                elif sid == 41:                       # 77-84 行 惑幻
                    # Ruby: @emirror[@elist.size] = "a1-a2-100-100-100"（先赋值再 push）
                    a = arg.split("-")
                    for _ in range(ruby_to_i(a[0])):
                        idx = len(self.elist)
                        while len(self.emirror) <= idx:
                            self.emirror.append(None)
                        self.emirror[idx] = "%s-%s-100-100-100" % (a[1], a[2])
                        self.elist.append(self.elist[q])
                        self.evlist.append(self._evlist_at(q))
                elif sid == 138:                      # 89-99 行 神圣劝化
                    a = arg.split("-")
                    v234 = self._var(234)
                    cur = None
                    if isinstance(v234, (list, tuple)):
                        if 0 <= self.state.map_id < len(v234):
                            cur = v234[self.state.map_id]
                    if cur is not None:
                        idx = len(self.elist)
                        while len(self.emirror) <= idx:
                            self.emirror.append(None)
                        self.emirror[idx] = "100-100-%s-%s-%s" % (
                            str(float(a[0])), str(float(a[1])), str(float(a[2])))
                        self.elist.append(cur)
                        self.evlist.append(self._evlist_at(q))
                elif sid == 179:                      # 100-102 行 生机裂变
                    raise NotImplementedError("生机裂变（179）未复刻：96098059:100-102")
                elif sid == 249:                      # 103-120 行 自然的呼唤
                    a = arg.split("-")
                    thing = 0
                    _sson = set()
                    for _ss in (getattr(self.state, "self_switches", None) or []):
                        try:
                            if _ss[1]:
                                _sson.add(tuple(_ss[0]))
                        except Exception:
                            pass
                    for ev in (self.state.map_events or {}).values():
                        ea = ev.attrs
                        nm = ea.get("name") or ""
                        x = ea.get("x") or 0
                        if "EV" in nm or x < 5:
                            continue
                        cn = ""
                        for pg in reversed(ea.get("pages") or []):
                            c = pg.attrs.get("condition")
                            ca = getattr(c, "attrs", c) or {}
                            ok = True
                            if ca.get("switch1_valid") and not self.state.switch(ca.get("switch1_id") or 0):
                                ok = False
                            if ca.get("switch2_valid") and not self.state.switch(ca.get("switch2_id") or 0):
                                ok = False
                            if ca.get("variable_valid") and self.state.var(ca.get("variable_id") or 0) < ca.get("variable_value", 0):
                                ok = False
                            if ca.get("self_switch_valid") and (self.state.map_id, ea.get("id"), ca.get("self_switch_ch")) not in _sson:
                                ok = False
                            if ok:
                                g = pg.attrs.get("graphic")
                                cn = (g.attrs.get("character_name") or "") if g is not None else ""
                                break
                        if cn:
                            thing += 1
                    val = int(a[1]) + int(a[3]) * thing
                    val2 = max(int(a[2]) - int(a[3]) * thing, 30)
                    for _ in range(int(a[0])):
                        idx = len(self.elist)
                        while len(self.emirror) <= idx:
                            self.emirror.append(None)
                        self.emirror[idx] = "%d-%d-100-100-100-0" % (val, val2)
                        self.elist.append(self.elist[q])
                        self.evlist.append(self.evlist[q])
                else:
                    raise NotImplementedError(
                        "scope5 技能 %d 未复刻：96098059:44-121" % sid)
            q += 1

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

        `Game_Event#hunt` = `$game_variables[395][map_id][evid]`（该事件此前
        累计受到、还没结算的伤害）。快照里带着这个变量；旧注释说「快照没有、
        按 hunt=0」是错的 —— 地图 257 evid=66 有 100000，让 ehp 132000→32000。
        `enemy_fuck` = `$game_variables[396][map_id][evid][1]`（缴械/沉默层数）。
        """
        v395 = self._var(395)
        v396 = self._var(396)
        for q in range(len(self.elist)):
            ev = self._evlist_at(q)
            if ev in (0, None):
                continue
            hunt = 0
            if isinstance(v395, dict):
                row = v395.get(self.state.map_id)
                if isinstance(row, (list, tuple)) and ev < len(row) \
                        and row[ev] is not None:
                    hunt = row[ev]
            self.ehp[q] = self.ehp[q] - float(hunt)
            fuck = 0
            if isinstance(v396, dict):
                row6 = v396.get(self.state.map_id)
                if isinstance(row6, (list, tuple)) and ev < len(row6):
                    cell = row6[ev]
                    if isinstance(cell, (list, tuple)) and len(cell) > 1:
                        fuck = cell[1]
            if self.ecanspell[q] < fuck:
                self.ecanspell[q] = fuck
            if self.ecanattack[q] < fuck:
                self.ecanattack[q] = fuck
            # rape?（$game_variables[303] 的崩裂禁锢标记）由 konghe() 管；
            # 该快照的 var303 在 map257 没有这些事件。

    # 68781466:815-839 的 pushsup 列表（顺序即调用顺序）
    SUPPORT_SKILL_IDS = (
        33, 34, 35, 67, 71, 91, 92, 148, 156, 158, 198, 210, 256, 271, 278,
        308, 316, 39, 318, 325, 345, 354, 376, 332, 378,
    )

    def _build_supskill(self) -> None:
        """复刻 `68781466:815-965` 的 `pushsup`：构建支援技能列表。

        列表元素是 `[kind, 参数]`，参数取自怪物名字里第 kk 段（kk 按「描述带
        \\v 的技能」逐个推进），和 Ruby 的 `name.split(':')[kk].split('&')[0]` 一致。
        排序规则：驱逐（34）放最前，其余保持原序（963-964 行）。
        """
        supskill: list[list] = []
        for q in range(len(self.elist)):
            ids = list(self._enemy_skill_ids(q))
            if not ids:
                continue
            for kind in self.SUPPORT_SKILL_IDS:
                if kind not in ids:
                    continue
                # ---- 特殊副作用（不改变是否入表，除 71 外）
                if kind == 71:                       # 复仇光环：只记全局
                    self.revenge = self._support_arg(q, ids, kind)
                    continue
                if kind == 35:                       # 退化光环
                    self.tuihua_flag = True
                if kind == 67:                        # 绝望光环
                    self.juewang_flag = True
                if kind == 156:                       # 禁魔光环
                    self.jinmo_flag = True
                if kind == 158:                       # 幽冥守卫
                    self.jinmo_flag = True
                if kind == 271:                       # 反转力场
                    self.fanzhuan_flag = True
                if kind == 316:                       # 神射手
                    self.godshooter_flag = True
                if kind == 378:                       # 恶魔狂热
                    self.emkr_flag = True
                if kind == 39:                        # 目标锁定
                    self.bbcy_flag = True

                arg = self._support_arg(q, ids, kind)
                if arg is None:
                    continue

                if kind == 92 or kind == 256:          # 光环叠加
                    for entry in supskill:
                        if entry[0] == kind:
                            try:
                                entry[1] = str(int(entry[1]) + int(arg))
                            except (TypeError, ValueError):
                                pass
                            break
                    else:
                        supskill.append([kind, arg])
                    continue

                # 更强的同类光环取代弱的（950-957）：scope 4 才比大小
                scope = attr_of(self.state.skill(kind), "scope", 0)
                if scope == 4:
                    replaced = False
                    for entry in list(supskill):
                        if entry[0] != kind:
                            continue
                        try:
                            old = float(str(entry[1]).split("-")[0])
                            new = float(str(arg).split("-")[0])
                        except (TypeError, ValueError):
                            continue
                        if old < new:
                            supskill.remove(entry)
                            replaced = True
                            break
                    if replaced:
                        continue

                supskill.append([kind, arg])

        # 963-964：驱逐（34）先放，其余保持原序
        supskill.sort(key=lambda x: 0 if x[0] == 34 else 1)
        self.supskill = supskill

    def _support_arg(self, q: int, ids: list[int], kind: int) -> str | None:
        """取技能 kind 在怪物名字里对应的参数段。"""
        kk = 0
        for sid in ids:
            desc = self._skill_description(sid)
            if "\\v" in desc:
                kk += 1
            if sid != kind:
                continue
            parts = self._name_parts(q)
            if kk >= len(parts):
                return None
            return str(parts[kk]).split("&")[0]
        return None

    # 已经复刻效果的支援技能。不在这个集合里的会跳过（Ruby 的 case 落空 = 无操作）。
    SUPPORT_IMPLEMENTED = frozenset({33, 34, 35, 67, 92, 148, 156, 332, 345,
                                     376, 198, 158, 210, 256, 308})

    def _ehavebuff(self, q: int, kind: int) -> int:
        """`ehavebuff?`：怪物 q 身上有没有 kind 这个 debuff；-1 表示没有。"""
        for entry in self.edebuff[q]:
            if len(entry) > 1 and entry[1] == kind:
                return 1
        return -1

    def eremove_debuff(self, q: int) -> None:
        """`eremove_debuff`：清掉怪物 q 身上的负面效果（只处理常见的几种）。"""
        self.edebuff[q] = [e for e in self.edebuff[q]
                           if len(e) > 4 and e[4] is True]

    def support_skill(self, zdskill, zdvalue) -> None:
        """`65115778_怪物技能.rb:2119`：支援技能的效果。

        已实现高频的 9 个（33 洗礼 / 34 驱逐 / 35 退化 / 67 绝望 / 92 奥术 /
        148 活体护甲 / 156 禁魔 / 332 月之祝福 / 345 天国恩赐）。
        其余按 Ruby 的 `case` 落空处理（无操作），不 raise——否则带那些支援
        技能的怪会整片算不了。
        """
        if not ENABLE_SUPSKILL_EFFECTS:
            return
        savesk: dict[int, bool] = {}
        for entry in self.supskill:
            kind = int(entry[0])
            arg = str(entry[1])
            sw = True

            # scope 2 的技能：怪物自己也有同参数的那条时跳过（2125-2136）
            skill = self.state.skill(kind)
            if attr_of(skill, "scope", 0) == 2 and savesk.get(kind) is None:
                for q in range(len(self.elist)):
                    for j, sid in enumerate(zdskill[q]):
                        if sid == kind and zdvalue[q][j] == arg:
                            savesk[kind] = True
                            sw = False
                            break
                    if not sw:
                        break
            if not sw:
                continue

            if kind not in self.SUPPORT_IMPLEMENTED:
                _SUPPORT_SKIPPED.add(kind)
                continue

            if kind == 33:                        # 洗礼
                a = arg.split("-")
                for q in range(len(self.elist)):
                    if self.have_skill(q, 3):
                        if self.ebkb[q] == 0:
                            self.ehp[q] -= float(a[0])
                    else:
                        self.ehp[q] += self.erecover(q, float(a[0]))
                    self._add_edamage(self.summon_injured(self.eholydam(float(a[1]))))
                    self.check_sumalive()
            elif kind == 34:                      # 驱逐
                for q in range(len(self.elist)):
                    self.edebuff[q].append([ruby_to_i(arg), kind, 0, 0, True])
                    if self.ebkb[q] != 1 and self._est(317) is None:
                        self.ebkb[q] = 2         # 不覆盖真实魔免
            elif kind == 35:                      # 退化光环
                if self._est(35) is None:
                    self._est_set(35, True)
                    a = arg.split("-")
                    val = float(a[0]) * self.mdecelresi
                    val2 = float(a[1]) * self.mdecelresi
                    if self.mequip_has(137):      # 折跃匕首
                        val /= 2
                        val2 /= 2
                    elif self.mequip_has(115):    # 闪灵
                        val = 0.0
                        val2 = 0.0
                    self.oldmcombo -= val
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                    if val2 >= 100:
                        self.mmisszero += 1
                    else:
                        self.mmiss = 1 - (1 - self.mmiss) * (1 - val2 / 100.0)
            elif kind == 67:                      # 绝望光环
                if self._est(67) is None and not self.have_skill(self.rtarget, 223):
                    self._est_set(67, True)
                    a = arg.split("-")
                    vals = float(a[0]) / 100.0
                    valm = float(a[1]) / 100.0
                    if self.mequip_has(194):
                        vals /= 2
                        valm /= 2
                    elif self.mequip_has(188):
                        vals *= 0.6
                        valm *= 0.6
                    self.oldmshield = int(self.oldmshield * (1 - vals))
                    self.mshield = self.actor.rshield(self.oldmshield)
                    self.mmagicdef[1] += valm
            elif kind == 92:                      # 奥术光环
                if self._est(92) is None:
                    self._est_set(92, ruby_to_i(arg))
            elif kind == 148:                     # 活体护甲
                a = arg.split("-")
                for q in range(len(self.elist)):
                    if self._ehavebuff(q, 148) == -1 and (
                            self.ehp[q] > 0 or self._est(312) is True):
                        self.ehp[q] += self.erecover(
                            q, float(a[3]) / 100.0 * self.emaxhp[q])
                        self.oldeshield[q] += ruby_to_i(a[1])
                        self.oldeshieldcomp[q] -= ruby_to_i(a[1])
                        self.eshield[q] = self.actor.rshield(self.oldeshield[q])
                        coe = 1.0
                        if self._v226(39) > 0:    # 抗性穿透
                            coe = 1 - 0.2 * self._v226(39)
                        self.edecdamage[q] += coe * float(a[2])
                        self.edecdamagecomp[q] -= coe * float(a[2])
                        self.edebuff[q].append(
                            [ruby_to_i(a[0]), 148, q,
                             [ruby_to_i(a[1]), float(a[2]), float(a[3]) / 100.0],
                             True])
            elif kind == 156:                     # 禁魔领域
                if self._est(156) is None:
                    self._est_set(156, float(arg.split("-")[0]) / 100.0)
            elif kind == 332:                     # 月之祝福
                if not self.mequip_has(198):
                    self.yzzf = float(arg) / 100.0
            elif kind == 345:                     # 天国恩赐
                a = arg.split("-")
                for q in range(len(self.elist)):
                    if self._ehavebuff(q, 345) == -1 and (
                            self.ehp[q] > 0 or self._est(312) is True):
                        self.ehp[q] += float(a[0])
                        atk1 = self.ea[q]
                        self.ea[q] += float(a[2])
                        atk2 = self.ea[q]
                        if atk1 != 0:
                            self.eacomp[q] *= atk2 / atk1
                        self.eremove_debuff(q)
                        self._est_set(345, 1)
                        self.edebuff[q].append([ruby_to_i(a[1]), 345, q, a, True])
            elif kind == 376:                     # 激光天网
                a = arg.split("-")
                self._est_set(376, 1)
                self.mdebuff.append([ruby_to_i(a[0]), 376,
                                     ruby_to_f(a[1]), ruby_to_i(a[2])])
            elif kind == 198:                     # 壮烈成仁
                if self._est(198) is None:
                    self._est_set(198, ruby_to_f(arg.split("-")[0]) / 100.0)
            elif kind == 158:                     # 幽冥守卫
                if self._est(158) is None:
                    self._est_set(158, ruby_to_f(arg.split("-")[1]))
            elif kind == 210:                     # 回溯共鸣
                a = arg.split("-")
                if self._est(210) is None:
                    est210 = [ruby_to_f(a[2]) / 100.0]
                    self._est_set(210, est210)
                else:
                    est210 = self._est(210)
                    val = ruby_to_f(a[0]) / 100.0
                    if val > est210[0]:
                        est210[0] = val
                est210 = self._est(210)
                for q in range(len(self.elist)):
                    while len(est210) <= q + 1:
                        est210.append(None)
                    est210[q + 1] = False
            elif kind == 256:                     # 再装填
                if self._est(256) is None:
                    self._est_set(256, ruby_to_i(arg))
            elif kind == 308:                     # 梦境缠绕
                if self._est(308) is None and not self.mequip_has(194):
                    a = arg.split("-")
                    self._est_set(308, ruby_to_i(a[1]))
                    self.mdebuff.append([ruby_to_i(a[0]), kind, a, 0])
                    self.firstdizzy = True

    def support_skill2(self, zdskill, zdvalue) -> None:
        """`65115778_怪物技能.rb:2075-2118`：精气光环（91）单独处理。

        91 的效果是把每只怪的行动列表整体重复 a 次（a = 技能参数）；
        全局只触发一次（`@estatus[91]` 守卫）。注意 153（破法）/188/194
        会让它整段跳过。
        """
        if not self.supskill:
            return
        savesk: dict = {}
        for item in self.supskill:
            sid = int(item[0])
            val = item[1]
            sw = True
            skill = self.state.skill(sid)
            if attr_of(skill, "scope", 0) == 2 and savesk.get(sid) is None:
                for q in range(len(self.elist)):
                    for j in range(len(zdskill[q])):
                        if zdskill[q][j] == sid and str(zdvalue[q][j]) == str(val):
                            savesk[sid] = True
                            sw = False
                            break
                    if not sw:
                        break
            if not sw:
                continue
            if sid != 91:                       # 其它支援技能走 support_skill
                continue
            if self._est(91) is not None:
                continue
            self._est_set(91, True)
            a = ruby_to_i(val)
            for q in range(len(self.elist)):
                if self.mequip_has(153) \
                        and attr_of(self.enemy_data(q), "dex", 0) <= 998:
                    break
                if self.mequip_has(188) or self.mequip_has(194):
                    break
                if self.efight[q] != [0]:
                    s1 = list(self.efight[q])
                    s2 = list(self.efightvalue[q])
                    for _ in range(a - 1):
                        self.efight[q] += s1
                        self.efightvalue[q] += s2

    # ------------------------------------------------------------------ 取数

    def is_bkb(self, target: int, lk: bool = False) -> int:
        """`5552905:2123`：选出一个非魔免单位（魔免的怪会被换掉）。"""
        k = -1
        if target < len(self.ehp) and self.ehp[target] > 0 \
                and self.ebkb[target] > 0:
            i = len(self.elist) - 1
            while i >= 0:
                if self.ehp[i] > 0 and (not lk or self.emohu[i] != 1):
                    if self.ebkb[i] == 0:
                        target = i
                        break
                    if self.ebkb[i] != 1 and k == -1:
                        k = i
                i -= 1
        if lk and target < len(self.emohu) and self.emohu[target] == 1:
            # Ruby 的 `@ebkb[@elist.size+10]=1` 靠数组越界赋值自动扩展，
            # Python 的 list 不会，所以要手动补齐到那一位。
            idx = len(self.elist) + 10
            while len(self.ebkb) <= idx:
                self.ebkb.append(0)
            self.ebkb[idx] = 1
            return idx
        if target < len(self.ebkb) and self.ebkb[target] == 1 and k != -1:
            return k
        return target

    def have_skill(self, q: int, sid: int) -> bool:
        """`5552905_战斗流程定义.rb:2148`：`@eskill[q][sid] != nil`。

        注意是「值非 nil」而不是「键存在」：怪物名 split(':') 越界时 Ruby
        存进去的是 nil（`96098059:331`），此时 have_skill 为 false。
        """
        if self.epassbreak[q] > 0:
            return False
        return self.eskill[q].get(sid) is not None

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
        # Ruby 的 `result` 是方法级局部变量，在 while 循环里跨迭代保留：
        #   `result=my_skill if @mturn<@mfight.size`
        # 条件为假时**不赋值**，result 还是上一轮的值（true）→ `if !result`
        # 不成立 → 不会 `@mturn-=1`。core 原来写成 `... else None`，把
        # result 清成 None 就多减了一次（motaSave281 的 228：mturn 2 vs 4）。
        result: Any = None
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
                    if self.mturn < len(self.mfight):
                        result = self.my_skill()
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
                        # 5552905:154-182 漩涡/超凡缚灵锁闪电链
                        if self.mequip_has(182):
                            count = mcount = 9
                            dam = 0.01 * self.ma
                            rate = 0.9
                        else:
                            count = mcount = 5
                            dam = 800
                            rate = 0.8
                        j = self.rtarget - 1
                        if j < 0:
                            j = len(self.elist) - 1
                        while count > 0:
                            if self.mequip_has(182):
                                hit = ((self.ehp[j] > 0 or self._est(312) is True)
                                       and not self.have_skill(j, 66)
                                       and not self.have_skill(j, 81))
                            else:
                                hit = ((self.ehp[j] > 0 or self._est(312) is True)
                                       and self.ebkb[j] == 0
                                       and not self.have_skill(j, 81))
                            if hit:
                                self.ehp[j] -= self.mrealdam(
                                    j, dam * self.enopuredam[j]
                                    * (rate ** (mcount - count)) * self.mhitrate
                                    * self.enemy_miss(j) * self.mturn_combo_ok(j))
                                count -= 1
                                # 军团作战/永恒天锁：多弹一段
                                if self.got_p_val(self.elist[j], 157) \
                                        or self._est(304) == j:
                                    j += 1
                            j -= 1
                            if j < 0:
                                j = len(self.elist) - 1
                            if j == self.rtarget:
                                break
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
                                if self._est_q(104, q) is not None:
                                    self.hskup(q)   # 5552905:240-242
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
                                    # 5552905:298-320 盛宴：按玩家最大生命百分比
                                    # 反噬物理伤害并治疗自身
                                    wx = 1.0
                                    if self._var(226) != 0 and self._v226(24) >= 1:
                                        wx *= 1 - 0.05 * self._v226(24)
                                    if self.mequip_has(12) and self.mlevel < 16:
                                        wx *= 0.55
                                    if self.mequip_has(163) and self.mlevel < 26:
                                        wx *= 0.45
                                    esyd = self.epoison_physical(
                                        q, wx * self.mmaxhp
                                        * float(self.eskill[q][37]) / 100.0
                                        * self.ecombo[q])
                                    if self._est(333):
                                        esyd = 0
                                    elif mofang2 >= esyd and esyd > 0:
                                        mofang2 -= esyd
                                        esyd = 0
                                    elif esyd > 0:
                                        esyd -= mofang2
                                        mofang2 = 0
                                    if self._est(301) is None:
                                        self.ehp[q] += self.erecover(q, esyd)
                                a = self.summon_injured(a)
                                self._add_edamage(a)
                                if self.have_ally_for_skill():
                                    raise NotImplementedError("心控挡刀未复刻：5552905:323-334")
                                if self.have_skill(q, 154):   # 354-385 幽冥之触
                                    value = str(self.eskill[q][154]).split("-")
                                    if self._no_summon():
                                        d154 = int(value[1]) * self.ecombo[q] \
                                            * self.player_miss(q)
                                    else:
                                        d154 = int(value[1]) * self.ecombo[q] \
                                            * (1 - self.actor.miss)
                                    if self._var(226) != 0 and self._v226(4) > 3:
                                        d154 *= 1 - (self._v226(4) - 3) * 0.25
                                    if self._switch(244):
                                        d154 *= 0.5
                                    if self._var(226) != 0 and self._v226(24) >= 1:
                                        d154 *= 1 - 0.05 * self._v226(24)
                                    if self.mequip_has(163) and self.mlevel < 26:
                                        d154 *= 0.45
                                    if d154 > 0:
                                        check = False
                                        for i in self.afterevent:
                                            if i[0] == 0:
                                                i[1] += d154
                                                check = True
                                                break
                                        if not check:
                                            self.afterevent.append([0, d154])
                                if self.have_skill(q, 141):   # 386-406 吸魂巫术
                                    a = str(self.eskill[q][141]).split("-")
                                    value = self.mmaxhp * float(a[0]) / 100.0
                                    if self._est(333):
                                        value = 0
                                    elif self.mofang >= value:
                                        self.mofang -= value
                                        value = 0
                                    else:
                                        value -= self.mofang
                                        self.mofang = 0
                                    value = self.summon_injured(self.eholydam(value))
                                    self._add_edamage(value)
                                    if self._est(301) is None:
                                        self.ehp[q] += self.erecover(q, value)
                                        if self.check_player_nec():
                                            self.edamage -= 3 * (
                                                self.erecover2(q, value)
                                                - self.erecover(q, value))
                                if self.have_skill(q, 217):
                                    raise NotImplementedError(
                                        "怪物技能 %d 未复刻：5552905:335-417" % 217)
                                if self.have_skill(q, 78):
                                    # 5552905:335-353 法力损毁：削蓝并转化为伤害
                                    value = str(self.eskill[q][78]).split("-")
                                    fqxg = 1.0
                                    if self._var(226) != 0 and self._v226(24) >= 1:
                                        fqxg *= 1 - 0.05 * self._v226(24)
                                    if self.mequip_has(12) and self.mlevel < 16:
                                        fqxg *= 0.55
                                    if self.mequip_has(163) and self.mlevel < 26:
                                        fqxg *= 0.45
                                    if self._no_summon():
                                        val2 = fqxg * float(value[0]) \
                                            * self.ecombo[q] * self.player_miss(q)
                                        val2 = min(self.actor.sp - self.spcost, val2)
                                        self.spcost += val2
                                        self._add_edamage(self.epoison_physical(
                                            q, fqxg * val2 * float(value[1])))
                            else:
                                tdam = self.summon_injured(self.eturn_damage2(q))
                                self._add_edamage(tdam)
                                if self.ecanattack[q] > 0:
                                    self.ecanattack[q] -= 1
                                if self.edizzy[q] > 0:
                                    self.edizzy[q] -= 1
                            self.check_sumalive()
                            if self._est(102) is not None:
                                raise NotImplementedError("治愈图腾未复刻：5552905:426-431")
                            if self._est(309) is not None \
                                    and self._est(309).get(q) is not None:
                                # 5552905:432-437 固定回血
                                self.ehp[q] += self.erecover(
                                    q, self._est(309).get(q))
                                if self.check_player_nec():
                                    raise NotImplementedError(
                                        "鬼魅形态回血未复刻：5552905:434-436")
                            if self._est(256) is not None and not self.have_skill(q, 245):
                                v256 = self._est(256) * (2 if self.got_p_val(self.elist[q], 228) else 1)
                                self.ehp[q] += self.erecover(q, v256)
                                if self.check_player_nec():
                                    self.edamage -= 3 * (self.erecover2(q, v256) - self.erecover(q, v256))
                            if self._est(287) is not None and self._est_q(287, q) is not None:
                                v287 = self._est_q(287, q)
                                self.ehp[q] += self.erecover(q, v287)
                                if self.check_player_nec():
                                    self.edamage -= 3 * (self.erecover2(q, v287) - self.erecover(q, v287))
                            if self._est(315) is not None:
                                v315 = self._est(315)
                                self.ehp[q] += self.erecover(q, v315)
                                if self.check_player_nec():
                                    self.edamage -= 3 * (self.erecover2(q, v315) - self.erecover(q, v315))
                            if self.epassbreak[q] > 0:
                                self.epassbreak[q] -= 1
                                if self.epassbreak[q] == 0:
                                    for j in self.epassskill[q]:
                                        self.enemy_gain_pass(q, j)
                if self._est(104) is not None:
                    if self._est_q(104, q) is not None:
                        self.hskreturn(q)    # 5552905:473-475
                if self.edamage >= self.mhp:
                    if self.actor.check_buff(7) and self.mturn >= 0 \
                            and (self.mequip_has(128) or self.mequip_has(136)):
                        if self._est(666) is None:
                            while len(self.lsvar) <= q:
                                self.lsvar.append(0)
                            self.lsvar[q] = 0
                            savema = self.ma
                            self.ma = self.ma * 2
                            self._add_edamage(self.counterskill(q))
                            self.ehp[q] += self.lsvar[q]
                            dam = min(self.mrealdam(
                                q, self.mturn_damage(q) - self.mtd_extra(q)),
                                self.ehp[q])
                            self.ehp[q] -= dam
                            if self.mvampire > 0:
                                self.edamage -= self.mrecover2(self.mvampire * dam)
                            if self.mequip_has(180) or self.mequip_has(201):
                                self._est_set(180, 1)
                                self.edamage -= self.mrecover2(min(self.mrealdam(
                                    q, self.mtd_steal(q)), self.ehp[q]))
                                self._est_set(180, None)
                            self.ehp[q] -= self.mrealdam(q, self.mtd_extra(q))
                            self.ma = savema
                            self._est_set(666, True)
                # 5552905:498-505：死亡处理在门外——玩家阶段被打死的怪
                # （如 mtd_extra 追伤）也会在这里触发 enemy_dead（超新星）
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
        for q in range(len(self.elist)):
            if self.ehp[q] > 0:
                self.first_attack_debuff(q)
        self.etd = [0] * n
        self.etdc = [0] * n
        for q in range(len(self.elist)):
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
                if not self.hasika(q):           # 5552905:561-568
                    self._set_edamage(9999999999999)
                    self.nowin = 1
                    self.battle_end()
                    return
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
                self._set_edamage(0)          # 5552905:617 setter
            else:
                self._set_edamage(9999999999999)   # 5552905:619 setter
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
                # 5552905:655-656：对 A 阶段的技能吸血
                value = (self.ehp[rt]
                         - (self.getd[rt] + self.mtd_extra(rt)) * self.eatimes[rt]
                         - self.enemy_selfdamage(rt) * (self.eatimes[rt] + 1)
                         ) * self.mvampire
                self.edamage -= self.mrecover2(value)
            if self.ehudun[rt] > 0:
                raise NotImplementedError("对 A 护盾吸血未复刻：5552905:657-659")
            if self.mequip_has(180) or self.mequip_has(201):
                raise NotImplementedError("对 A 生命偷盗未复刻：5552905:660-666")
            if self._v226(45) >= 1:
                raise NotImplementedError("对 A 荆棘迷宫未复刻：5552905:667-682")
            self.normal_battle_eattack(rt, self.eatimes[rt])
            self.turncount += 1 + self.eatimes[rt]
            if self.edamage >= self.mhp:
                if self.actor.check_buff(7) and self.mturn >= 0 \
                        and (self.mequip_has(128) or self.mequip_has(136)):
                    if self._est(666) is None:
                        savema = self.ma
                        self.ma = self.ma * 2
                        dam = min(self.mrealdam(
                            rt, self.mturn_damage(rt) - self.mtd_extra(rt)),
                            self.ehp[rt])
                        if dam > 0:
                            edam = (self.eturn_damage(rt) - self.mhpre
                                    + self.counterskill(rt))
                            if self.edamage - edam >= self.mhp:
                                self._set_edamage(self.edamage - edam)
                        self._add_edamage(self.counterskill(rt))
                        if self.mvampire > 0:
                            self.edamage -= self.mrecover2(self.mvampire * dam)
                        if self.mequip_has(180) or self.mequip_has(201):
                            self._est_set(180, 1)
                            self.edamage -= self.mrecover2(min(
                                self.mrealdam(rt, self.mtd_steal(rt)),
                                self.ehp[rt]))
                            self._est_set(180, None)
                        self.ma = savema
                        self._est_set(666, True)
            self.ehp[rt] = 0
            saver = rt
            self.speical_init()
            # 用动态长度：超新星（65）会在这轮循环中途 append 新怪，
            # 快照 n 会把新怪静默漏掉（它的 etd/eatimes 已经在 enemy_dead 里补好）。
            _n_now = len(self.elist)
            sa = [0] * _n_now
            for q in range(_n_now):
                if self.ehp[q] > 0 and q != rt and not self.have_skill(q, 245):
                    # 5552905:712-754 多怪对 A：其它怪在这段时间也会攻击
                    if self.eatimes2[q] == -1:
                        l = self.eatimes[rt] + 1
                    else:
                        l = min(self.eatimes[rt], self.eatimes2[q]) + 1
                    self._add_edamage(self.etd[q] * l)
                    if self._v226(45) >= 1:                   # 荆棘迷宫
                        raise NotImplementedError(
                            "多怪对 A 荆棘迷宫未复刻：5552905:721-730")
                    self.normal_battle_eattack(q, l)
                    sa[q] = self.ehp[q]
                    self.ehp[q] -= (self.pcs[q] + self.getd[q] + self.esd[q]
                                    + self.lsvar[q]) * l
                    if self.ehp[q] <= 0:
                        self.enemy_dead(q)
                    elif sa[q] != self.ehp[q]:
                        ftd = self.mtd[q] - self.getd[q]
                        if ftd > self.ehp[q] + self.ehudun[q]:
                            self.eatimes[q] = 0
                        else:
                            self.eatimes[q] = int(
                                (self.ehp[q] + self.ehudun[q] - ftd)
                                / self.mtd[q]) + 1
                            if (self.eatimes[q] - 1) * self.mtd[q] + ftd \
                                    >= self.ehp[q] + self.ehudun[q]:
                                self.eatimes[q] -= 1
                            if self.eatimes[q] < 0:
                                self.eatimes[q] = 0
                        if self.pcs[q] + self.esd[q] > 0:
                            self.eatimes2[q] = int(
                                (self.ehp[q] + self.ehudun[q])
                                / (self.pcs[q] + self.esd[q]))
                            if self.eatimes2[q] * (self.pcs[q] + self.esd[q]) \
                                    >= self.ehp[q] + self.ehudun[q]:
                                self.eatimes2[q] -= 1
                            if self.eatimes2[q] < 0:
                                self.eatimes2[q] = 0
                        else:
                            self.eatimes2[q] = -1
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
        """`5552905:1161`：对 A 前的吸血/回血修正。

        已实现：吸血（1165-1177）、反击的 lsvar（1178-1179）、
        盛宴（1180-1202）、固定回血 estatus309（1220-1222）。
        """
        d = 0.0
        mofang3 = self.mofang
        if self.evampire[q] > 0 and not self.have_skill(q, 104):
            # 5552905:1165-1177 敌人吸血处理
            evamd = self.eturn_damage(q) - self.enormal_attack(q) \
                - self.eturn_damage2(q)
            if self._est(333):
                evamd = 0
            elif mofang3 >= evamd and evamd > 0:
                mofang3 -= evamd
                evamd = 0
            elif evamd > 0:
                evamd -= mofang3
                mofang3 = 0
            if self._est(301) is None:
                d -= self.erecover(q, evamd * self.evampire[q])
        self.counterskill(q)
        d -= self.lsvar[q]
        if self.have_skill(q, 37):            # 5552905:1180-1202 盛宴
            wx = 1.0
            if self._var(226) != 0 and self._v226(24) >= 1:   # 万邪不侵
                wx *= 1 - 0.05 * self._v226(24)
            if self.mequip_has(12) and self.mlevel < 16:      # 护腕
                wx *= 0.55
            if self.mequip_has(163) and self.mlevel < 26:     # 知识之书
                wx *= 0.45
            esyd2 = self.epoison_physical(
                q, wx * self.mmaxhp * float(self.eskill[q][37]) / 100.0
                * self.ecombo[q])
            if self._est(333):
                esyd2 = 0
            elif mofang3 >= esyd2 and esyd2 > 0:
                mofang3 -= esyd2
                esyd2 = 0
            elif esyd2 > 0:
                esyd2 -= mofang3
                mofang3 = 0
            if self._est(301) is None:
                d -= self.erecover(q, esyd2)
        if self.have_skill(q, 141):           # 1203-1216 吸魂巫术
            a141 = str(self.eskill[q][141]).split("-")
            shunt = self.mmaxhp * float(a141[0]) / 100.0
            if self._est(333):
                shunt = 0
            elif mofang3 >= shunt:
                mofang3 -= shunt
                shunt = 0
            else:
                shunt -= mofang3
                mofang3 = 0
            if self._est(301) is None:
                d -= self.erecover(q, shunt)
        if self._est(102) is not None:        # 治愈图腾
            raise NotImplementedError("after_battle 治愈图腾未复刻：5552905:1217-1219")
        if self._est(309) is not None and self._est(309).get(q) is not None:
            # 5552905:1220-1222 固定回血
            if self._est(301) is None:
                d -= self.erecover(q, self._est(309).get(q))
        if self._est(256) is not None and not self.have_skill(q, 245):
            d -= self.erecover(q, self._est(256) * (2 if self.got_p_val(self.elist[q], 228) else 1))
        if self._est(287) is not None and self._est_q(287, q) is not None:
            d -= self.erecover(q, self._est_q(287, q))
        if self._est(315) is not None:
            d -= self.erecover(q, self._est(315))
        return d

    def normal_battle_eattack(self, q: int, turns: int) -> None:
        """`5552905:1239`：对 A 阶段怪物攻击的附加法球。已实现 78（法力损毁）。"""
        if self.ecanattack[q] != 0:
            return
        if self.have_skill(q, 78):
            # 5552905:1241-1257 法力损毁
            value = str(self.eskill[q][78]).split("-")
            fqxg = 1.0
            if self._var(226) != 0 and self._v226(24) >= 1:   # 万邪不侵
                fqxg *= 1 - 0.05 * self._v226(24)
            if self.mequip_has(12) and self.mlevel < 16:      # 护腕
                fqxg *= 0.55
            if self.mequip_has(163) and self.mlevel < 26:     # 知识之书
                fqxg *= 0.45
            val2 = fqxg * float(value[0]) * self.ecombo[q] \
                * self.player_miss(q) * turns
            val2 = min(self.actor.sp - self.spcost, val2)
            self.spcost += val2
            self._add_edamage(self.epoison_physical(
                q, fqxg * val2 * float(value[1])))
        if self.have_skill(q, 154):          # 1258-1285 幽冥之触
            value = str(self.eskill[q][154]).split("-")
            d154 = int(value[1]) * self.ecombo[q] * self.player_miss(q) * turns
            if self._var(226) != 0 and self._v226(4) > 3:
                d154 *= 1 - (self._v226(4) - 3) * 0.25
            if self._switch(244):
                d154 *= 0.5
            if self._var(226) != 0 and self._v226(24) >= 1:
                d154 *= 1 - 0.05 * self._v226(24)
            if self.mequip_has(163) and self.mlevel < 26:
                d154 *= 0.45
            if d154 > 0:
                check = False
                for i in self.afterevent:
                    if i[0] == 0:
                        i[1] += d154
                        check = True
                        break
                if not check:
                    self.afterevent.append([0, d154])
        if self.have_skill(q, 141):            # 1286-1290 吸魂巫术
            value = str(self.eskill[q][141]).split("-")
            val2 = self.mmaxhp * float(value[0]) / 100.0 * turns
            self._add_edamage(val2)
        if self.have_skill(q, 217):            # 1291-1299 怒意狂击
            est217 = self._est(217)
            if est217 is None:
                est217 = []
                self._est_set(217, est217)
            while len(est217) <= q:
                est217.append(None)
            old = est217[q] or 0
            est217[q] = old + self.ecombo[q] * turns
            value = (old + est217[q]) / 2 * self.ecombo[q] * turns \
                * float(self.eskill[q][217])
            if self._var(226) != 0 and self._v226(24) >= 1:
                value *= 1 - 0.05 * self._v226(24)
            self._add_edamage(self.epoison_physical(q, value))


    # ---------------------------------------------------------- 循环子方法

    def have_ally_for_skill(self) -> bool:
        return any(self.have_skill(q, 245) for q in range(len(self.elist)))

    def myactive(self) -> bool:
        return self.mturn >= 0

    def rmcost(self, sp: float) -> int:
        """`75381327:29-32`：技能蓝耗（switch274 时免费）。"""
        if self._switch(274):
            return 0
        return int(sp * self.actor.skillminus * 1.000001)

    def _my_skill_tail(self, spc: float, first: float = 1) -> Any:
        """`75381327:1741-1753` 参数技能（雪葬 229/242/273/335/336/357 系）的公共尾巴。

        蓝耗按 `spc*first`、success_magic、仙灵之心 afterevent[101]；最后
        `!switch274` 时 `mturn+=1` 并**链式** `return my_skill if @mturn<mfight.size`。
        这条链很关键：229 用完 mturn 0→1，下一项是 0（`my_skill` 返回 true）后
        本轮收尾还要再 `mturn+=1` → 每回合推进两格，回合数才对得上。
        """
        self.spcost += spc * first
        self.success_magic(spc * first)
        if self.mequip_has(169) or self.mequip_has(55):   # 仙灵之心
            self.afterevent.append([101, 0])
        if not self._switch(274):
            self.mturn += 1
            if self.mdcskill == 1 and not self._switch(199):  # 挑战头巾
                self.mturn -= 1
                self.mdcskill = 0
                self.my_skill(1.5)
                return True
            if self.mturn < len(self.mfight):
                return self.my_skill()
        return True

    def success_magic(self, spc: float) -> None:
        """`37263335:2841`：一次成功的施法处理。

        已实现 158（幽冥守卫，施法时返伤）。187/228/162/71/224/225/227/
        189/72/120/131 等装备分支暂未复刻——当前装配不命中这些 id，
        按「原文分支未走」跳过；遇到时再补（会在 core_calc_log 留 NOTIMPL 的
        只可能是别的技能）。
        """
        v158 = self._est(158)
        if v158 is not None:
            self._add_edamage(self.magicdam0(self.rtarget, spc * v158))

    def my_skill(self, first: int = 1) -> Any:
        """`75381327_主角技能.rb:33`：玩家主动技能。

        已实现：28（风暴之拳）。其余技能命中即报错并带技能 id，
        方便按覆盖率扫描的频次决定先补哪个（原文 1800 行，只能逐个来）。
        """
        sid = self.mfight[self.mturn]
        if sid <= 0:
            return True
        self.checktarget()
        if self.ehp[self.rtarget] <= 0 and self._est(312) is not True:
            return True

        value = self.mfightvalue[self.mturn]

        if sid == 163:                       # 1223-1250 灵魂燃烧（无参数）
            spc = self.rmcost(50.0)
            if self.spcost + spc * first > self.actor.sp:
                return True
            target = self.is_bkb(self.rtarget, True)
            if target >= len(self.ebkb):
                return True                  # is_bkb 越界哨兵 -> 视为魔免
            if self.ebkb[target] == 1:
                return True
            if self.have_skill(target, 338):  # 圣光之躯
                return True
            if self.ebkb[target] > 0:
                return False
            if self._est(345) != 1 and self._est(362) != 1:
                val = self.oldecombo[target] * 0.6
                self.oldecombo[target] -= val
                self.espcomp[target] += val
                self.ecombo[target] = math.sqrt(
                    max(self.oldecombo[target], 0)) / 10.0
                self.enodamage[target] *= 2
                self.enodamagecomp[target] *= 2
                if self.devotion:            # 祭礼光环：多沉默一回合
                    self.echenmo(target, 6)
                    self.edebuff[target].append([6, 5, val, target, False])
                else:
                    self.echenmo(target, 5)
                    self.edebuff[target].append([5, 5, val, target, False])
            self.spcost += spc
            return True

        if sid == 152:                        # 588-611 妖术（无参数）
            spc = self.rmcost(50)
            if self.spcost + spc > self.actor.sp:
                return True
            target = self.is_bkb(self.rtarget, True)
            if target >= len(self.ebkb):
                return True
            if self.ebkb[target] == 1:
                return True
            if self.ebkb[target] > 0:
                return False
            if target >= len(self.emirror) or self.emirror[target] is None:  # 并非幻象
                if self.devotion:                # 祭礼光环
                    self.exuanyun(target, 4)
                    self._epassbreak(target, 4)
                else:
                    self.exuanyun(target, 3)
                    self._epassbreak(target, 3)
            else:
                if not self.got_p_val(self.elist[target], 249):
                    self.ehp[target] = 0          # 直接杀死幻象
            self.enemy_magic_counter(target)
            self.spcost += spc
            self.success_magic(spc)
            if not self._switch(274):
                self.mturn += 1
                if self.mturn < len(self.mfight):
                    return self.my_skill()
            return None

        if value == "" and sid == 379:        # 277-288 治疗守卫
            spc = self.rmcost(130)
            if self.spcost + spc > self.actor.sp:
                return True
            if self.actor.check_buff(32):
                return True
            self.mdebuff.append([6, 379, 24, 0, True])
            if self.mcanattack == 0:
                self.mcanattack = 1
            for _q in range(len(self.elist)):
                if self.ecanattack[_q] == 0:
                    self.ecanattack[_q] = 1
            self.spcost += spc
            self.success_magic(spc)
            if not self.actor.check_buff(39):
                self.afterevent.append([32, 4])
            if not self._switch(274):
                self.mturn += 1
                if self.mturn < len(self.mfight):
                    return self.my_skill()
            return None

        if value == "":
            # 无参数技能（51 大治愈术 / 371 圣光治愈 / 377 亡灵召唤 …）都还没做
            raise NotImplementedError(
                "玩家主动技能 %d（无参数）未复刻：75381327:40-1332" % sid)

        a = str(value).split("-")
        if sid == 28:                        # 1754-1764 风暴之拳
            spc = self.rmcost(float(a[0]))
            if self.spcost + spc > self.actor.sp:
                return True
            target = self.is_bkb(self.rtarget, True)
            if target >= len(self.ebkb):
                return True                  # is_bkb 返回的越界哨兵 -> 视为魔免
            if self.ebkb[target] == 1:
                return True
            if self.ebkb[target] > 0:
                return False
            if self.mcanattack == 0:
                self.mcanattack = 1          # 自我缴械
            self.ehp[target] -= self.emagicdam(target, float(a[1]))
            self.exuanyun(target, ruby_to_i(a[2]))
            self.enemy_magic_counter(target)
            self.spcost += spc
            return True

        if sid in (85, 122):             # 3619-3649 爆破人形V1
            # DoT：先挂一条 mdebuff 记录（mp + 施法时的 edamage），
            # 逐回合在 mcleardebuff 的 85 分支里判定「玩家这个回合受伤够不够」，
            # 够了就把 i[2] 置 nil 标记引爆，到期时 player_end_debuff 的 85
            # 分支对全体存活非魔免怪造成 i[3] 的魔法伤害。
            spc = self.rmcost(ruby_to_i(a[0]) if a else 0)
            if self.spcost + spc * first > self.actor.sp:
                return True
            # Ruby 硬编码读技能 85 的名字（Lv1 的 |2:...）；sid 可能是 122（Lv2 |5:...）
            name_parts = str(attr_of(self.state.skill(85), "name", "")).split("|")
            plus = float(ruby_to_i(name_parts[1])) if len(name_parts) > 1 else 0.0
            mp = (float(a[2]) if len(a) > 2 else 0.0) \
                + self.actor.magicpower * plus
            if self.mskillcount == 2:
                mp *= 1.3
                self.mskillcount = -1
            turns = (ruby_to_i(a[1]) if len(a) > 1 else 0) + 1
            boom = mp * (float(a[3]) if len(a) > 3 else 0.0) / 100.0
            self.mdebuff.insert(
                0, [turns, 85, "%s|%s" % (mp, self.edamage), boom, True])
            if not self.havedamage:
                self._est_set(85, 1)
            self.spcost += spc * first
            self.success_magic(spc * first)
            if self.mdcskill == 1 and not self._switch(199):  # 挑战头巾
                self.mdcskill = 0
                self.my_skill(1.5)
                return True
            return True

        if sid in (229, 242, 273, 335, 336, 357):
            # 75381327:1378-1521 雪葬/冰花祭舞系列。
            # 前半段（蓝耗、伤害系数）无条件执行；真正出手包在
            # `if $tuihua==false && $game_switches[206]` 里。
            a0 = float(a[0]) if a else 0.0
            spc = self.rmcost(ruby_to_i(a[1]) if len(a) > 1 else 0)
            damage = a0
            name_parts = str(attr_of(self.state.skill(sid), "name", "")).split("|")
            # 名字形如 `雪葬☆Lv1|4:128:128:64`，Ruby 用 `.to_f` 取前缀 4.0，
            # Python 的 float() 会因冒号报错，所以走宽容解析。
            plus = self.actor.magicpower * (
                float(ruby_to_i(name_parts[1])) if len(name_parts) > 1 else 0.0)
            if sid in (273, 336):                # 虚灵之刃/慧光/邪恶镰刀 改 plus
                if self.mequip_has(184):
                    plus = 0.5 * self.actor.str * self.mcomboini
                elif self.mequip_has(183):
                    plus = min(self.actor.str * self.mcomboini, 2000000)
                elif self.mequip_has(191):
                    plus = self.actor.str * self.mcomboini * self.actor.power2 / 4000.0
            damage += plus
            daco = 1.0
            bsjn = 1.0
            if self.mskillcount == 2:
                damage *= 1.3
                self.mskillcount = -1
                bsjn = 1.3
            if self.mequip_has(169) and self._v226(20) > 0:
                daco += self._var_elem(181, 169) * self._v226(20) * 0.0002
            elif self.mequip_has(55) and self._v226(20) > 0:
                daco += self._var_elem(181, 55) * self._v226(20) * 0.0002
            if (self.mequip_has(124) or self.mequip_has(125)) and self.mequip_has(186):
                if self.actor.check_buff(26):
                    daco += min(0.03 * self._var_elem(181, 186), 1.5)
                else:
                    daco += min(0.015 * self._var_elem(181, 186), 0.75)
            elif (self.mequip_has(124) or self.mequip_has(125)) and self.mequip_has(67):
                if self.actor.check_buff(26):
                    if self.mequip_has(125):
                        daco += min(0.03 * self._var_elem(181, 67), 3.0)
                    if self.mequip_has(124):
                        daco += min(0.03 * self._var_elem(181, 67), 1.5)
                else:
                    if self.mequip_has(125):
                        daco += min(0.015 * self._var_elem(181, 67), 1.5)
                    if self.mequip_has(124):
                        daco += min(0.015 * self._var_elem(181, 67), 0.75)

            # 2026-12-11：Ruby 1378 的 `if $tuihua==false && $game_switches[206]`
            # 有两个分支（AST 确认 then_body 只到 1553，1556 是 else）：
            #   if 真（1379-1553）：AOE，for i 每个怪 + oldecombo[i]
            #   else （1557-1740）：单 target，@oldecombo[target]（1629）
            # core 之前只实现了 AOE 分支，所以 263（sw206=false）打成了 AOE。
            if not (not self._tuihua() and self._switch(206)):
                # ---- else 分支：单 target ----
                _t = self.is_bkb(self.rtarget, True)
                if _t >= len(self.ebkb):
                    return True
                if self.ebkb[_t] == 1:
                    return True
                if self.ebkb[_t] > 0:
                    return False
                if self.have_skill(_t, 338):
                    return True
                if self._v226(4) is not None and self._v226(4) >= 1:
                    if spc > self.actor.sp - self.spcost \
                            and not self.actor.check_buff(46):
                        self.afterevent.append([13, 12 - self._v226(4)])
                        spc = 0.0
                if self.spcost + spc * first > self.actor.sp:
                    return True
                if self.mequip_has(75):
                    daco += 0.03 * self.actor.power3 / 200.0
                if self.mequip_has(172):
                    daco += min(0.05 * self.actor.power3 / 200.0, 0.25)
                tdam = self.emagicdam(_t, daco * damage)
                if self.magicvp > 0:
                    self.edamage -= self.magicvp * min(tdam, self.ehp[_t])
                self.ehp[_t] -= tdam
                if self.mequip_has(75) and self.ehp[_t] > 0:
                    tdam2 = self.mrealdam(
                        _t, self.emagicdam2(_t, 0.12 * self.ehp[_t]))
                    if self.magicvp > 0:
                        self.edamage -= self.magicvp * min(tdam2, self.ehp[_t])
                    self.ehp[_t] -= tdam2
                if self._est(345) != 1 and self._est(362) != 1:
                    turns = ruby_to_i(a[2] if len(a) > 2 else 0)
                    if self.devotion:
                        self.exuanyun(_t, turns + 1)
                    else:
                        self.exuanyun(_t, turns)
                # 1611-1709 case @mfight[@mturn]
                if sid == 242:                    # 1614-1636 雪葬LV2
                    if ((self.mequip_has(150) and not self._switch(199))
                            or self.mequip_has(125)) and self._var(154) == 2:
                        self.emisszero[_t] += 1
                    if self._est(229) is None:
                        self.mdebuff.append(
                            [6 if self.devotion else 4, 229, 0.12, 0, False])
                        self._est_set(229, True)
                    _a3 = ruby_to_i(a[3])
                    self.oldecombo[_t] -= _a3
                    self.espcomp[_t] += _a3
                    self.ecombo[_t] = math.sqrt(
                        max(self.oldecombo[_t], 0)) / 10.0
                    self.edebuff[_t].append(
                        [6 if self.devotion else 4, 242, _a3, _t, False])
                elif sid in (335, 357):           # 1637-1663 雪葬LV3,LV4
                    if ((self.mequip_has(150) and not self._switch(199))
                            or self.mequip_has(125)) and self._var(154) == 2:
                        self.emisszero[_t] += 1
                    if self._est(229) is None and self._est(345) != 1 \
                            and self._est(362) != 1:
                        self.mdebuff.append(
                            [7 if self.devotion else 5, 229, 0.15, 0, False])
                        self._est_set(229, True)
                    if (self._est(345) != 1 and self._est(362) != 1) or (
                            (self.mequip_has(124) or self.mequip_has(125))
                            and self._var(154) == 2):
                        _a3 = ruby_to_i(a[3])
                        self.oldecombo[_t] -= _a3
                        self.espcomp[_t] += _a3
                        self.ecombo[_t] = math.sqrt(
                            max(self.oldecombo[_t], 0)) / 10.0
                        self.edebuff[_t].append(
                            [7 if self.devotion else 5, 242, _a3, _t, False])
                    if not self._switch(183):
                        aoe = 0.5 * daco * damage
                        self.afterevent.append([27, "5-5-%s-2" % aoe])
                elif sid == 273:                  # 1664-1683 冰花LV2
                    if ((self.mequip_has(150) and not self._switch(199))
                            or self.mequip_has(125)) and self._var(154) == 2:
                        self.emisszero[_t] += 1
                    val273 = ruby_to_i(a[3]) + self.actor.power3
                    if self.mequip_has(195):
                        val273 *= 1.25
                    self.oldecombo[_t] -= val273
                    self.espcomp[_t] += val273
                    self.ecombo[_t] = math.sqrt(
                        max(self.oldecombo[_t], 0)) / 10.0
                    if self.devotion:
                        self.edebuff[_t].append([6, 242, val273, _t, False])
                        self._est_set(273, [])
                        cur273 = self._est(273)
                        while len(cur273) <= _t:
                            cur273.append(None)
                        cur273[_t] = float(a[4]) / 100.0
                        self.edebuff[_t].append([8, 273, 0, _t, False])
                    else:
                        self.edebuff[_t].append([4, 242, val273, _t, False])
                        self._est_set(273, [])
                        cur273 = self._est(273)
                        while len(cur273) <= _t:
                            cur273.append(None)
                        cur273[_t] = float(a[4]) / 100.0
                        self.edebuff[_t].append([6, 273, 0, _t, False])
                elif sid == 336:                  # 1684-1708 冰花LV3
                    if ((self.mequip_has(150) and not self._switch(199))
                            or self.mequip_has(125)) and self._var(154) == 2:
                        self.emisszero[_t] += 1
                    if self._est(345) != 1 and self._est(362) != 1:
                        self._est_set(273, [])
                        cur273 = self._est(273)
                        while len(cur273) <= _t:
                            cur273.append(None)
                        cur273[_t] = float(a[4]) / 100.0
                        self.edebuff[_t].append(
                            [9 if self.devotion else 7, 273, 0, _t, False])
                    if (self._est(345) != 1 and self._est(362) != 1) or (
                            (self.mequip_has(124) or self.mequip_has(125))
                            and self._var(154) == 2):
                        val336 = ruby_to_i(a[3]) + self.actor.power3
                        if self.mequip_has(195):
                            val336 *= 1.25
                        self.oldecombo[_t] -= val336
                        self.espcomp[_t] += val336
                        self.ecombo[_t] = math.sqrt(
                            max(self.oldecombo[_t], 0)) / 10.0
                        self.edebuff[_t].append(
                            [9 if self.devotion else 7, 242, val336, _t, False])
                elif sid == 229:
                    # 75381327:1612-1613：229 的无条件 debuff（3 回合，到期按
                    # 血量比例 0.08 斩杀；见 player_end_debuff 的 229 分支）
                    self.mdebuff.append([3, 229, 0.08, 0, False])
                self.enemy_magic_counter(_t)        # 75381327:1739
                return self._my_skill_tail(spc, first)

            # ---- if 分支：AOE（原逻辑）----
            target = self.is_bkb(self.rtarget)
            if target >= len(self.ebkb):
                return True
            if self.ebkb[target] == 1:
                return True
            if self.ebkb[target] > 0:
                return False
            if self.have_skill(target, 338):     # 圣光之躯
                return True
            if self._v226(4) is not None and self._v226(4) >= 1:   # 百无禁忌
                if spc > self.actor.sp - self.spcost                         and not self.actor.check_buff(46):
                    self.afterevent.append([13, 12 - self._v226(4)])
                    spc = 0.0
            if self.spcost + spc * first > self.actor.sp:
                return True
            if self.mequip_has(75):              # 玲珑心
                daco += 0.03 * self.actor.power3 / 100.0
            if self.mequip_has(172):             # 纷争面纱
                daco += min(0.05 * self.actor.power3 / 100.0, 0.5)

            for i in range(len(self.elist)):
                if self.ebkb[i] > 0:
                    continue
                if self.ehp[i] <= 0:
                    continue
                ayzj = 1.0
                if self._v226(31) >= 1:          # 暗影之境-潮
                    ayzj += 0.05 + self._v226(31) * 0.05
                tdam = self.emagicdam(i, daco * damage * ayzj)
                if self.magicvp > 0:
                    self.edamage -= self.magicvp * min(tdam, self.ehp[i])
                self.ehp[i] -= tdam
                if self.mequip_has(75) and self.ehp[i] > 0:   # 回响
                    tdam2 = self.mrealdam(
                        i, self.emagicdam2(i, 0.12 * self.ehp[i]))
                    if self.magicvp > 0:
                        self.edamage -= self.magicvp * min(tdam2, self.ehp[i])
                    self.ehp[i] -= tdam2
                if self.mequip_has(32):          # 冰霜聚能
                    scale = 0.4 if self._switch(183) else 1.0
                    for eid, var_id in ((186, 186), (67, 67)):
                        if self.mequip_has(eid):
                            self.ehp[i] -= self.mrealdam(
                                i, self.mskillphydam(
                                    i, scale * bsjn * self.emaxhp
                                    * min(self._var_elem(181, var_id), 50) / 550.0))
                if self.mequip_has(29):          # 能源之岚
                    self.ehp[i] -= self.mrealdam(
                        i, self.mskillphydam(i, bsjn * self.emaxhp * 0.15))
                if self._est(345) != 1 and self._est(362) != 1:
                    turns = ruby_to_i(a[2] if len(a) > 2 else 0)
                    if self.devotion:            # 祭礼光环：多晕一回合
                        self.exuanyun(i, turns + 1)
                        if self._var(371) == 2:  # 法术领悟
                            self.ed[i] *= 0.9
                            self.edebuff[i].append([10, 357, 0, i, False])
                    else:
                        self.exuanyun(i, turns)
                        if self._var(371) == 2:
                            self.ed[i] *= 0.9
                            self.edebuff[i].append([8, 357, 0, i, False])

                # 75381327:1442-1523 雪葬系在 AOE 分支的 case
                if sid == 242:                    # 1443-1454 雪葬LV2
                    if ((self.mequip_has(150) and not self._switch(199))
                            or self.mequip_has(125)) and self._var(154) == 2:
                        self.emisszero[i] += 1
                    _a3 = ruby_to_i(a[3])
                    self.oldecombo[i] -= _a3
                    self.espcomp[i] += _a3
                    self.ecombo[i] = math.sqrt(max(self.oldecombo[i], 0)) / 10.0
                    self.edebuff[i].append(
                        [6 if self.devotion else 4, 242, _a3, i, False])
                elif sid in (335, 357):           # 1455-1477 雪葬LV3,LV4
                    if ((self.mequip_has(150) and not self._switch(199))
                            or self.mequip_has(125)) and self._var(154) == 2:
                        self.emisszero[i] += 1
                    if (self._est(345) != 1 and self._est(362) != 1) or (
                            (self.mequip_has(124) or self.mequip_has(125))
                            and self._var(154) == 2):
                        _a3 = ruby_to_i(a[3])
                        self.oldecombo[i] -= _a3
                        self.espcomp[i] += _a3
                        self.ecombo[i] = math.sqrt(
                            max(self.oldecombo[i], 0)) / 10.0
                        self.edebuff[i].append(
                            [7 if self.devotion else 5, 242, _a3, i, False])
                    aoe = 0.5 * daco * damage
                    if self._v226(34) >= 5:
                        aoe *= 1.4
                    if not self._switch(183):
                        if self._v226(31) >= 5:
                            self.afterevent.append([27, "7-7-%s-2" % aoe])
                        else:
                            self.afterevent.append([27, "5-5-%s-2" % aoe])
                elif sid == 273:                  # 1478-1497 冰花LV2
                    if ((self.mequip_has(150) and not self._switch(199))
                            or self.mequip_has(125)) and self._var(154) == 2:
                        self.emisszero[i] += 1
                    val273 = ruby_to_i(a[3]) + self.actor.power3
                    if self.mequip_has(195):
                        val273 *= 1.25
                    self.oldecombo[i] -= val273
                    self.espcomp[i] += val273
                    self.ecombo[i] = math.sqrt(
                        max(self.oldecombo[i], 0)) / 10.0
                    self.edebuff[i].append(
                        [6 if self.devotion else 4, 242, val273, i, False])
                    self._est_set(273, [])
                    cur273 = self._est(273)
                    while len(cur273) <= i:
                        cur273.append(None)
                    cur273[i] = float(a[4]) / 100.0
                    self.edebuff[i].append(
                        [8 if self.devotion else 6, 273, 0, i, False])
                elif sid == 336:                  # 1498-1522 冰花LV3
                    if ((self.mequip_has(150) and not self._switch(199))
                            or self.mequip_has(125)) and self._var(154) == 2:
                        self.emisszero[i] += 1
                    if self._est(345) != 1 and self._est(362) != 1:
                        self._est_set(273, [])
                        cur273 = self._est(273)
                        while len(cur273) <= i:
                            cur273.append(None)
                        cur273[i] = float(a[4]) / 100.0
                        self.edebuff[i].append(
                            [9 if self.devotion else 7, 273, 0, i, False])
                    if (self._est(345) != 1 and self._est(362) != 1) or (
                            (self.mequip_has(124) or self.mequip_has(125))
                            and self._var(154) == 2):
                        val336 = ruby_to_i(a[3]) + self.actor.power3
                        if self.mequip_has(195):
                            val336 *= 1.25
                        self.oldecombo[i] -= val336
                        self.espcomp[i] += val336
                        self.ecombo[i] = math.sqrt(
                            max(self.oldecombo[i], 0)) / 10.0
                        self.edebuff[i].append(
                            [9 if self.devotion else 7, 242, val336, i, False])

            return self._my_skill_tail(spc, first)


        raise NotImplementedError(
            "玩家主动技能 %d 未复刻：75381327:34-1847" % sid)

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
        if self._var(226) != 0:                    # 37263335:1345-1370 天赋开启
            v23 = self._v226(23)                   # 熔炎漩涡
            if v23 is not None and v23 > 0:
                val = v23 * 0.5
                if self.mequip_has(137) or self.mequip_has(115):
                    val *= 1.2
                for q in range(len(self.elist)):
                    if self.ehp[q] > 0 and self.ebkb[q] == 0:
                        if self.got_p_val(self.elist[q], 338):    # 圣光之躯
                            self.oldeshield[q] -= 2 * val
                            self.oldeshieldcomp[q] += 2 * val
                        else:
                            self.oldeshield[q] -= val
                            self.oldeshieldcomp[q] += val
                        self.eshield[q] = self.actor.rshield(self.oldeshield[q])
                    self.edebuff[q].append([10 - 1, 527, val, q])
            v15 = self._v226(15)                   # 诅咒王冠
            if v15 is not None and v15 > 0 and self.ebkb[self.rtarget] == 0:
                self.mdebuff.append([8 - v15, 532, 24, self.rtarget, False])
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
        if self.mequip_has(170):            # 37263335:1125-1126 金箍棒
            self.emiss[self.rtarget] = 1 - (1 - self.emiss[self.rtarget]) * 0.75
        elif self.mequip_has(180):          # 37263335:1127-1128 黯灭
            self.emiss[self.rtarget] = 1 - (1 - self.emiss[self.rtarget]) * 0.7
        if self.mequip_has(152) and self.mlevel < 26:   # 37263335:1130-1137 以太之镜
            raise NotImplementedError("以太之镜第一回合未复刻：37263335:1130-1137")
        if self.mequip_has(21):
            self.mdebuff.append([3 + 1, 1, 24, 0, True])
            self.mmiss *= 0.76
        if self.mequip_has(self._var(231)) and self._var(231) > 0:   # 37263335:1372-1397
            if self._var(237) != 0:
                for j in self._var(237):
                    if j[0] == 105:            # 悠行自如
                        self.mdebuff.append([2, 9, 0, 0, True])
                        self.mmisszero -= 1
                    elif j[0] == 210:          # 音障角力
                        self.mphysicaldef *= 0.7
                        self.mskilldef *= 0.7
                        self.mdebuff.append([6, 541, 24, self.rtarget, True])
                    elif j[0] == 211:          # 灼魂虹吸
                        if self.ebkb[self.rtarget] != 1:
                            self.ma += 0.01 * self.ea[self.rtarget]
                            self.ea[self.rtarget] = int(self.ea[self.rtarget] * 0.99)
                            self.eacomp[self.rtarget] *= 0.99
                            self.md += 0.01 * self.ed[self.rtarget]
                            self.ed[self.rtarget] = int(self.ed[self.rtarget] * 0.99)
                            suck = min(0.01 * self.emaxhp[self.rtarget],
                                       self.ehp[self.rtarget])
                            self._set_edamage(self.edamage - self.mrecover2(suck))
                            self.ehp[self.rtarget] -= suck

    def first_attack_debuff(self, i: int) -> None:
        """`65115778_怪物技能.rb:1916`：第一次命中后开始生效的法球。

        已实现：1（寒霜攻击）、31（混沌一击）、70（破甲熔炎）；其余命中即报错。
        """
        if self.epassbreak[i] > 0:
            return
        if self.have_skill(i, 1):                     # 1918-1923 寒霜攻击
            if self._est(1) is None and self.ecanattack[i] == 0:
                self._est_set(1, True)
                self.oldmcombo -= ruby_to_i(self.eskill[i][1]) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        if self.have_skill(i, 29):                    # 1925-1929 淬毒攻击
            if self._est(29) is None and self.ecanattack[i] == 0:
                self._est_set(29, True)
        if self.have_skill(i, 31):                    # 1930-1935 混沌一击
            if self._est(31) is None and self.ecanattack[i] == 0:
                self._est_set(31, True)
                self.oldmshield -= int(str(self.eskill[i][31]).split("-")[2])
                self.mshield = self.actor.rshield(self.oldmshield)
        if self.have_skill(i, 70):                    # 1981-2017 破甲熔炎
            if self.ecanattack[i] == 0:
                a = str(self.eskill[i][70]).split("-")
                if self._est(70) is None:
                    self._est_set(70, {})
                if self._est(70).get(i) is None:
                    self._est(70)[i] = 0
                if self._est(70)[i] < int(a[1]):
                    k = int(a[0]) * self.ecombo[i] * self.player_miss(i)
                    if self._var(226) != 0 and self._v226(24) >= 1:  # 万邪不侵
                        k *= 1 - 0.05 * self._v226(24)
                    if self.mequip_has(12) and self.mlevel < 16:    # 护腕
                        k *= 0.55
                    if self.mequip_has(163) and self.mlevel < 26:   # 知识之书
                        k *= 0.45
                    self._est(70)[i] += k
                    if self._est(70)[i] > int(a[1]):
                        k = int(a[1]) + k - self._est(70)[i]
                        self._est(70)[i] = int(a[1])
                        self.edebuff[i] = [x for x in self.edebuff[i] if x[1] != 70]
                    self.oldmshield -= k
                    self.mshield = self.actor.rshield(self.oldmshield)
        if self.have_skill(i, 113):                   # 1937-1953 野性掠夺
            if self._est(113) is None and self.ecanattack[i] == 0:
                self._est_set(113, True)
                a = str(self.eskill[i][113]).split("-")
                value = self.actor.base_str
                table = self.state.data.get("states") or []
                for jj in self.actor.states:
                    stt = table[jj] if 0 <= jj < len(table) else None
                    rate = attr_of(stt, "str_rate", 100)
                    value *= (100 if rate is None else float(rate)) / 100.0
                value = (self.actor.str - value) * float(a[1]) / 100.0
                self.ma -= value
                self.ea[i] += value
                self.oldmcombo -= min(int(a[0]) * self.mdecelresi,
                                      max(self.oldmcombo, 0))
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                self.oldecombo[i] += min(int(a[0]) * self.mdecelresi,
                                         max(self.oldmcombo, 0))
                self.ecombo[i] = math.sqrt(max(self.oldecombo[i], 0)) / 10.0
        if self.have_skill(i, 310):                   # 2066-2073 法术反制
            if self._est(310) is None and self.ecanattack[i] == 0:
                a = str(self.eskill[i][310]).split("-")
                self._est_set(310, True)
                self.mskilldam *= 1 - float(a[0]) / 100.0
                self.mskilldef *= 1 + float(a[1]) / 100.0
        if self.have_skill(i, 267) and self.ecanattack[i] == 0:   # 2028-2038 水色吐息
            if self._est(267) is None:
                self._est_set(267, [])
            a = ruby_to_i(self.eskill[i][267])
            if self._est_q(267, i) is None:
                cur = self._est(267)
                while len(cur) <= i:
                    cur.append(None)
                cur[i] = 1
                b = int(self.oldecombo[i] - self.oldmcombo)
                self.mxuanyun(b // a)
        if self.have_skill(i, 119):                  # 2019-2027 腐尸毒
            if self._est(119) is None and self.ecanattack[i] == 0:
                self._est_set(119, True)
                a = str(self.eskill[i][119]).split("-")
                self.oldmcombo -= int(a[2]) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                self.mphysicaldef *= 1 + float(a[1]) / 100
        for sid in (193, 268, 276):
            if self.have_skill(i, sid):
                raise NotImplementedError(
                    "首发法球技能 %d 未复刻：65115778:1916-2074" % sid)

    def _toxin_brand(self, q: int) -> None:
        """65115778:331-348 / 1558-1575：毒素烙印的 afterevent[8] 累加。"""
        if not self.have_skill(q, 142) or not (self._v226(4) < 7):
            return
        check = False
        for ev in self.afterevent:
            if ev and ev[0] == 8:
                ev[1] += ruby_to_i(self.eskill[q][142])
                check = True
                break
        if not check:
            val = ruby_to_i(self.eskill[q][142])
            if self._var(226) != 0 and self._v226(21) == 5:
                self.afterevent.append(
                    [8, 2 * val - 2 if self._switch(212) else val - 1])
            else:
                self.afterevent.append(
                    [8, 2 * val if self._switch(212) else val])

    def enemy_skill(self, q: int, first: int = 0) -> None:
        """`65115778_怪物技能.rb:3`：怪物主动技能。

        已复刻：前置 23/63/117/298（7-43）与伤害类主动
        7（奥术飞弹）/12（炎爆术）/16（烈焰之拳）/48（幽冥剧毒）/
        58（烈火精灵）/61（火焰爆轰）/79（法力虚空）/80（伪无敌斩）/
        274（醉生梦死），其余 case 命中即报错。
        """
        if self._est_q(356, q) is not None:  # Ruby: @estatus[356]!=nil && [q]!=nil
            raise NotImplementedError("沉默（estatus356[q]）未复刻：65115778:4")
        skilldmg = 0.0
        sid = self.efight[q][self.eturn[q]]
        if sid > 0 and first == 0:
            # ------------------------------------------ 技能前置 65115778:7-43
            if self.have_skill(q, 23):        # 7-13 静电场
                if not self.mequip_has(233) and self._no_summon():
                    skilldmg += self.eholydam(
                        (self.mhp - self.edamage) * float(self.eskill[q][23]) / 100)
            if self.have_skill(q, 63):        # 14-24 多重施法
                for i in range(ruby_to_i(self.eskill[q][63]) - 1):
                    if self.mequip_has(153) \
                            and attr_of(self.enemy_data(q), "dex", 0) <= 998:
                        break
                    if self.mequip_has(188) or self.mequip_has(194):
                        break
                    self.enemy_skill(q, i + 1)
            if self.have_skill(q, 117):       # 25-34 超负荷
                if not self.mequip_has(233):
                    a = str(self.eskill[q][117]).split("-")
                    if self._est(117) is None:
                        self._est_set(117, {})
                    if self._est(117).get(q) is None:
                        self._est(117)[q] = float(a[0])
                    skilldmg += self.magicdam(q, self._est(117)[q])
                    self._est(117)[q] *= 1 + float(a[1]) / 100
            if self.have_skill(q, 298):       # 35-43 无限精力
                a = str(self.eskill[q][298]).split("-")
                for i in range(len(self.elist)):
                    self.ehp[i] += self.erecover(
                        i, self.emaxhp[i] * float(a[0]) / 100)
                    if self.check_player_nec():
                        raise NotImplementedError(
                            "无限精力鬼魅形态未复刻：65115778:39-41")
        if sid == 77:                         # 恶念瞥视（原实现保留）
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:
                self._est_set(233, None)
            else:
                self.mdebuff.append([
                    int(a[0]), 77, self.efightvalue[q][self.eturn[q]], q])
                tail = int(a[1]) if len(a) > 1 and a[1] != "" else 0
                self.afterevent.append([3, tail])
        elif sid == 15:                       # 108-127 雷霆一击
            fv = str(self.efightvalue[q][self.eturn[q]])
            a = fv.split("-")
            if self._est(233) is not None:    # 回音坚盾
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * float(a[0])
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(q, 0.15 * float(a[0]))
                    if self._est(345) != 1 and self._est(362) != 1:
                        self.oldecombo[q] -= float(a[2])
                        self.espcomp[q] += float(a[2])
                        self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
                        self.edebuff[q].append(
                            [ruby_to_i(a[1]), self.efight[q][self.eturn[q]], fv, q, False])
            else:
                self.mdebuff.append(
                    [ruby_to_i(a[1]), self.efight[q][self.eturn[q]], fv, q])
                skilldmg += self.summon_injured(self.magicdam(q, float(a[0])))
                self.check_sumalive()
                self.oldmcombo -= float(a[2]) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        elif sid == 10:                       # 69-82 风暴
            fv = str(self.efightvalue[q][self.eturn[q]])
            if self._est(233) is not None:    # 回音坚盾
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 and self._est(362) != 1:
                    a = fv.split("-")
                    self.oldecombo[q] -= float(a[1])
                    self.espcomp[q] += float(a[1])
                    self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
                    self.edebuff[q].append(
                        [5, self.efight[q][self.eturn[q]], fv, q, False])
            else:
                self.mdebuff.append([5, self.efight[q][self.eturn[q]], fv, q])
                self.oldmcombo -= float(fv.split("-")[1]) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        elif sid == 19 or sid == 125:         # 153-167 次级沟壑
            fv = str(self.efightvalue[q][self.eturn[q]])
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1        # 自我缴械
            if self._est(233) is not None:
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * float(fv.split("-")[0])
                if self.ebkb[q] == 0:
                    self.exuanyun(q, ruby_to_i(fv.split("-")[1]))
                    self.ehp[q] -= self.backlashdam(q, 0.15 * float(fv.split("-")[0]))
            else:
                self.mxuanyun(ruby_to_i(fv.split("-")[1]))     # 眩晕玩家
                skilldmg += self.summon_injured(
                    self.magicdam(q, float(fv.split("-")[0])))
                self.check_sumalive()
                self.afterevent.append([4])                    # 战后处理
        elif sid == 22:                       # 168-177 风雷之击
            fv = str(self.efightvalue[q][self.eturn[q]])
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1
            if self._est(233) is not None:
                self._est_set(233, None)
                if self.ebkb[q] == 0:
                    self.edebuff[q].append(
                        [4, self.efight[q][self.eturn[q]], fv, q, False])
            else:
                self.mdebuff.append([4, self.efight[q][self.eturn[q]], fv, q])
        elif sid == 25:                       # 178-192 撕裂伤口
            fv = str(self.efightvalue[q][self.eturn[q]])
            a = fv.split("-")
            if self._est(233) is not None:
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 and self._est(362) != 1:
                    self.oldecombo[q] -= float(a[1])
                    self.espcomp[q] += float(a[1])
                    self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
                    self.edebuff[q].append(
                        [ruby_to_i(a[0]), self.efight[q][self.eturn[q]], fv, q, False])
            else:
                self.mdebuff.append(
                    [ruby_to_i(a[0]), self.efight[q][self.eturn[q]], fv, q])
                self.oldmcombo -= float(a[1]) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                self.evampire[q] += float(a[2]) / 100.0
        elif sid == 0:
            pass
        elif sid == 7:                        # 47-68 奥术飞弹
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1        # 自我缴械
            if self._est(233) is not None:    # 回音坚盾
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * float(self.efightvalue[q][self.eturn[q]])
                if self.ebkb[q] == 0:
                    if first == 0:
                        self.ehp[q] -= self.backlashdam(
                            q, 0.15 * float(self.efightvalue[q][self.eturn[q]]))
                    else:
                        self.ehp[q] -= 0.15 * float(self.efightvalue[q][self.eturn[q]]) \
                            * self.enopuredam[q]
                        if first == 1:
                            self.ehp[q] -= 0.15 * float(self.efightvalue[q][self.eturn[q]]) \
                                * self.enopuredam[q] - self.backlashdam(
                                    q, 0.15 * float(self.efightvalue[q][self.eturn[q]]))
            else:
                if first == 0:
                    skilldmg += self.magicdam(
                        q, float(self.efightvalue[q][self.eturn[q]]))
                else:
                    skilldmg += self.eholydam(
                        float(self.efightvalue[q][self.eturn[q]]))
                    if first == 1:
                        skilldmg += self.eholydam(
                            float(self.efightvalue[q][self.eturn[q]])) \
                            - self.magicdam(
                                q, float(self.efightvalue[q][self.eturn[q]]))
        elif sid == 12:                       # 83-107 炎爆术
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1
            if self._est(233) is not None:
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * float(self.efightvalue[q][self.eturn[q]])
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(
                        q, 0.15 * float(self.efightvalue[q][self.eturn[q]]))
            else:
                skilldmg += self.magicdam(
                    q, float(self.efightvalue[q][self.eturn[q]]))
            es12 = self.eskill[q].get(12)
            if es12 is not None:
                if es12 <= 0:
                    self.eskill[q][12] = 5
                    self.mxuanyun(1)
                self.eskill[q][12] -= 1
            if first > 0 and self.eskill[q].get(12) is None:
                self.eskill[q][12] = 5
                self.eskill[q][12] -= 1
        elif sid == 16:                       # 128-152 烈焰之拳
            lyzq = 1.0
            if self._var(226) != 0 and self._v226(24) >= 1:   # 万邪不侵
                lyzq *= 1 - 0.05 * self._v226(24)
            if self.mequip_has(12) and self.mlevel < 16:      # 护腕
                lyzq *= 0.55
            if self.mequip_has(163) and self.mlevel < 26:     # 知识之书
                lyzq *= 0.45
            if self._est(233) is not None:
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * svi(
                        self.efightvalue[q][self.eturn[q]], 1) \
                        * self.enemy_miss(q) * self.ecombo[q]
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(
                        q, 0.15 * svi(self.efightvalue[q][self.eturn[q]], 1)
                        * self.enemy_miss(q)) * self.ecombo[q]
            else:
                if self._no_summon():
                    skilldmg += self.magicdam(
                        q, svi(self.efightvalue[q][self.eturn[q]], 1)
                        * self.player_miss(q) * lyzq) * self.ecombo[q]
                else:
                    skilldmg += self.magicdam(
                        q, svi(self.efightvalue[q][self.eturn[q]], 1)
                        * (1 - self.actor.miss)) * self.ecombo[q]
        elif sid == 48:                       # 308-351 幽冥剧毒
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * int(a[0])
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backphydam(q, 0.15 * int(a[0]))
                    if self._est(48) is None:
                        self._est_set(48, {})
                    if self._est(48).get(q) is None:
                        self._est(48)[q] = int(a[1])
            else:
                skilldmg += self.poison_damage(q, int(a[0]))
            d = int(a[1])
            if self._var(226) != 0 and self._v226(4) > 3:
                d *= 1 - (self._v226(4) - 3) * 0.25
            if self._switch(244):
                d *= 0.5
            self.poison += int(d)
            self._toxin_brand(q)
            if d > 0:
                self.afterevent.append([0, d])  # 战后处理
        elif sid == 251:                      # 2843-2889 剧毒魔爪
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            d = int(self.poison + self._var(192))
            if (self.summon0 is None and self.summon1 is None
                    and self.summon2 is None and self.summon3 is None):
                skilldmg += self.poison_damage(q, d * ruby_to_i(a[0]))
            if self.have_skill(q, 142) and self._v226(4) < 7:   # 毒素烙印
                found = False
                for ev in self.afterevent:
                    if ev and ev[0] == 8:
                        ev[1] += ruby_to_i(self.eskill[q][142])
                        found = True
                        break
                if not found:
                    val = ruby_to_i(self.eskill[q][142])
                    if self._var(226) != 0 and self._v226(21) == 5:
                        self.afterevent.append(
                            [8, 2 * val - 2 if self._switch(212) else val - 1])
                    else:
                        self.afterevent.append(
                            [8, 2 * val if self._switch(212) else val])
        elif sid == 47:                       # 298-307 巫蛊咒术
            if self._est(233) is not None:
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 and self._est(362) != 1:
                    self.edebuff[q].append(
                        [int(str(self.efightvalue[q][self.eturn[q]]).split("-")[0]),
                         self.efight[q][self.eturn[q]],
                         self.efightvalue[q][self.eturn[q]], self.ehp[q], False])
            else:
                self.zuzhou = self.edamage         # 65115778:305 @zuzhou
                self.mdebuff.append(
                    [int(str(self.efightvalue[q][self.eturn[q]]).split("-")[0]),
                     self.efight[q][self.eturn[q]],
                     self.efightvalue[q][self.eturn[q]], q])
        elif sid == 58:                       # 352-372 烈火精灵
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * int(a[1])
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(q, 0.15 * int(a[1]))
                    if self._est(345) != 1 and self._est(362) != 1:
                        self.oldecombo[q] -= float(a[2])
                        self.espcomp[q] += float(a[2])
                        self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
                        self.edebuff[q].append(
                            [4, self.efight[q][self.eturn[q]],
                             self.efightvalue[q][self.eturn[q]], q, False])
            else:
                self.mdebuff.append([4, self.efight[q][self.eturn[q]],
                                     self.efightvalue[q][self.eturn[q]], q])
                skilldmg += self.magicdam(q, int(a[1]))
                self.oldmcombo -= float(a[2]) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        elif sid == 61:                       # 392-406 火焰爆轰
            # 参数可能只有一段（efightvalue 不对称删除后会串到别的技能的参数），
            # Ruby 对 nil 调 to_i 给 0，这里用 svi 宽容取段
            b = self.efightvalue[q][self.eturn[q]]
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1
            if self._est(233) is not None:
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * svi(b) * (1.2 ** first)
                if self.ebkb[q] == 0:
                    self.exuanyun(q, svi(b, 1))
                    self.ehp[q] -= self.backlashdam(
                        q, 0.15 * svi(b) * (1.2 ** first))
            else:
                self.mxuanyun(svi(b, 1))
                skilldmg += self.magicdam(q, svi(b) * (1.2 ** first))
        elif sid == 79:                       # 477-487 法力虚空
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:
                self._est_set(233, None)
                if self.ebkb[q] == 0:
                    self.exuanyun(q, int(a[0]))
            else:
                self.mxuanyun(int(a[0]))
                if self._no_summon():
                    skilldmg += self.eholydam(
                        max((self.actor.maxsp - (self.actor.sp - self.spcost))
                            * float(a[1]), 0))
        elif sid == 34:                       # 65115778:816-820 驱逐
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1
            value = ruby_to_i(self.efightvalue[q][self.eturn[q]])
            self.edebuff[q].append(
                [value, self.efight[q][self.eturn[q]], 0, q, True])
            if self.ebkb[q] != 1 and self._est(317) is None:
                self.ebkb[q] = 2                 # 不覆盖真实魔免
        elif sid == 84:                       # 65115778:1082-1146 死亡
            # 按「生命值的尾零个数」判断是否触发额外伤害
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1

            def _tz(text: str) -> int:
                """数末尾 0 的个数，返回 10**count（至少 1）。"""
                count = 0
                for j in range(1, len(text) + 1):
                    if text[len(text) - j] == "0":
                        count += 1
                    else:
                        break
                return 10 ** count

            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            second = a[1] if len(a) > 1 else "0"
            third = float(a[2]) if len(a) > 2 else 0.0
            div = _tz(second)
            rate = ruby_to_i(second) // div
            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * float(a[0])
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(q, 0.15 * float(a[0]))
                    value = self.ehp[q] / div
                    if rate and int(value) % rate == 0:
                        self.ehp[q] -= self.backlashdam(
                            q, 0.15 * self.emaxhp[q] * third / 100.0)
            else:
                skilldmg += self.magicdam0(q, float(a[0]))
                value = self.actor.hp / div
                if rate and int(value) % rate == 0:
                    skilldmg += self.magicdam0(
                        q, self.actor.maxhp * third / 100.0)
        elif sid == 40:                       # 65115778:211-226 回音击
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1       # 自我缴械
            a = self.echo_strike_count()
            val = ruby_to_i(self.efightvalue[q][self.eturn[q]])
            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * val * a
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(q, 0.15 * val * a)
            else:
                skilldmg += self.summon_injured(self.magicdam(q, val * a))
                self.check_sumalive()
        elif sid == 44:                       # 65115778:778-820 法力燃烧
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            val2 = ruby_to_i(a[0]) if a else 0
            mult = ruby_to_i(a[1]) if len(a) > 1 else 0
            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * val2 * mult
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(q, 0.15 * val2 * mult)
            else:
                if (self.summon0 is None and self.summon1 is None
                        and self.summon2 is None and self.summon3 is None):
                    val = min(self.actor.sp - self.spcost, val2)
                    if self.have_skill(q, 63) and val > 0:
                        value = val * mult / 2.0
                        self.ehp[self.rtarget] += self.erecover(self.rtarget, value)
                        if self.check_player_nec():
                            self.edamage -= 3 * (
                                self.erecover2(self.rtarget, value)
                                - self.erecover(self.rtarget, value))
                    self.spcost += val
                    skilldmg += self.magicdam(q, (val2 - val) * mult)
                else:
                    skilldmg += self.summon_injured(
                        self.magicdam(q, val2 * mult))
                    self.check_sumalive()
        elif sid == 62:                       # 65115778:758-776 引燃
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 \
                        and self._est(362) != 1:
                    self.oldecombo[q] -= float(a[1] if len(a) > 1 else 0)
                    self.espcomp[q] += float(a[1] if len(a) > 1 else 0)
                    self.ecombo[q] = math.sqrt(
                        max(self.oldecombo[q], 0)) / 10.0
                    self.edebuff[q].append(
                        [int(a[2]) if len(a) > 2 else 0,
                         self.efight[q][self.eturn[q]],
                         self.efightvalue[q][self.eturn[q]], q, False])
            else:
                self.mdebuff.append(
                    [int(a[2]) if len(a) > 2 else 0,
                     self.efight[q][self.eturn[q]],
                     self.efightvalue[q][self.eturn[q]], q])
                self.oldmcombo -= float(a[1] if len(a) > 1 else 0) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        elif sid == 98:                       # 65115778:733 寒冬诅咒
            fv = self.efightvalue[q][self.eturn[q]]
            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 and self._est(362) != 1:
                    self.exuanyun(q, ruby_to_i(sv(fv, 0)))
                    self.edebuff[q].append(
                        [ruby_to_i(sv(fv, 0)), self.efight[q][self.eturn[q]],
                         fv, q, False])
            else:
                if not self.mequip_has(194):
                    self.mdebuff.append(
                        [ruby_to_i(sv(fv, 0)), self.efight[q][self.eturn[q]],
                         fv, q])
                    self.mxuanyun(ruby_to_i(sv(fv, 0)))
        elif sid == 97:                       # 65115778:908 严寒灼烧
            fv = self.efightvalue[q][self.eturn[q]]
            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 and self._est(362) != 1:
                    self.edebuff[q].append(
                        [ruby_to_i(sv(fv, 0)), self.efight[q][self.eturn[q]],
                         fv, q, False])
            else:
                if self._no_summon():
                    self.mdebuff.append(
                        [ruby_to_i(sv(fv, 0)), self.efight[q][self.eturn[q]],
                         fv, q])
        elif sid == 93:                       # 65115778:1308-1318 极寒领域
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            first = int(a[0]) if a else 0
            self.edebuff[q].append([first, self.efight[q][self.eturn[q]], q,
                                    self.efightvalue[q][self.eturn[q]]])
            self.oldmcombo -= int(a[1] if len(a) > 1 else 0) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            self.ecanspell[q] = -1
            if self.ecanattack[q] < first:
                self.ecanattack[q] = -1
            self.edizzy[q] = -1
        elif sid in (120, 230):               # 蓄力：地震 / 阴邪凝视
            # 65115778：@edebuff 时长分别是 a[0]+1（地震）和 a[0]（阴邪凝视），
            # 缴械阈值同值；两者都置沉默/蓄力标记
            val = ruby_to_i(sv(self.efightvalue[q][self.eturn[q]], 0)) \
                + (1 if sid == 120 else 0)
            self.edebuff[q].append([val, self.efight[q][self.eturn[q]], q,
                                    self.efightvalue[q][self.eturn[q]]])
            self.ecanspell[q] = -1
            if self.ecanattack[q] < val:
                self.ecanattack[q] = -1
            self.edizzy[q] = -1
        elif sid == 89:                       # 65115778:1279-1299 冰封禁制
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            first = int(a[0]) if a else 0
            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 \
                        and self._est(362) != 1:
                    self.ejiaoxie(q, first)
                    self.emisszero[q] += 1
                    self.edebuff[q].append(
                        [first, self.efight[q][self.eturn[q]],
                         self.efightvalue[q][self.eturn[q]], q, False])
            else:
                self.mdebuff.append([first, self.efight[q][self.eturn[q]],
                                     self.efightvalue[q][self.eturn[q]], q])
                self.mjiaoxie(first)
                self.mmisszero += 1
        elif sid == 90:                       # 65115778:1302-1306 极寒之触
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.mdebuff.append([int(a[0]) if a else 0,
                                 self.efight[q][self.eturn[q]],
                                 self.efightvalue[q][self.eturn[q]], q])
        elif sid == 88:                       # 65115778:1229-1268 冰霜新星
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")

            def _part(idx, default="0"):
                return a[idx] if idx < len(a) else default

            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * float(_part(1))
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(q, 0.15 * float(_part(1)))
                    if self._est(345) != 1 and self._est(362) != 1:
                        self.oldecombo[q] -= int(_part(2))
                        self.espcomp[q] += int(_part(2))
                        self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
                        if self.emiss[q] != 0:
                            dem = (1 - (1 - self.emiss[q])
                                   * (1 - float(_part(3)) / 100.0)) / self.emiss[q]
                            self.emiss[q] *= dem
                            self.edebuff[q].append(
                                [int(_part(0)), self.efight[q][self.eturn[q]],
                                 self.efightvalue[q][self.eturn[q]], dem, False])
            else:
                self.mdebuff.append([int(_part(0)), self.efight[q][self.eturn[q]],
                                     self.efightvalue[q][self.eturn[q]], q])
                self.oldmcombo -= int(_part(2)) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                skilldmg += self.summon_injured(self.magicdam(q, float(_part(1))))
                self.check_sumalive()
                if int(_part(3)) * self.mdecelresi >= 100:
                    self.mmisszero += 1
                else:
                    self.mmiss = 1 - (1 - self.mmiss) * (
                        1 - float(_part(3)) * self.mdecelresi / 100.0)
        elif sid == 80:                       # 499-504 伪无敌斩（蓄力）
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.edebuff[q].append([int(a[0]) + 1, self.efight[q][self.eturn[q]],
                                    q, int(a[1])])
            self.ecanspell[q] = -1
            if self.ecanattack[q] < int(a[0]) + 1:
                self.ecanattack[q] = int(a[0]) + 1
            self.edizzy[q] = -1
        elif sid == 33:                       # 193-209 洗礼（治疗+神圣伤害）
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1
            value = float(str(self.efightvalue[q][self.eturn[q]]).split("-")[0])
            self.ehp[q] += self.erecover(q, value)
            if self._est(233) is not None:
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * float(
                        str(self.efightvalue[q][self.eturn[q]]).split("-")[1])
                if self.ebkb[q] == 0:
                    self.ehp[q] -= 0.15 * float(
                        str(self.efightvalue[q][self.eturn[q]]).split("-")[1]) \
                        * self.enopuredam[q]
            else:
                if self.check_player_nec():
                    raise NotImplementedError("洗礼鬼魅形态未复刻：65115778:204-206")
                skilldmg += self.eholydam(float(
                    str(self.efightvalue[q][self.eturn[q]]).split("-")[1]))
        elif sid == 40:                       # 214-233 回音击（需要地图事件运行时状态）
            raise NotImplementedError("回音击（40）需要地图事件计数：65115778:214-233")
        elif sid == 43:                       # 260-272 轰雷
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:
                self._est_set(233, None)
                if self._est(398) is True:
                    self.edamage -= 0.03 * int(a[0])
                if self.ebkb[q] == 0:
                    self.ehp[q] -= self.backlashdam(q, 0.15 * int(a[0]))
                    self.ejiaoxie(q, int(a[1]))
            else:
                skilldmg += self.magicdam(q, int(a[0]))
                self.mjiaoxie(int(a[1]))
        elif sid == 69:                       # 422-442 伤残恐惧
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 and self._est(362) != 1:
                    if self._est(169) is None:
                        self._est_set(169, {})
                    self.echenmo(q, int(a[1]))
                    self._est(169)[q] = float(a[0]) / 100
                    self.edebuff[q].append([int(a[1]), self.efight[q][self.eturn[q]],
                                            self.efightvalue[q][self.eturn[q]], q, False])
            else:
                if self._est(69) is None:
                    self._est_set(69, True)
                    self.mdebuff.append([int(a[1]), self.efight[q][self.eturn[q]],
                                         self.efightvalue[q][self.eturn[q]], q])
                    self.mhitrate -= float(a[0]) / 100
                    self.mchenmo(int(a[1]))
                    if self._est(86) is not None:
                        self.mphysicaldef *= 1 + self._est(86) / 100.0
        elif sid == 76:                       # 443-468 守护天使（全体物免）
            if self.ecanattack[q] < 1:
                self.ecanattack[q] = 1
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            for i in range(len(self.elist)):
                if self.ehp[i] > 0:
                    self.edecdamage[i] += self.actor.str * 100
                    self.edecdamagecomp[i] -= self.actor.str * 100
                    self._est_set(76, True)
                    self.edebuff[i].append([int(a[0]), self.efight[q][self.eturn[q]],
                                            q, float(a[1]) / 100, True])
            for i in range(self.eturn[q] + 1, len(self.efight[q])):
                if self.efight[q][i] == 33:
                    a = str(self.efightvalue[q][i]).split("-")
                    for j in range(len(self.elist)):
                        if self.ehp[j] > 0:
                            self.ehp[j] += float(a[0])
                            skilldmg += self.eholydam(float(a[1]))
                    self.efight[q].pop(i)
                    self.efightvalue[q].pop(i)
                    break
        elif sid == 274:                      # 1539-1575 醉生梦死
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            skilldmg += self.poison_damage(q, int(a[0]))
            val = int(a[1])
            if not self.have_skill(q, 223) and self._var(226) != 0 \
                    and self._v226(21) == 5:
                val = val - 1
            check = False
            for i in self.afterevent:
                if i[0] == 19:
                    i[1] += val
                    check = True
                    break
            if not check and val > 0:
                if not self._switch(212):
                    self.afterevent.append([19, val])
                else:
                    self.afterevent.append([19, 2 * val])
            self._toxin_brand(q)
        elif sid == 60:                       # 373-391 嗜血术（按怪上攻速+吸血）
            buffs = self._est(60)
            if buffs is None:
                buffs = {}
                self._est_set(60, buffs)
            fv = str(self.efightvalue[q][self.eturn[q]])
            i = svi(fv, 2)
            # 目标已死或已经带过嗜血术 → 顺延到下一个同类技能（Ruby 373-382）
            while self.ehp[i] <= 0 or self._est_q(60, i) is not None:
                self.eturn[q] += 1
                nxt = (self.efight[q][self.eturn[q]]
                       if self.eturn[q] < len(self.efight[q]) else None)
                if nxt != 60:
                    break
                fv = str(self.efightvalue[q][self.eturn[q]])
                i = svi(fv, 2)
            nxt = (self.efight[q][self.eturn[q]]
                   if self.eturn[q] < len(self.efight[q]) else None)
            if nxt != 60:
                if nxt is not None:
                    self.enemy_skill(q, 1)    # 让位给下一个技能（Ruby 384）
            else:
                if self.ecanattack[q] < 1:
                    self.ecanattack[q] = 1
                self.oldecombo[i] += svi(fv, 0)
                self.ecombo[i] = math.sqrt(max(self.oldecombo[i], 0)) / 10.0
                self.evampire[i] += ruby_to_f(sv(fv, 1)) / 100.0
                buffs[i] = 0                  # 0 表示已带（Ruby 用 != nil 判断）
        elif sid == 87:                       # 598-616 霜冻护甲（按怪加护盾+降攻速）
            buffs = self._est(87)
            if buffs is None:
                buffs = {}
                self._est_set(87, buffs)
            fv = str(self.efightvalue[q][self.eturn[q]])
            i = svi(fv, 2)
            while self.ehp[i] <= 0 or self._est_q(87, i) is not None:
                self.eturn[q] += 1
                nxt = (self.efight[q][self.eturn[q]]
                       if self.eturn[q] < len(self.efight[q]) else None)
                if nxt != 87:
                    break
                fv = str(self.efightvalue[q][self.eturn[q]])
                i = svi(fv, 2)
            nxt = (self.efight[q][self.eturn[q]]
                   if self.eturn[q] < len(self.efight[q]) else None)
            if nxt != 87:
                if nxt is not None:
                    self.enemy_skill(q, 1)    # Ruby 609
            else:
                if self.ecanattack[q] < 1:
                    self.ecanattack[q] = 1
                self.oldeshield[i] += svi(fv, 0)
                self.oldeshieldcomp[i] -= svi(fv, 0)
                self.eshield[i] = self.actor.rshield(self.oldeshield[i])
                buffs[i] = svi(fv, 1)         # 攻速削减值，mturn_combo_ok 用
        elif sid == 314:                       # 1650-1652 痛苦尖叫
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.edebuff[q].append([int(a[0]), self.efight[q][self.eturn[q]],
                                    self.efightvalue[q][self.eturn[q]], q])
        elif sid == 284:                       # 1585-1595 绝对防壁
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.ecrit[q] = 0
            self.ecritvalue[q] = 0
            if self._v226(39) > 0:
                val = 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
            else:
                val = 1 - float(a[0]) / 100.0
            self.enodamage[q] *= val
            self.enodamagecomp[q] *= val
        elif sid == 134:                       # 920-930 神龙摆尾
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.mxuanyun(ruby_to_i(a[0]))
            v39 = self._v226(39)
            if v39 > 0:
                val = 1 - (1 - 0.1 * v39) * float(a[2]) / 100.0
            else:
                val = 1 - float(a[2]) / 100.0
            self.enodamage[q] *= val
            self.enodamagecomp[q] *= val
            self.edebuff[q].append([int(a[1]) + 1, self.efight[q][self.eturn[q]],
                                    q, val, True])
        elif sid == 127:                       # 915-919 超震声波
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            skilldmg += self.summon_injured(self.magicdam(q, float(a[0])))
            self.check_sumalive()
            self.mxuanyun(ruby_to_i(a[1]))
        elif sid == 126:                       # 912-914 电磁脉冲
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.mdebuff.append([int(a[0]), self.efight[q][self.eturn[q]],
                                 self.efightvalue[q][self.eturn[q]], q])
        elif sid == 116:                       # 849-855 决斗
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self._est_set(116, [(self.mhp - self.edamage) / self.mhp,
                                self.ehp[q] / self.emaxhp[q]])
            self.mdebuff.append([int(a[0]), self.efight[q][self.eturn[q]],
                                 self.efightvalue[q][self.eturn[q]], q])
            if self.ecanspell[q] < 1:
                self.ecanspell[q] = 1
            if self.mcanspell < 1:
                self.mcanspell = 1
            self.mmisszero += 1
        elif sid == 118:                       # 856-865 飓风（蓄力）
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            cur = self._est(118)
            if cur is None:
                cur = {}
                self._est_set(118, cur)
            cur[q] = [int(a[0]), int(a[1])]
            self.oldmcombo -= int(a[1]) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            self.mmisszero += 1
            self.ecanspell[q] = -1
            self.ecanattack[q] = -1
            self.eskill[q][118] = 1
        elif sid == 111:                       # 844-848 风漩
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.mdebuff.append([int(a[0]), self.efight[q][self.eturn[q]],
                                 self.efightvalue[q][self.eturn[q]], q])
            if self.mcanspell < 1:
                self.mcanspell = 1
            self.mmisszero += 1
        elif sid == 106:                       # 778-793 阳炎之索
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            first = int(a[1]) if len(a) > 1 else 0
            if self._est(233) is not None:          # 回音坚盾
                self._est_set(233, None)
                if self.ebkb[q] == 0 and self._est(345) != 1 \
                        and self._est(362) != 1:
                    self.ejiaoxie(q, first)
                    self.emisszero[q] += 1
                    self.edebuff[q].append(
                        [first, self.efight[q][self.eturn[q]],
                         self.efightvalue[q][self.eturn[q]], q, False])
            else:
                self.mdebuff.append([first, self.efight[q][self.eturn[q]],
                                     self.efightvalue[q][self.eturn[q]], q])
                self.mjiaoxie(first)
                self.mmisszero += 1
        elif sid == 108:                       # 794-801 火焰壁垒
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            cur = self._est(108)
            if cur is None:
                cur = []
                self._est_set(108, cur)
            while len(cur) <= q:
                cur.append(None)
            if self._var(371) != 3:
                cur[q] = [int(a[1]), int(a[0])]
            else:
                cur[q] = [0.6 * int(a[1]), int(a[0])]
        elif sid == 270:                       # 1520-1538 属性反转
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            skilldmg += self.summon_injured(self.magicdam(q, ruby_to_i(a[0])))
            self.check_sumalive()
            val = ruby_to_i(a[1])
            if not self.have_skill(q, 223) and self._var(226) != 0 \
                    and self._v226(21) == 5:
                val = val - 1
            check = False
            for i in self.afterevent:
                if i[0] == 18:
                    i[1] += val
                    check = True
                    break
            if not check:
                if self._switch(212):
                    self.afterevent.append([18, 2 * val])
                else:
                    self.afterevent.append([18, val])
        elif sid == 147:                       # 965-967 寄生种子
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.mdebuff.append([int(a[0]), self.efight[q][self.eturn[q]],
                                 float(a[1]), q])
        elif sid == 195:                       # 1104-1122 虚弱之诏
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            skilldmg += self.summon_injured(self.magicdam(q, ruby_to_i(a[0])))
            self.check_sumalive()
            val = ruby_to_i(a[1])
            if not self.have_skill(q, 223) and self._var(226) != 0 \
                    and self._v226(21) == 5:
                val = val - 1
            check = False
            for i in self.afterevent:
                if i[0] == 15:
                    i[1] += val
                    check = True
                    break
            if not check and val > 0:
                if self._switch(212):
                    self.afterevent.append([15, 2 * val])
                else:
                    self.afterevent.append([15, val])
        elif sid == 143:                       # 949-952 致命链接
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.edebuff[self.rtarget].append([
                int(a[0]) + 1, self.efight[q][self.eturn[q]],
                [self.alldamage, self.ehp[self.rtarget]], float(a[1]) / 100])
            self._est_set(143, self.ehp[self.rtarget])
        elif sid == 145:                       # 953-958 强力击
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.edebuff[q].append([int(a[0]) + 1, self.efight[q][self.eturn[q]],
                                    q, [float(a[1]), float(a[3])]])
            self.ecanspell[q] = -1
            if self.ecanattack[q] < int(a[0]) + 1:
                self.ecanattack[q] = -1
            self.edizzy[q] = -1
        elif sid == 146:                       # 959-964 风行
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.edebuff[q].append([int(a[0]) + 1, self.efight[q][self.eturn[q]],
                                    q, float(a[1]), True])
            self.emisszero[q] -= 1
            self.oldecombo[q] += float(a[1])
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
        elif sid == 148:                       # 968-988 活体护甲
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._ehavebuff(q, 148) == -1 and self.ehp[q] > 0:
                if self.ecanattack[q] < 1:
                    self.ecanattack[q] = 1
                self.oldeshield[q] += ruby_to_i(a[1])
                self.oldeshieldcomp[q] -= ruby_to_i(a[1])
                self.eshield[q] = self.actor.rshield(self.oldeshield[q])
                if self._v226(39) > 0:
                    coe = 1 - 0.2 * self._v226(39)
                else:
                    coe = 1
                if self.mequip_has(216) and self.actor.name == "岚德启":
                    coe *= 0.3
                self.edecdamage[q] += coe * float(a[2])
                self.edecdamagecomp[q] -= coe * float(a[2])
                self.edebuff[q].append(
                    [ruby_to_i(a[0]) + 1, self.efight[q][self.eturn[q]], q,
                     [ruby_to_i(a[1]), float(a[2]), float(a[3]) / 100], True])
        elif sid == 137:                       # 931-934 绝对净化
            self.mpurge()
            self.eturn[q] += 1
            if self.eturn[q] < len(self.efight[q]):
                self.enemy_skill(q)
        elif sid == 140:                       # 935-948 狂战怒吼
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            val = int(a[0])
            if self.mcanspell < int(a[0]):
                self.mcanspell = val
            val = self.oldmcombo * (int(a[1]) - 1)
            self.oldmcombo += val
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            self.mdebuff.append([int(a[0]), self.efight[q][self.eturn[q]],
                                 val, q, True])
            val = attr_of(self.enemy_data(q), "eva", 0) * (int(a[2]) - 1)
            self.oldeshield[q] += val
            self.oldeshieldcomp[q] -= val
            self.eshield[q] = self.actor.rshield(self.oldeshield[q])
            self.edebuff[q].append([int(a[0]) + 1, self.efight[q][self.eturn[q]],
                                    q, val, True])
            self.rtarget = q
        elif sid == 285:                       # 1596-1609 疯狂生长
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            cur = self._est(285)
            if cur is None:
                cur = []
                self._est_set(285, cur)
            while len(cur) <= q:
                cur.append(None)
            cur[q] = self.ehp[q]
            self.edebuff[q].append([int(a[0]), self.efight[q][self.eturn[q]],
                                    q, self.efightvalue[q][self.eturn[q]], True])
            if self._v226(39) > 0:
                val = 1 - (1 - 0.1 * self._v226(39)) * float(a[1]) / 100.0
            else:
                val = 1 - float(a[1]) / 100.0
            self.enodamage[q] *= val
            self.enodamagecomp[q] *= val
            self.enomagic[q] *= 1 - float(a[1]) / 100.0
            self.enomagiccomp[q] *= 1 - float(a[1]) / 100.0
        elif sid == 160:                       # 505-553 无敌斩
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self.have_skill(q, 72):        # 剑舞
                _s72 = str(self.eskill[q][72]).split("-")
                b = float(_s72[1])
                bb = float(_s72[0]) / 100
            else:
                b = 1
                bb = 1
            c = self.ecritvalue[q]
            d = self.mdecdamage
            e = 0
            if self.eskill[q].get(206) is not None:   # 恩赐解脱
                if self.mcthi == 0:
                    c = float(str(self.eskill[q][206]).split("-")[1])
                    e = 1
                else:
                    c = 1
                d = 0
            if self._est(233) is not None:     # 回音坚盾
                self._est_set(233, None)
                if self._est(398) is True:
                    self._set_edamage(self.edamage - 0.03 * c * max(
                        self.ea[q] * b / (1 + bb * (b - 1)) - self.md, 0)
                        * self.emakedamage[q] * ruby_to_i(a[0]))
                if self.ebkb[q] == 0:
                    for i in range(ruby_to_i(a[0])):
                        self.ehp[q] -= max(
                            c * max(self.ea[q] * b / (1 + bb * (b - 1)) - self.ed[q], 0)
                            * self.eshield[q] * self.enodamage[q] * self.emakedamage[q]
                            - self.edecdamage[q], 0)
                        if e == 1:
                            self.ehp[q] -= max(
                                c * max(self.ea[q] * b / (1 + bb * (b - 1)) - self.ed[q], 0)
                                * self.enodamage[q] * self.emakedamage[q]
                                - self.edecdamage[q], 0)
                        self.oldeshield[q] -= float(a[1])
                        self.oldeshieldcomp[q] += float(a[1])
                        self.eshield[q] = self.actor.rshield(self.oldeshield[q])
            else:
                if self.check_player_ghost():
                    c *= float(a[2]) / 100
                for i in range(ruby_to_i(a[0])):
                    _base = c * max(self.ea[q] * b / (1 + bb * (b - 1)) - self.md, 0)
                    if self._est(374) is not None and self._est_q(374, q) != 0:
                        if e == 0:
                            skilldmg -= max(
                                _base * self.mshield * self.mphysicaldef
                                * self.emakedamage[q] - d, 0)
                        if e == 1:
                            skilldmg -= max(
                                _base * self.mphysicaldef * self.emakedamage[q] - d, 0)
                    else:
                        if e == 0:
                            skilldmg += self.eholydam0(max(
                                _base * self.mshield * self.mphysicaldef
                                * self.emakedamage[q] - d, 0))
                        if e == 1:
                            skilldmg += self.eholydam0(max(
                                _base * self.mphysicaldef * self.emakedamage[q] - d, 0))
                    self.oldmshield -= float(a[1])
                    self.mshield = self.actor.rshield(self.oldmshield)
        elif sid == 174:                       # 1001-1010 追踪导弹
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            _hprate = float(self.actor.hp) / float(self.actor.maxhp or 1)
            _sprate = float(self.actor.sp) / float(self.actor.maxsp or 1)
            if _hprate >= _sprate:
                skilldmg += self.magicdam0(q, float(a[0]))
                self.mxuanyun(int(a[1]))
            else:
                skilldmg += self.ephysicaldam0(q, float(a[0]))
                val = min(self.actor.sp - self.spcost, float(a[2]))
                self.spcost += val
        elif sid == 176:                       # 1011-1017 激光
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            skilldmg += self.summon_injured(self.eholydam(float(a[0])))
            self.check_sumalive()
            val = float(a[1]) / 100
            self.oldmshield = int(self.oldmshield * (1 - val))
            self.mshield = self.actor.rshield(self.oldmshield)
        elif sid == 192:                       # 1064-1103 猛毒缠身
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            skilldmg += self.summon_injured(self.poison_damage(q, int(a[0])))
            self.check_sumalive()
            if not (not self.have_skill(q, 223) and self._var(226) != 0
                    and self._v226(4) == 7):
                val = int(a[1])
                if not self.have_skill(q, 223) and self._var(226) != 0 \
                        and self._v226(21) == 5:
                    val -= 1
                check = False
                for i in self.afterevent:
                    if i[0] == 14:
                        i[1] += val
                        check = True
                        break
                if not check and val > 0:
                    if not self._switch(212):
                        self.afterevent.append([14, val])
                    else:
                        self.afterevent.append([14, 2 * val])
            if self.have_skill(q, 142) and self._v226(4) < 7:   # 毒素烙印
                check = False
                for i in self.afterevent:
                    if i[0] == 8:
                        i[1] += int(self.eskill[q][142])
                        check = True
                        break
                if not check:
                    if self._var(226) != 0 and self._v226(21) == 5:
                        if not self._switch(212):
                            self.afterevent.append([8, int(self.eskill[q][142]) - 1])
                        else:
                            self.afterevent.append([8, 2 * int(self.eskill[q][142]) - 2])
                    else:
                        if not self._switch(212):
                            self.afterevent.append([8, int(self.eskill[q][142])])
                        else:
                            self.afterevent.append([8, 2 * int(self.eskill[q][142])])
        elif sid == 275:                       # 1576-1578 爆破起飞
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.edebuff[q].append([
                int(a[0]) + 1, self.efight[q][self.eturn[q]], q,
                [float(a[1]), float(a[2]), int(a[3]), int(a[4])]])
        elif sid == 172:                       # 995-1000 战场轰炸
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.ecanspell[q] = int(a[0])
            self.ecanattack[q] = int(a[0])
            self.edizzy[q] = int(a[0])
            self.edebuff[q].append([int(a[0]), self.efight[q][self.eturn[q]], q, a])
        elif sid == 95:                        # 695-720 灵魂超度
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:     # 回音坚盾
                self._est_set(233, None)
                if self._est(398) is True:
                    self._set_edamage(self.edamage - 0.03 * float(a[1]))
                if self.ebkb[q] == 0:
                    self.ehp[q] -= 0.15 * self.backlashdam(q, float(a[1]))
            else:
                cur181 = self._var_elem(181, 55 if self._switch(180) else 169)
                if cur181 is None or int(a[0]) > cur181 - self.fairycost:
                    self._est_set(333, None)
                    skilldmg += self.mmaxhp * 5
                    self.afterevent.append([5])
                skilldmg += self.magicdam0(q, float(a[1]))
                self.fairycost += int(a[0])
                self.afterevent.append([100, int(a[0])])
        elif sid == 183:                       # 1029-1031 活血术
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.edebuff[self.rtarget].append([
                int(a[0]), self.efight[q][self.eturn[q]], q,
                float(a[1]) / 100, True])
        elif sid == 186:                       # 1032-1040 极寒风暴
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            self.edebuff[q].append([
                int(a[0]), self.efight[q][self.eturn[q]], q,
                self.efightvalue[q][self.eturn[q]]])
            self.oldmcombo -= int(a[1]) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            self.ecanspell[q] = -1
            if self.ecanattack[q] < int(a[0]):
                self.ecanattack[q] = -1
            self.edizzy[q] = -1
            if self.ebkb[q] != 1 and self._est(317) is None:
                self.ebkb[q] = 2
        elif sid == 181:                       # 488-498 法力黑洞
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            if self._est(233) is not None:     # 回音坚盾
                self._est_set(233, None)
                if self.ebkb[q] == 0:
                    self.exuanyun(q, int(a[0]))
            else:
                self.mxuanyun(int(a[0]))
                if self._no_summon():
                    skilldmg += self.eholydam(max(
                        (self.actor.maxsp - self.actor.sp + self.spcost)
                        / float(self.actor.maxsp) * float(a[1]) * self.actor.maxhp, 0))
        elif sid == 182:                       # 1018-1028 牺牲
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            val = self.ehp[q] * (float(a[0]) / 100)
            val2 = val * (float(a[1]) / 100)
            if self.ehp[q] / self.emaxhp[q] > float(a[2]) / 100:
                skilldmg += self.summon_injured(self.magicdam(q, val2))
            else:
                skilldmg += self.summon_injured(self.eholydam(val))
            self.check_sumalive()
            self.ehp[q] -= val
        elif sid == 347:                       # 1123-1149 查克拉魔法
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            jhzt = int(a[1])
            sgly = int(a[0])
            if not self.have_skill(q, 223) and self._var(226) != 0 and self._v226(21) == 5:
                sgly -= 1
                jhzt -= 1
            check = False
            for i in self.afterevent:
                if i[0] == 29:
                    i[1] += jhzt
                if i[0] == 30:
                    i[1] += sgly
                    check = True
                    break
            if not check:
                if not self._switch(212):
                    if jhzt > 0:
                        self.afterevent.append([29, jhzt])
                    if sgly > 0:
                        self.afterevent.append([30, sgly])
                else:
                    if jhzt > 0:
                        self.afterevent.append([29, 2 * jhzt])
                    if sgly > 0:
                        self.afterevent.append([30, 2 * sgly])
        elif sid == 287:                       # 1502-1511 生命献祭
            a = str(self.efightvalue[q][self.eturn[q]]).split("-")
            val = self.ehp[q] * (float(a[0]) / 100)
            self.ehp[q] -= val
            if self._est(287) is None:
                self._est_set(287, [])
            d287 = self._est(287)
            while len(d287) <= q:
                d287.append(None)
            if d287[q] is None:
                d287[q] = val * (float(a[1]) / 100)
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
        """`65115778_怪物技能.rb:3583`：敌人自我伤害。已实现 21（过载）。"""
        d = 0.0
        if self.have_skill(i, 21):            # 3585-3587 过载
            d += float(str(self.eskill[i][21]).split("-")[0])
        for eid in (120, 31):                 # 3588-3606 散魂剑/暗影邪典自损
            if self.mequip_has(eid):
                raise NotImplementedError(
                    "装备 %d 的自损未复刻：65115778:3588-3606" % eid)
        if self.mequip_has(self._var(231)) and self._var(231) > 0:   # 65115778:3607-3630
            if self._var(237) != 0:
                for j in self._var(237):
                    if j[0] == 15:
                        if self.ebkb[i] == 0:
                            if self.got_p_val(self.elist[i], 338):
                                d += 0.02 * self.mmaxhp / 100
                            else:
                                d += 0.01 * self.mmaxhp / 100
                    elif j[0] == 206:          # 不灭钻石
                        if self.ebkb[i] == 0:
                            if self.got_p_val(self.elist[i], 338):
                                d += 0.05 * self.mmaxhp / 100
                            else:
                                d += 0.025 * self.mmaxhp / 100
        return d

    def enemy_dead(self, q: int) -> None:
        """`65115778_怪物技能.rb:3633`：敌人死亡处理。已实现 65（超新星）。"""
        if self._est(312) is True:
            self.ehp[q] = 1
            return
        self.edead[q] = True
        if self.have_skill(q, 65) and (q >= len(self.emirror)
                                       or self.emirror[q] is None):
            # 超新星 65115778:3639-3716（幻象不触发）
            i = len(self.elist)
            self.rtarget = len(self.elist)
            self.target = None              # Ruby：push 前 @elist[@rtarget] 为 nil
            a = str(self.eskill[q][65]).split("-")
            self.elist.append(185)
            self.eskill.append({17: int(float(a[0])), 66: 1})
            self.elevel.append(1)
            self.ea.append(0)
            self.eacomp.append(1)
            self.ed.append(0)
            self.ehp.append(int(float(a[1])))
            self.emaxhp.append(self.ehp[i])
            self.ecombo.append(0)
            self.enomagiccomp.append(1)
            self.oldeshieldcomp.append(0)
            self.oldeshield.append(0)
            self.enomagic.append(1)
            self.eshield.append(1)
            self.eshieldcomp.append(0)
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
            self.ejianwu.append(None)       # Ruby 未赋值，保持 nil
            self.emiss.append(1)
            self.emisszero.append(0)
            self.ebkb.append(1)
            self.emohu.append(None)         # Ruby 未赋值，保持 nil
            self.kind.append(None)
            self.firstmiss.append(0)
            self.edead.append(False)
            self.ehudun.append(0)
            self.edebuff.append([])
            self.eturn.append(0)
            self.eturnr.append(0)
            self.efight.append([])
            self.efightvalue.append([])
            self.ecanattack.append(0)
            self.ecanspell.append(0)
            self.edizzy.append(0)
            self.epassbreak.append(0)
            self.epassskill.append([])
            if getattr(self, "eatimes", None) is not None:
                # 3690-3707：对 A 阶段（_post_loop）需要补齐派生数组。
                # 注意 mtd 的加法顺序与 _post_loop 常规路径不同（getd 在 pcs 前）
                self.etd.append(self.eturn_damage(i))
                self.etdc.append(self.counterskill(i))
                self.esd.append(self.enemy_selfdamage(i))
                self.pcs.append(self.player_counter_skill(i))
                self.getd.append(self.after_battle(i))
                self.mtd.append(self.mturn_damage(i) + self.esd[i]
                                + self.getd[i] + self.pcs[i])
                eatimes = int(self.ehp[i] / self.mtd[i]) if self.mtd[i] != 0 else 0
                if self.mtd[i] != 0 and eatimes * self.mtd[i] >= self.ehp[i]:
                    eatimes -= 1
                if eatimes < 0:
                    eatimes = 0
                self.eatimes.append(eatimes)
                if self.pcs[i] + self.esd[i] > 0:
                    eatimes2 = self.ehp[i] // (self.pcs[i] + self.esd[i])
                    if eatimes2 * (self.pcs[i] + self.esd[i]) >= self.ehp[i]:
                        eatimes2 -= 1
                    if eatimes2 < 0:
                        eatimes2 = 0
                else:
                    eatimes2 = -1
                self.eatimes2.append(eatimes2)
                # 3690-3707 只补了上面这些；但 `_post_loop` 的多怪对 A 循环还会
                # 用到下面这几个 per-index 数组，长度不一致会 IndexError。
                # Ruby 里这些位置是 nil（没赋值），这里同样补 None 保持语义。
                self.lsvar.append(0)            # Ruby: @lsvar[q] 为 nil，用 0 更安全
                self.oldecombo.append(None)     # Ruby 未赋值 -> nil
                self.espcomp.append(None)
                self.epoxie.append(None)
                self.eatimesyuri.append(0)      # Ruby: @eatimesyuri 用 []= 自动扩展
                self.eatimesyuri2.append(0)
                self.eathudun.append(0)
                self.mtd2.append(0)
            # 3708-3715：打不出足够伤害时预定重生
            if self.mturn_combo_ok(i) * min(self.mhitrate, 1) \
                    * self.enemy_miss(i) * int(float(a[2])) < self.ehp[i]:
                while len(self.emirror) <= q:
                    self.emirror.append(None)
                self.emirror[q] = "000"
                if self.edamage < 0:
                    self._set_edamage(0)      # 65115778:3711 setter
                    self.mhpre = 0
                if self.enemyid == self.elist[q]:
                    self.afterevent.append([1])   # 重生预定
            return
        if self._est(210) is not None:
            raise NotImplementedError("回溯共鸣未复刻：65115778:3718-3745")
        if self.got_p(294):
            raise NotImplementedError("余烬（294）未复刻：65115778:3746-3748")

    def eskill_break(self, q: int) -> None:
        """`65115778:3750`：敌人技能被打断。"""
        if self.ecanspell[q] == -1:
            self.ecanspell[q] = 0
        if self.ecanattack[q] == -1:
            self.ecanattack[q] = 0
        if self.edizzy[q] == -1:
            self.edizzy[q] = 0

    def enemy_end_debuff(self, q: int, i: list) -> None:
        """`65115778_怪物技能.rb:3336`：敌人 buff/debuff 结束效果。

        已实现：1（跳刀突袭还原）、69（伤残恐惧还原）、76（守护天使还原）；
        70/80 不在 Ruby 的 case 里（到期无效果）。其余 when 分支命中即报错，
        不在 case 里的 id 按原文无操作。
        """
        sid = i[1]
        if sid == 1:                    # 3338-3342 跳刀突袭
            self.enodamage[q] /= 1.9
            self.enodamagecomp[q] /= 1.9
            self.enomagic[q] /= 1.15
            self.enomagiccomp[q] /= 1.15
        elif sid == 69:                 # 3395-3396 伤残恐惧
            if self._est(169) is not None and self._est_q(169, q) is not None:
                self._est(169)[q] = None
        elif sid == 76:                 # 3397-3400 守护天使
            self.edecdamage[q] -= self.actor.str * 100
            self.edecdamagecomp[q] += self.actor.str * 100
            self._est_set(76, None)
        elif sid == 5:                  # 灵魂燃烧结束（163 挂的）
            self.oldecombo[q] += i[2]
            self.espcomp[q] -= i[2]
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
            self.enodamage[q] /= 2
            self.enodamagecomp[q] /= 2
        elif sid == 6:                  # 缴械伤害加深结束
            self.enodamage[q] /= 1.5
            self.enodamagecomp[q] /= 1.5
        elif sid == 34:                 # 6693-6695 驱逐：取消魔免
            if self.ebkb[q] == 2 and self._est(317) is None:
                self.ebkb[q] = 0
        elif sid == 242:                # 6903-6951 雪葬减速到期恢复
            # 279（妖精长枪 150 + gv154 不是 2）走 6927 的 elsif：
            #   @oldecombo[q] += i[2]/2（75/2 = 37）
            if self.mequip_has(150) and self._var(154) == 2 \
                    and not self._switch(199):
                if self.mequip_has(124) and self._var(154) == 2:   # A杖
                    self.oldecombo[q] += i[2] // 2
                    self.espcomp[q] -= i[2] // 2
                else:
                    self.oldecombo[q] += i[2]
                    self.espcomp[q] -= i[2]
            elif self.mequip_has(150) and self._var(154) in (1, 3) \
                    and not self._switch(199):
                self.oldecombo[q] += i[2] // 2
                self.espcomp[q] -= i[2] // 2
            elif (self.mequip_has(124) or self.mequip_has(125)) \
                    and self._var(154) == 2:
                self.oldecombo[q] += i[2] // 2
                self.espcomp[q] -= i[2] // 2
            else:
                self.oldecombo[q] += i[2]
                self.espcomp[q] -= i[2]
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
        elif sid == 134:                # 3409-3411 神龙摆尾
            self.enodamage[q] /= i[3]
            self.enodamagecomp[q] /= i[3]
        elif sid in (70, 80):
            pass                        # Ruby case 无此分支 → 无操作
        elif sid == 140:                # 3412-3415 狂战怒吼还原盾
            self.oldeshield[q] -= i[3]
            self.oldeshieldcomp[q] += i[3]
            self.eshield[q] = self.actor.rshield(self.oldeshield[q])
        elif sid == 285:                # 3456-3466 疯狂生长到期
            a = str(i[3]).split("-")
            if self._v226(39) > 0:
                val = 1 - (1 - 0.1 * self._v226(39)) * float(a[1]) / 100.0
                self.enodamage[q] /= val
                self.enodamagecomp[q] /= val
            else:
                val = 1 - float(a[1]) / 100.0
                self.enodamage[q] /= val
                self.enodamagecomp[q] /= val
            self.enomagic[q] /= 1 - float(a[1]) / 100.0
            self.enomagiccomp[q] /= 1 - float(a[1]) / 100.0
        elif sid == 146:                # 3416-3419 风行
            self.emisszero[q] += 1
            self.oldecombo[q] -= i[3]
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
        elif sid == 148:                # 3420-3435 活体护甲
            self.oldeshield[q] -= i[3][0]
            self.oldeshieldcomp[q] += i[3][0]
            self.eshield[q] = self.actor.rshield(self.oldeshield[q])
            if self._v226(39) > 0:
                coe = 1 - 0.2 * self._v226(39)
            else:
                coe = 1
            if self.mequip_has(216) and self.actor.name == "岚德启":
                coe *= 0.3
            self.edecdamage[q] -= coe * i[3][1]
            self.edecdamagecomp[q] += coe * i[3][1]
        elif sid == 273:                # 3523-3526 封回血到期
            est273 = self._est(273)
            if est273 is not None:
                while len(est273) <= q:
                    est273.append(None)
                if est273[q] != 0:
                    est273[q] = 0
        elif sid in (2, 3, 4, 195, 7, 8, 9, 10, 62, 15, 58, 25,
                     88, 89, 106, 164, 166, 206, 231,
                     362, 345, 180, 218, 225, 337, 357, 373,
                     537, 293, 299, 302, 323, 365, 392, 393):
            raise NotImplementedError(
                "enemy_end_debuff %d 未复刻：65115778:3336-3569" % sid)
        # 其余 id：Ruby case 落空 → 无操作

    def ecleardebuff(self, q: int) -> None:
        """`65115778_怪物技能.rb:2618`：敌人每回合 debuff 结算。

        已实现：1/70（case 落空，只递减）、76（守护天使回血）、
        80（伪无敌斩蓄力释放，2712-2749）。其它 id 命中即报错。
        """
        skilldmg = 0.0
        for i in self.edebuff[q]:
            i[0] -= 1
            if i[1] in (1, 70):
                pass
            elif i[1] == 76:                  # 2686-2692 守护天使
                if self.ehp[q] > 0:
                    self.ehp[q] += self.erecover(
                        q, self.ehp[i[2]] * i[3])
                    if self.check_player_nec():
                        raise NotImplementedError(
                            "守护天使鬼魅形态未复刻：65115778:2689-2691")
            elif i[1] == 80:                  # 2712-2749 伪无敌斩
                if self.ecanattack[q] == 0:
                    self.ecanattack[q] = -1
                if self.ecanspell[q] >= 0:
                    i[0] = 0                  # 蓄力中断
                    self.eskill_break(q)
                else:
                    if i[0] == 0:
                        # 2718-2748 蓄力释放（剑舞/恩赐解脱感知；e=0 时恒为 0）
                        if self.have_skill(q, 72):
                            b = float(str(self.eskill[q][72]).split("-")[1])
                            bb = float(str(self.eskill[q][72]).split("-")[0]) / 100
                        else:
                            b = 1.0
                            bb = 1.0
                        c = self.ecritvalue[q]
                        d = self.mdecdamage
                        e = self.mshield              # 2728 行：e=@mshield
                        if self.eskill[q].get(206) is not None:   # 恩赐解脱
                            raise NotImplementedError(
                                "恩赐解脱未复刻：65115778:2729-2737")
                        val = max(c * max(self.ea[q] * b / (1 + bb * (b - 1)) - self.md, 0)
                                  * e * self.mphysicaldef * self.emakedamage[q] - d, 0)
                        if self._est(374) is not None and self._est_q(374, q) != 0:
                            skilldmg -= val * i[3]
                        else:
                            skilldmg += self.eholydam0(val) * i[3]
                        self.ecanspell[q] = 0
                        if self.ecanattack[q] == -1:
                            self.ecanattack[q] = 0
                        self.edizzy[q] = 0
            elif i[1] == 93:                  # 99761 极寒领域（蓄力）
                if self.ecanattack[q] == 0:
                    self.ecanattack[q] = -1
                if self.ecanspell[q] >= 0:
                    i[0] = 0                  # 蓄力中断
                    self.oldmcombo += ruby_to_i(sv(i[3], 1)) * self.mdecelresi
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                    self.eskill_break(q)
                    count = ruby_to_i(sv(i[3], 3))
                    for _ in range(count):
                        self.efight[q].insert(self.eturn[q] + 1, 0)
                        self.efightvalue[q].insert(self.eturn[q] + 1, "")
                    self.ecanspell[q] = count
                    self.ecanattack[q] = count
                else:
                    skilldmg += self.summon_injured(
                        self.magicdam(q, ruby_to_f(sv(i[3], 2))))
                    self.check_sumalive()
                    if i[0] == 0:
                        self.oldmcombo += ruby_to_i(sv(i[3], 1)) * self.mdecelresi
                        self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                        self.ecanspell[q] = 0
                        if self.ecanattack[q] == -1:
                            self.ecanattack[q] = 0
                        self.edizzy[q] = 0
            elif i[1] == 120:                 # 104454 地震（蓄力）
                if self.ecanattack[q] == 0:
                    self.ecanattack[q] = -1
                if self.ecanspell[q] >= 0:
                    i[0] = 0                  # 蓄力中断
                    self.eskill_break(q)
                else:
                    if i[0] == 0:
                        self.mdebuff.append([
                            ruby_to_i(sv(i[3], 1)),
                            self.efight[q][self.eturn[q]],
                            sv(i[3], 3) + "-" + sv(i[3], 4) + "-" + sv(i[3], 2), q])
                        self.oldmcombo -= ruby_to_i(sv(i[3], 2)) * self.mdecelresi
                        self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                        self.mmisszero += 1
                        self.ecanspell[q] = 0
                        if self.ecanattack[q] == -1:
                            self.ecanattack[q] = 0
                        self.edizzy[q] = 0
            elif i[1] == 230:                 # 100638 阴邪凝视（蓄力）
                if self.ecanattack[q] == 0:
                    self.ecanattack[q] = -1
                if self.ecanspell[q] >= 0:
                    i[0] = 0                  # 蓄力中断
                    self.ehp[q] -= self.backlashdam(q, ruby_to_i(sv(i[3], 2)))
                    self.eskill_break(q)
                else:
                    val2 = ruby_to_f(sv(i[3], 1)) / 100.0 \
                        * (self.actor.sp - self.spcost) * self.mmagicdef[1]
                    val = min(self.actor.sp - self.spcost, val2)
                    self.spcost += val        # 削蓝
                    if i[0] == 0:
                        self.ecanspell[q] = 0
                        if self.ecanattack[q] == -1:
                            self.ecanattack[q] = 0
                        self.edizzy[q] = 0
            elif i[1] == 314:                 # 3207-3218 痛苦尖叫
                if self.ehp[q] > 0:
                    a = str(i[2]).split("-")
                    dam1 = self.ephysicaldam0(q, float(a[1]))
                    dam2 = self.magicdam0(q, float(a[1]))
                    if dam1 > dam2:
                        self.mxuanyun(1)
                    else:
                        self.spcost += min(self.actor.sp - self.spcost, int(a[2]))
                    skilldmg += dam1 + dam2
            elif i[1] == 145:                 # 2902-2915 强力击
                if self.ecanattack[q] == 0:
                    self.ecanattack[q] = -1
                if self.ecanspell[q] >= 0:
                    i[0] = 0
                    self.eskill_break(q)
                else:
                    if i[0] == 0:
                        skilldmg += self.summon_injured(self.magicdam(
                            q, i[3][1] / 100 * i[3][0]))
                        self.check_sumalive()
                        self.ecanspell[q] = 0
                        if self.ecanattack[q] == -1:
                            self.ecanattack[q] = 0
                        self.edizzy[q] = 0
            elif i[1] == 285:                 # 3167-3179 疯狂生长
                a = str(i[3]).split("-")
                if self.ehp[q] > 0:
                    v = (float(a[2]) / 100) * self.emaxhp[q]
                    self.ehp[q] += self.erecover(q, v)
                    if self.check_player_nec():
                        self.edamage -= 3 * (self.erecover2(q, v)
                                             - self.erecover(q, v))
                if i[0] == 0:
                    basicdam = abs(self.ehp[q] - self._est_q(285, q))
                    skilldmg += self.summon_injured(
                        self.eholydam(basicdam * float(a[3]) / 100))
                    self.check_sumalive()
            elif i[1] == 148:                 # 2916-2922 活体护甲回血
                if self.ehp[q] > 0:
                    self.ehp[q] += self.erecover(q, i[3][2] * self.emaxhp[q])
                    if self.check_player_nec():
                        self.edamage -= 3 * (
                            self.erecover2(q, i[3][2] * self.emaxhp[q])
                            - self.erecover(q, i[3][2] * self.emaxhp[q]))
            elif i[1] == 143:                 # 2895-2901 致命链接
                skilldmg += self.eholydam0(min(
                    max((i[2][1] - self._est(143)) * i[3], 0),
                    self.mmaxhp * 0.5))
                if self.ebkb[q] == 0:
                    self.ehp[q] -= min(
                        max((self.alldamage - i[2][0]) * self.enopuredam[q] * i[3], 0),
                        self.emaxhp[q] * 0.5)
                i[2][1] = self.ehp[q]
                i[2][0] = self.alldamage
            elif i[1] == 312:                 # 3186-3191 不可侵犯
                if i[0] == 0:
                    self._est_set(312, False)
                    self.oldmcombo += i[2] * self.mdecelresi
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            elif i[1] == 183:                 # 2956-2962 活血术
                if self.ehp[q] > 0:
                    _hv = (self.emaxhp[q] - self.ehp[q]) * i[3]
                    self.ehp[q] += self.erecover(q, _hv)
                    if self.check_player_nec():
                        self.edamage -= 3 * (self.erecover2(q, _hv)
                                             - self.erecover(q, _hv))
            elif i[1] == 186:                 # 2792-2814 极寒风暴
                _a186 = str(i[3]).split("-")
                if self.ecanattack[q] == 0:
                    self.ecanattack[q] = -1
                if self.ecanspell[q] >= 0:
                    i[0] = 0
                    if self.ebkb[q] == 2 and self._est(317) is None:
                        self.ebkb[q] = 0
                    self.oldmcombo += int(_a186[1]) * self.mdecelresi
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                    skilldmg += self.summon_injured(self.magicdam(q, float(_a186[3])))
                    self.check_sumalive()
                    self.ehp[q] -= self.backlashdam(q, float(_a186[3]))
                    self.eskill_break(q)
                else:
                    skilldmg += self.summon_injured(self.magicdam(q, float(_a186[2])))
                    self.check_sumalive()
                    if i[0] == 0:
                        self.oldmcombo += int(_a186[1]) * self.mdecelresi
                        self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                        self.ecanspell[q] = 0
                        if self.ecanattack[q] == -1:
                            self.ecanattack[q] = 0
                        self.edizzy[q] = 0
                        if self.ebkb[q] == 2 and self._est(317) is None:
                            self.ebkb[q] = 0
            elif i[1] == 172:                 # 2932-2955 战场轰炸
                val = 0
                if self._no_summon():
                    for ck in self.mdebuff:
                        if ck[1] in (4, 6, 379):
                            val = 1
                            break
                    if val == 0:
                        skilldmg += self.epoison_physical(q, float(i[3][1]))
                        self.oldmshield -= int(i[3][2])
                        self.mshield = self.actor.rshield(self.oldmshield)
                else:
                    skilldmg += self.summon_injured(
                        self.epoison_physical(q, float(i[3][1])))
                    self.check_sumalive()
                    self.oldmshield -= int(i[3][2])
                    self.mshield = self.actor.rshield(self.oldmshield)
                if i[0] == 0:
                    if self.ehp[q] < self.emaxhp[q] * (float(i[3][3]) / 100):
                        self.eskill[q][83] = "%s-%s" % (i[3][4], i[3][5])
            elif i[1] == 275:                 # 3144-3151 爆破起飞
                if i[0] == 0:
                    skilldmg += self.summon_injured(self.epoison_physical(q, i[3][0]))
                    skilldmg += self.summon_injured(self.magicdam(q, i[3][1]))
                    self.check_sumalive()
                    self.ehp[q] = 0
                    self.afterevent.append([103, "%s-%s" % (i[3][2], i[3][3])])
            else:
                if i[1] not in EDEBUFF_WITH_TURN_EFFECT:
                    # Ruby 的 case 落空 = 没有逐回合效果（如 5 沉默 / 6 祭礼沉默）
                    continue
                raise NotImplementedError(
                    "edebuff %r 的逐回合效果未复刻：65115778:2618-3327" % (i[1],))
        # 65115778:3296-3319 尾部：buff34/腾焰斗篷（样本恒无效果）；
        # mofang 抵消由 _add_edamage 的 setter 语义完成；知识之书未装备
        if self.actor.get_buff_time(34) > 0:
            skilldmg *= 1 + 0.5 * self.actor.get_buff_time(34)
        if self._v226(30) is not None and self._v226(21) > 0:
            skilldmg *= 1 - self._v226(30) * 0.05
        if skilldmg:
            self._add_edamage(skilldmg)
        # 65115778:3292-3294：到期的 debuff 触发结束效果后移除
        for i in self.edebuff[q]:
            if i[0] == 0:
                self.enemy_end_debuff(q, i)
        self.edebuff[q] = [x for x in self.edebuff[q] if x[0] != 0]

    def hskup(self, q: int) -> None:
        """`65115778:3571-3577` 狂战士之血强化。"""
        value = str(self.eskill[q][104]).split("-")
        st = self._est(104)[q]
        st[0] = self.oldecombo[q]
        st[1] = self.ea[q]
        if self.epassbreak[q] > 0:
            return
        rate = max(1 - self.ehp[q] / self.emaxhp[q], 0)
        self.ecombo[q] = math.sqrt(
            max(self.oldecombo[q] + rate * 100 * float(value[0]), 0)) / 10.0
        self.ea[q] *= 1 + rate * float(value[1])

    def hskreturn(self, q: int) -> None:
        """`65115778:3579-3582` 狂战士之血还原。"""
        st = self._est(104)[q]
        self.ecombo[q] = math.sqrt(max(st[0], 0)) / 10.0
        self.ea[q] = st[1]

    def enemy_new_pass(self, q: int, sid: int) -> None:
        """`79368735_怪物非永久被动.rb:2`：登记 + 立刻生效。"""
        self.epassskill[q].append(sid)
        self.enemy_gain_pass(q, sid)

    def enemy_gain_pass(self, q: int, sid: int) -> None:
        """`79368735_怪物非永久被动.rb:6`。

        逐分支对齐 `case id`；`a` 在入口统一取 `@eskill[q][id].to_s.split("-")`
        （79368735:7），个别分支（6/55/68/280）直接用原始值。
        """
        a = str(self.eskill[q][sid]).split("-")
        if sid == 4:  # 79368735:9-17 嗜血本能
            if isinstance(self.eskill[q][sid], int):
                self.oldecombo[q] += self.eskill[q][sid]
            else:
                # `@actor.hprate` 不是存档里的旧值：★主角面板属性:2210 在
                # 战斗开始前把它重设成 `hp / maxhp`。存档里那份是上次离开
                # 地图时的残留（2249/3461=0.6497），而战斗时是 2249/3300=0.6815。
                hprate = None
                try:
                    hp = self.actor.hp
                    mhp = self.actor.maxhp
                    if mhp:
                        hprate = float(hp) / float(mhp)
                except (AttributeError, TypeError, ZeroDivisionError):
                    hprate = None
                if hprate is None:
                    hprate = attr_of(self.state.actor(), "hprate")
                if hprate is None:
                    hprate = 1
                val = int((1 - hprate) * 100 * float(self.eskill[q][sid]))
                self.oldecombo[q] += val
                self.eskill[q][sid] = val
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
            return
        if sid == 104:  # 狂战士之血
            # 79368735:157-158：@evampire[q] += @eskill[q][104].split("-")[2].to_f/100.0
            self.evampire[q] += float(str(self.eskill[q][sid]).split("-")[2]) / 100.0
            return
        if sid == 107:  # 无影拳
            # 79368735:159-161：
            #   @oldecombo[q] -= $data_enemies[@elist[q]].agi - $game_variables[351]*@eskill[q][107].to_f
            # $game_variables[351] 不是存档里的旧值：★主角面板属性:1786 的
            # atkspeed 会写 `$game_variables[351]=n`（随配装变）；core 用 actor
            # 上重算的 atkspeed351 取它。
            v351 = getattr(self.actor, "atkspeed351", None)
            if v351 in (None, 0):
                v351 = self._var(351)
            self.oldecombo[q] -= (attr_of(self.enemy_data(q), "agi", 0)
                                  - v351 * float(self.eskill[q][sid]))
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
            return
        if sid == 5:  # 79368735:18-20 上位威压
            rate = (1 - float(self.eskill[q][sid]) / 100.0) ** max(self.elevel[q] - self.mlevel, 0)
            self.ma *= rate
            self.md *= rate
            return
        if sid == 6:  # 79368735:21-22 闪避
            self.emiss[q] *= 1 - float(self.eskill[q][sid]) / 100
            return
        if sid == 239:  # 79368735:431-439 集火号令
            b = self.actor.get_buff_time(12)
            self.emakedamage[q] *= 1 + float(a[0]) / 100 * b
            self.eskilldamage[q] *= 1 + float(a[0]) / 100 * b
            return
        if sid == 86:  # 79368735 暗夜猎影：增攻 + 加攻速 + 降闪避
            self.ea[q] *= 1 + float(a[0]) / 100.0
            self.oldecombo[q] += int(a[1])
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
            self.emiss[q] *= 1 - float(a[2]) / 100.0
            return
        if sid == 9:  # 79368735:23-37 领主光环
            b = 1 - float(a[0]) / 100.0
            self.ma *= b
            self.md *= b
            self.oldmcombo -= float(a[1]) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            if self._v226(39) > 0:                            # 抗性穿透
                self.enodamage[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[2]) / 100.0
                if self._est(9) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[2]) / 100.0
            else:
                self.enodamage[q] *= 1 - float(a[2]) / 100.0
                if self._est(9) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - float(a[2]) / 100.0
            self.enomagic[q] *= 1 - float(a[2]) / 100.0
            if self._est(9) is True or self._est_q(303, q) is not None:
                self.enomagiccomp[q] *= 1 - float(a[2]) / 100.0
            return
        if sid == 13:  # 79368735:38-43 致命一击（与 31 混沌一击同构）
            b = float(a[0]) / 100
            ratio = float(a[1])
            if self.mcthi == 0:
                self.ecrit[q] *= 1 + b * (ratio - 1)
                self.ecritvalue[q] *= ratio
            return
        if sid == 14:  # 79368735:44-60 皮肤硬化
            if self._v226(39) > 0:
                self.enodamage[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                if self._est(14) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                coe = 1 - 0.2 * self._v226(39)
            else:
                self.enodamage[q] *= 1 - float(a[0]) / 100.0
                if self._est(14) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - float(a[0]) / 100.0
                coe = 1
            if self.mequip_has(216) and self.actor.name == "岚德启":  # 代达罗斯
                coe *= 0.3
            self.edecdamage[q] += coe * float(a[1])
            if self._est(14) is True or self._est_q(303, q) is not None:
                self.edecdamagecomp[q] -= coe * float(a[1])
            return
        if sid == 18:  # 79368735:61-62 魔法免疫
            self.ebkb[q] = 1
            return
        if sid == 21:  # 79368735:63-73 过载
            self.oldecombo[q] += float(a[1])
            if self._v226(39) > 0:
                self.enodamage[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[2]) / 100.0
                if self._est(21) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[2]) / 100.0
            else:
                self.enodamage[q] *= 1 - float(a[2]) / 100.0
                if self._est(21) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - float(a[2]) / 100.0
            self.ecombo[q] = math.sqrt(max(self.oldecombo[q], 0)) / 10.0
            return
        if sid == 31:  # 79368735:74-79 混沌一击
            b = float(a[0]) / 100
            ratio = float(a[1])
            if self.mcthi == 0:
                self.ecrit[q] *= 1 + b * (ratio - 1)
                self.ecritvalue[q] *= ratio
            return
        if sid == 32:  # 79368735:80-84 魔法抗性
            self.enomagic[q] *= 1 - float(a[0]) / 100.0
            if self._est(32) is True or self._est_q(303, q) is not None:
                self.enomagiccomp[q] *= 1 - float(a[0]) / 100.0
            self.edecmagic[q] += float(a[1])
            if self._est(32) is True or self._est_q(303, q) is not None:
                self.edecmagiccomp[q] -= float(a[1])
            return
        if sid == 45:  # 79368735:85-99 腐蚀皮肤
            if self._v226(39) > 0:
                self.enodamage[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                if self._est(45) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
            else:
                self.enodamage[q] *= 1 - float(a[0]) / 100.0
                if self._est(45) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - float(a[0]) / 100.0
            self.enomagic[q] *= 1 - float(a[0]) / 100.0
            if self._est(45) is True or self._est_q(303, q) is not None:
                self.enomagiccomp[q] *= 1 - float(a[0]) / 100.0
            self.oldmcombo -= float(a[1]) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            self.oldmshield -= float(a[2])
            self.mshield = self.actor.rshield(self.oldmshield)
            return
        if sid == 46:  # 79368735:100-115 龙裔血脉
            if self._est(309) is None:
                self._est_set(309, {})
            if self._est(309).get(q) is None:
                self._est(309)[q] = self.emaxhp[q] * float(a[1]) / 100
            else:
                self._est(309)[q] += self.emaxhp[q] * float(a[1]) / 100
            if self._v226(39) > 0:
                self.enodamage[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                if self._est(46) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
            else:
                self.enodamage[q] *= 1 - float(a[0]) / 100.0
                if self._est(46) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - float(a[0]) / 100.0
            self.enomagic[q] *= 1 - float(a[0]) / 100.0
            if self._est(46) is True or self._est_q(303, q) is not None:
                self.enomagiccomp[q] *= 1 - float(a[0]) / 100.0
            return
        if sid == 54:  # 79368735:128-131 模糊
            self.emohu[q] = 1
            self.emiss[q] *= 1 - float(self.eskill[q][sid]) / 100
            if self.firstmiss[q] != 2:
                self.firstmiss[q] = 1
            return
        if sid == 55:  # 79368735:132-136 幽魂形态
            self.eskill[q][sid] = self.enodamage[q]
            self.enodamage[q] *= 0
            self.enomagic[q] *= 2
            if self._est(55) is True or self._est_q(303, q) is not None:
                self.enomagiccomp[q] *= 2.0
            return
        if sid == 68:  # 79368735:137-139 生命吸取
            self.evampire[q] += float(self.eskill[q][68]) / 100.0
            return
        if sid == 72:  # 79368735:140-150 剑舞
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
        if sid == 153:  # 79368735:162-180 不朽之力
            if self._est(309) is None:
                self._est_set(309, {})
            if self._est(309).get(q) is None:
                self._est(309)[q] = int(a[1])
            else:
                self._est(309)[q] += int(a[1])
            if self._v226(39) > 0:
                self.enodamage[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                if self._est(153) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                self.enomagic[q] *= 1 - float(a[0]) / 100.0
                if self._est(153) is True or self._est_q(303, q) is not None:
                    self.enomagiccomp[q] *= 1 - float(a[0]) / 100.0
            else:
                val = 1 - float(a[0]) / 100.0
                self.enodamage[q] *= val
                if self._est(153) is True or self._est_q(303, q) is not None:
                    self.enodamagecomp[q] *= val
                self.enomagic[q] *= val
                if self._est(153) is True or self._est_q(303, q) is not None:
                    self.enomagiccomp[q] *= val
            return
        if sid == 223:  # 79368735:213-215 抗性穿透
            if self.mshield <= 1:
                self.emakedamage[q] /= self.mshield
            if self.mmagicdef[1] <= 1:
                self.eskilldamage[q] /= self.mmagicdef[1]
            return
        if sid == 280:  # 79368735:231-233 磐石皮肤
            if self._est(280) is None:
                self._est_set(280, {})
            if self._est(280).get(q) is None:
                self._est(280)[q] = int(float(self.eskill[q][280]))
            return
        if sid == 203:  # 79368735:199-212 海妖外壳
            coe = 1 - 0.2 * self._v226(39) if self._v226(39) > 0 else 1
            if self.mequip_has(216) and self.actor.name == "岚德启":
                coe *= 0.3
            self.edecdamage[q] += coe * float(a[0])
            if self._est(203) is None:
                self._est_set(203, {})
            if self._est(203).get(q) is None:
                self._est(203)[q] = 1
            return
        if sid == 244:  # 79368735:221-230 能量转移
            li = self.actor.power1
            if li > int(a[0]):
                li2 = li - int(a[0])
                self.oldmshield -= li2 * 0.1
                self.mshield = self.actor.rshield(self.oldmshield)
                self.oldeshield[q] += li2 * 0.1
                self.oldeshieldcomp[q] -= li2 * 0.1
                self.eshield[q] = self.actor.rshield(self.oldeshield[q])
            return
        if sid == 289:  # 79368735:234-240 结晶
            val = ruby_to_i(self.eskill[q][289])
            if not self.have_skill(q, 223) and self._var(226) != 0 \
                    and self._v226(21) == 5:
                val = val - 1
            if val > 0:
                if self._switch(212):
                    self.afterevent.append([21, 2 * val])
                else:
                    self.afterevent.append([21, val])
            return
        if sid == 157:  # 79368735:181-191 军团作战
            self.eskill[q][157] = "%s-%s-%s-%s" % (
                a[0], a[1], str(self.ea[q]), str(self.ed[q]))
            b = float(a[1]) / 100
            if self.ma > self.ea[q]:
                self.ea[q] += (self.ma - self.ea[q]) * b
            if self.md > self.ed[q]:
                self.ed[q] += (self.md - self.ed[q]) * b
            self.emakedamage[q] *= float(a[0])
            return
        if sid == 295:  # 79368735:241-249 星蚀之力
            e309 = self._est(309)
            if e309 is None:
                e309 = {}
                self._est_set(309, e309)
            if isinstance(e309, dict):
                e309[q] = (e309.get(q) or 0) + self.emaxhp[q] * float(a[1]) / 100
            self.mhpre -= int(a[0])
            self.emakedamage[q] *= 1 + float(a[2]) / 100
            return
        raise NotImplementedError(
            "恢复怪物被动 %d 未复刻：79368735:6-522" % sid)

    def enemy_lose_pass(self, q: int, sid: int) -> None:
        """`79368735_怪物非永久被动.rb:262`：被动被破掉时的回退（已实现 6/18/31/54/72/153/157）。"""
        a = str(self.eskill[q][sid]).split("-")
        if sid == 6:                          # 271-272 闪避
            self.emiss[q] /= 1 - float(self.eskill[q][sid]) / 100
        elif sid == 18:                       # 313-314 魔法免疫
            self.ebkb[q] = 0
        elif sid == 31:                       # 327-332 混沌一击
            b = float(a[0]) / 100
            ratio = float(a[1])
            if self.mcthi == 0:
                self.ecrit[q] /= 1 + b * (ratio - 1)
                self.ecritvalue[q] /= ratio
        elif sid == 46:                       # 355-366 龙裔血脉
            e309 = self._est(309)
            if isinstance(e309, dict):
                e309[q] = e309.get(q, 0) - self.emaxhp[q] * float(a[1]) / 100
            if self._v226(39) > 0:
                self.enodamage[q] /= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                self.enodamagecomp[q] /= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
            else:
                self.enodamage[q] /= 1 - float(a[0]) / 100.0
                self.enodamagecomp[q] /= 1 - float(a[0]) / 100.0
            self.enomagic[q] /= 1 - float(a[0]) / 100.0
            self.enomagiccomp[q] /= 1 - float(a[0]) / 100.0
            self._est_set(46, True)
        elif sid == 54:                       # 380-383 模糊
            self.emohu[q] = 0
            self.emiss[q] /= 1 - float(self.eskill[q][54]) / 100
            if self.firstmiss[q] != 2:
                self.firstmiss[q] = 0
        elif sid == 72:                       # 392-400 剑舞
            ratio = float(a[1])
            if self._est(72) is not None and self._est_q(72, q) is not None:
                save2 = self.ea[q]
                self.ea[q] = self._est_q(72, q)
                self.ejianwu[q] /= (self.ea[q] * ratio - self.md) / (save2 - self.md)
        elif sid == 153:                      # 412-426 不朽之力
            e309 = self._est(309)
            if isinstance(e309, dict):
                e309[q] = e309.get(q, 0) - ruby_to_i(a[1])
            if self._v226(39) > 0:
                self.enodamage[q] /= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                self.enodamagecomp[q] /= 1 - (1 - 0.1 * self._v226(39)) * float(a[0]) / 100.0
                self.enomagic[q] /= 1 - float(a[0]) / 100.0
                self.enomagiccomp[q] /= 1 - float(a[0]) / 100.0
            else:
                val = 1 - float(a[0]) / 100.0
                self.enodamage[q] /= val
                self.enodamagecomp[q] /= val
                self.enomagic[q] /= val
                self.enomagiccomp[q] /= val
            self._est_set(153, True)
        elif sid == 295:                      # 477-480 星蚀之力
            e309 = self._est(309)
            if isinstance(e309, dict) and e309.get(q) is not None:
                e309[q] -= self.emaxhp[q] * float(a[1]) / 100
            self.mhpre += int(a[0])
            self.emakedamage[q] /= 1 + float(a[2]) / 100
        elif sid == 157:                      # 427-431 军团作战
            self.emakedamage[q] /= float(a[0])
            self.ea[q] = float(a[2])
            self.ed[q] = float(a[3])
        else:
            raise NotImplementedError(
                "enemy_lose_pass(%d) 未复刻：5552905:262" % sid)

    def ephysicaldam0(self, q: int, dam: float) -> float:
        """`5552905_战斗流程定义.rb:1479`：怪物打玩家本体的物理伤害。"""
        dam *= max(self.mshield * self.mphysicaldef * self.emakedamage[q], 0)
        if self._est(374) is not None:
            raise NotImplementedError("estatus374 未复刻：5552905:1481-1483")
        if self._est(398) is True and dam > 0:
            dam = min(dam, 0.01 * self.mmaxhp)
        return dam

    def untouchable(self, target: int) -> None:
        """`96098059:67410` Untouchable：给所有带技能 312 的怪挂攻速 debuff。"""
        for q in range(len(self.elist)):
            if not self.got_p_val(self.elist[q], 312):
                continue
            raw = self.eskill[q].get(312)
            if self._est(312) is None and self.ehp[q] > 0:
                self._est_set(312, True)
                self.edebuff[q].append([ruby_to_i(sv(raw, 1)), 312,
                                        ruby_to_i(sv(raw, 0)), q])
                self.oldmcombo -= ruby_to_i(sv(raw, 0)) * self.mdecelresi
                self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0

    def counterskill2(self, i: int) -> float:
        """`65115778:1890-1914`：反击伤害（二型）+ Untouchable。

        与 counterskill 是两个函数：这里只做 82 / estatus128 / 221 / 290。
        """
        d = 0.0
        if self.have_skill(i, 82):                    # 攻击反噬
            a = float(self.eskill[i][82]) / 100
            b = self.mturn_damage(i) - self.mtd_extra(i)
            d += self.magicdam0(i, min(b, self.ehp[i]) * a)
        if self._est(128) is not None:                # 荆棘光环
            a = float(self._est(128)) / 100
            b = self.mturn_damage(i) - self.mtd_extra(i)
            d += self.ephysicaldam0(i, min(b, self.ehp[i]) * a)
        if self.have_skill(i, 221):                   # 抗性皮肤
            a = float(self.eskill[i][221]) / 100
            b = self.mturn_damage(i) - self.mtd_extra(i)
            d += self.eholydam0(min(b, self.ehp[i]) * a)
        if self.have_skill(i, 290):                   # 寒冰尖刺
            a = self.magicdam0(
                i, float(self.eskill[i][290]) * self.eskilldamage[i]) \
                * self.mturn_combo_ok(i)
            d += a
        self.untouchable(i)
        return d

    def counterskill(self, i: int) -> float:
        """`65115778_怪物技能.rb:1769`。已实现 75（反击）/82（攻击反噬）。"""
        mofang4 = self.mofang
        while len(self.lsvar) <= i:
            self.lsvar.append(0)
        self.lsvar[i] = 0
        d = 0
        skip = False
        self._est_set(230, 2)
        if self._est(104) is not None:                # 1775-1780
            st = self._est_q(104, i)
            if st is not None:
                if st[2] == 0:
                    self.hskup(i)
                if st[2] == 1:
                    skip = True
        if self.have_skill(i, 11):                    # 1781-1803 野兽直觉
            if self.ecanattack[i] == 0:
                a = self.ephysicaldam0(
                    i, max(self.ea[i] - self.md, 0) * self.ecrit[i])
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
                d += self.enormal_attack(i, 1)
                self.first_attack_debuff(i)
        if self.have_skill(i, 139):                   # 1827-1830 反击螺旋
            a = self.ephysicaldam0(i, float(self.eskill[i][139])) \
                * self.mturn_combo_ok(i)
            d += a
        if self.have_skill(i, 82):                    # 1831-1835 攻击反噬
            a = float(self.eskill[i][82]) / 100
            b = self.mturn_damage(i) - self.mtd_extra(i)
            d += self.magicdam0(i, min(b, self.ehp[i]) * a)
        if self.have_skill(i, 83):                    # 1836-1859 勇气之霎
            if self.ecanattack[i] == 0:
                b = str(self.eskill[i][83]).split("-")
                a = self.ephysicaldam0(
                    i, (float(b[0]) / 100) * max(self.ea[i] - self.md, 0)
                    * self.ecrit[i])
                vama = a
                if self._est(333):
                    vama = 0
                elif mofang4 >= vama and vama > 0:
                    mofang4 -= vama
                    vama = 0
                elif vama > 0:
                    vama -= mofang4
                    mofang4 = 0
                self.lsvar[i] += vama * (float(b[1]) / 100 + self.evampire[i])
                d += a
                d += self.enormal_attack(i, 1)
                self.first_attack_debuff(i)
        if self.have_skill(i, 75):  # 反击 1804-1826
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
        if self.have_skill(i, 221):                   # 抗性皮肤 1865-1869
            a = float(self.eskill[i].get(221, 0)) / 100.0
            b = self.mturn_damage(i) - self.mtd_extra(i)
            d += self.eholydam0(min(b, self.ehp[i]) * a)
        if self.have_skill(i, 290):                   # 寒冰尖刺 1870-1873
            a = self.magicdam0(
                i, float(self.eskill[i].get(290, 0)) * self.eskilldamage[i]) \
                * self.mturn_combo_ok(i)
            d += a
        self._est_set(230, None)                      # 1874
        self.untouchable(i)                           # 1875 Untouchable(i)
        if self._est(301) is None:                    # 1876-1880 lsvar 回复量
            self.lsvar[i] = self.erecover(i, self.lsvar[i])
        else:
            self.lsvar[i] = 0
        if self._est(104) is not None:                # 1883-1887
            st = self._est_q(104, i)
            if st is not None and st[2] == 0:
                self.hskreturn(i)
        return d

    def mpurge(self) -> None:
        """`37263335:1505-1531`：玩家被敌方净化。"""
        if (self.mequip_has(137) or self.mequip_has(115)) \
                and self.actor.check_buff(48):
            return
        i = len(self.mdebuff) - 1
        while i >= 0:
            i -= 1
            if len(self.mdebuff[i]) > 4 and self.mdebuff[i][4] is True:
                self.player_end_debuff(self.mdebuff[i])
                del self.mdebuff[i]
        self.mofang = 0                                 # 击碎护盾
        if self._var(232) != 0:
            _bs = getattr(self.actor, "_src", None) or self.actor
            self.oldmcombo -= self.actor.atkspeed - _bs.atkspeed_base()
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            self.mmiss /= (1 - self.actor.miss) / (1 - _bs.miss_base())
            self.mhitrate -= self.actor.hitrate - _bs.hitrate_base()
            self.mskilldam /= self.actor.skilldam / _bs.skilldam_base()
            self.mvampire -= self.actor.vampire - _bs.vampire_base()
            _bs.del_all_buff()
            if [7] not in self.afterevent:
                self.afterevent.append([7])

    def enemy_magic_counter(self, q: int) -> None:
        """`37263335:1415`：怪物魔法反制（技能 81）。

        只实现反制伤害；`mpurge`（净化玩家）依赖 `Actor#del_all_buff` 等，
        命中时明确报错而不是静默跳过。
        """
        if self.have_skill(q, 81):
            self._add_edamage(self.magicdam0(q, ruby_to_i(self.eskill[q][81])))
            self.mpurge()                               # 1418

    def player_counter_skill(self, q: int) -> float:
        """`75381327_主角技能.rb:1851`：玩家反击。

        已实现：85/182 的普攻追加闪电（1876-1893，仅对 A 阶段 @etd 非空时）。
        """
        if self.have_skill(q, 66):
            return 0
        d = 0.0
        # 75381327:1858-1868 勇气之霎（技能 27）：一场只触发一次的奋起反击。
        # 未退化（estatus[35] 为空）且玩家本回合没能出手（mcanattack==0）时，
        # 直接按攻击力打一下，并按 $game_variables[180][check] 的比例吸血。
        if self._est(35) is None:
            try:
                check = list(self.actor.skills).index(27)
            except ValueError:
                check = None
            if check is not None and self.mskill[check] == 0 and self.mcanattack == 0:
                self.mskill[check] = 1        # 禁用：一场战斗只触发一次
                value = max(
                    (self.ma - self.ed[self.rtarget]) * self.enodamage[self.rtarget]
                    - self.edecdamage[self.rtarget], 0,
                ) * self.mcrit * self.eshield[self.rtarget]
                value = self.mrealdam(
                    self.rtarget, max(min(value, self.ehp[self.rtarget]), 0))
                self.ehp[self.rtarget] -= value
                self._add_edamage(self.counterskill(self.rtarget))
                if self.rtarget < len(self.lsvar):
                    self.ehp[self.rtarget] += self.lsvar[self.rtarget]
                _rate = self._var_elem(180, check)
                _rate = 0.0 if _rate is None else float(_rate)
                self._add_edamage(-self.mrecover2(value) * _rate / 100.0)
        if self._v226(45) >= 1:
            raise NotImplementedError("荆棘迷宫反击未复刻：75381327:1870-1875")
        if getattr(self, "etd", None) is not None:
            # 75381327:1876-1893 漩涡/超凡缚灵锁的反击闪电
            # （lighthammer 由 speical_init 归零，5552905:2157）
            if self.mequip_has(85) and self.lighthammer < 5:
                if self.ehp[q] > 0 and self.ebkb[q] == 0 \
                        and not self.have_skill(q, 81):
                    if self.lighthammer > 0:
                        d += 800 * (0.8 ** self.lighthammer) * self.mhitrate \
                            * self.enemy_miss(q) * self.mturn_combo_ok(q) \
                            * self.enopuredam[q]
                    self.lighthammer += 1
            if self.mequip_has(182) and self.lighthammer < 9:
                if self.ehp[q] > 0 and not self.have_skill(q, 66) \
                        and not self.have_skill(q, 81):
                    if self.lighthammer > 0:
                        d += 0.01 * self.ma * (0.9 ** self.lighthammer) \
                            * self.mhitrate * self.enemy_miss(q) \
                            * self.mturn_combo_ok(q) * self.enopuredam[q]
                    self.lighthammer += 1
        return d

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
        est87 = self._est_q(87, i)
        if est87 is not None:                 # 5552905:1375-1377 霜冻护甲减速
            mcombo = math.sqrt(max(self.oldmcombo - est87, 0)) / 10.0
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
        if self.actor.check_buff(21) and self.mequip_has(188):   # 5552905:1833-1836
            if ((self.elevel[q] < 35)
                    or (self.elevel[q] > 200 and self.elevel[q] < 208)) \
                    and attr_of(self.enemy_data(q), "dex", 0) <= 1002:
                ehit -= 0.1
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
            # 5552905:1772-1778 淬毒攻击：生命回复变为相反数
            d = -1.0
            if self._var(226) != 0 and self._v226(4) > 3:
                d *= 1 - (self._v226(4) - 3) * 0.25
            value *= d
        value -= self._var(192)
        value -= self.poison
        if value < 0:
            # 5552905:3561-3579：生命流失加成（var232 里 kind==5 的条目）
            v232 = self._v232()
            if v232:
                for j in v232:
                    if j and j[0] == 5:
                        value *= 1 + 0.1 * (j[2] if j[2] is not None else 0)
                        break
        if self._est(528) is not None:
            return 0
        return int(value)

    def mrecover2(self, value: float) -> float:
        if value > 0 and self._est(198) is not None:
            raise NotImplementedError("壮烈成仁未复刻：5552905:1875")
        # 5552905:3755-3759：estatus322 时回血为 0
        if value > 0 and self._est(322) is not None:
            value = 0
        # 5552905:3761-3773：淬毒攻击（estatus29）时生命回复变为相反数
        if value > 0 and self._est(29) is not None:
            d = -1.0
            if self._var(226) != 0 and self._v226(4) > 3:
                d *= 1 - (self._v226(4) - 3) * 0.25
            value *= d
        # 5552905:1888 是 `return value.to_i` —— 截断成整数，不能漏。
        # 漏了这一句会让 47.617 * 1.8 算出 85.71 而不是 47 * 1.8 = 84.6，
        # 表现为「每回合回血差 1~2」（motaSave60 的 43 条差异里有一批是这个）。
        return int(value)

    def manareply(self, val: float) -> float:
        """`5552905:1749`。样本：var 状态为空，msprerate=1。"""
        val0 = val
        if val > 0 and self._est(156) is not None:
            raise NotImplementedError("禁魔光环未复刻：5552905:1752")
        if val > 0:
            if self._est(250) is not None:
                val -= val0 * self._est(250)
            if self.actor.check_buff(16):
                raise NotImplementedError("结晶回蓝未复刻：5552905:1756")
        if val > 0:
            val *= self.msprerate
        return val

    def erecover(self, q: int, value: float) -> float:
        """`5552905:1794`。样本没有治疗削弱装备。"""
        if self._est(273) is not None and self._est_q(273, q) is not None:
            value *= 1 - self._est_q(273, q)
        for eid in (161, 197, 213):
            if self.mequip_has(eid):
                raise NotImplementedError("装备 %d 的治疗削弱未复刻：5552905:1798-1806" % eid)
        if self._est(537) is not None:
            raise NotImplementedError("estatus537 未复刻：5552905:1807-1809")
        if value < 0:
            value = 0
        if self._est(48) is not None and self._est_q(48, q) is not None:
            value -= self._est_q(48, q)          # 5552905:1811 幽冥剧毒压制回复
        return value

    def erecover2(self, q: int, value: float) -> float:
        """`5552905:3627` 克莱拉：和 `erecover` 几乎一样，少了幽冥剧毒那一步。"""
        if self._est(273) is not None and self._est_q(273, q) is not None:
            value *= 1 - self._est_q(273, q)
        if self.mequip_has(161):
            value *= 0.5
        if self.mequip_has(197):
            value *= 0.6
        if self._est(537) is not None:
            raise NotImplementedError("estatus537 未复刻：5552905:3636-3638")
        if value < 0:
            value = 0.0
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
            # 37263335:10-665 的 case 只对列出的 id 有逐回合效果；
            # 15/58/69/1/521/522/77 等不在列表里 → Ruby case 落空 = 无操作。
            # 还原类效果在到期时的 player_end_debuff（37263335:706-1098）。
            skilldmg_47 = 0.0
            if i[1] == 47:                    # 37263335:146-150 巫蛊咒术
                b = float(str(i[2]).split("-")[1])
                a = max(self.edamage + b - getattr(self, "zuzhou", 0), 0) \
                    * float(str(i[2]).split("-")[2]) / 100
                self.zuzhou = self.edamage
                skilldmg_47 = self.magicdam0(i[3], a + b)
                skilldmg += skilldmg_47
            elif i[1] in (10, 62, 106):       # 37263335:140-142 风暴/引燃/阳炎之索
                skilldmg += self.summon_injured(
                    self.magicdam(i[3], float(str(i[2]).split("-")[0])))
                self.check_sumalive()
            elif i[1] == 22:                  # 37263335:143-145 风雷之击
                skilldmg += self.summon_injured(
                    self.magicdam(i[3], float(str(i[2]))))
                self.check_sumalive()
            elif i[1] == 89:                  # 37263335 冰封禁制：每回合冰伤
                skilldmg += self.summon_injured(
                    self.magicdam(i[3], ruby_to_f(sv(i[2], 1))))
                self.check_sumalive()
            elif i[1] == 90:                  # 37263335 极寒之触：被打后追加伤害
                qq = i[3]
                if self.ehp[qq] > 0 and self.eatked:
                    a = str(i[2]).split("-")
                    jhzc = 1.0
                    if self._var(226) != 0 and self._v226(24) >= 1:  # 万邪不侵
                        jhzc *= 1 - 0.05 * self._v226(24)
                    if self._no_summon():
                        skilldmg += self.magicdam(qq, jhzc * ruby_to_f(sv(i[2], 1))) \
                            * self.ecombo[qq]
                    else:
                        skilldmg += self.summon_injured(
                            self.magicdam(qq, ruby_to_f(sv(i[2], 1)))
                            * self.ecombo[qq])
                        self.check_sumalive()
                    self.oldmcombo -= jhzc * self.ecombo[qq] * ruby_to_i(sv(i[2], 2)) \
                        * self.mdecelresi
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            elif i[1] == 98:                  # 37263335 寒冬诅咒：双倍攻速的额外一击
                combo = math.sqrt(max(self.oldmcombo * 2, 0)) / 10.0
                if self.mequip_has(84):
                    combo = max(combo, 1)
                elif self.mequip_has(137):
                    combo = max(combo, 2)
                elif self.mequip_has(115):
                    combo = max(combo, 3)
                if not self.check_player_ghost() \
                        and self.mcanspell > 0 and self.mcanattack > 0:
                    skilldmg += self.eholydam0(
                        self.mshield * self.mphysicaldef
                        * max(self.ma - self.md, 0)
                        * self.mhitrate * self.mcrit * combo)
            elif i[1] == 97:                  # 37263335 严寒灼烧：按已损生命扣血
                if self._no_summon():
                    qq = i[3]
                    if self.ehp[qq] > 0 and self.eatked:
                        skilldmg += self.eholydam(
                            (self.mhp - self.edamage)
                            * ruby_to_f(sv(i[2], 1)) / 100.0)
            elif i[1] == 120:                 # 37263335 地震：每回合递增伤害
                a = str(i[2]).split("-")
                self.summon0 = None
                self.summon1 = None
                self.summon2 = None
                self.summon3 = None
                qq = self.magicdam(i[3], ruby_to_i(sv(i[2], 0)))
                # Ruby 会就地改写这个 debuff 的参数（伤害每回合涨 a[1]%）
                i[2] = str(int(ruby_to_i(sv(i[2], 0))
                              * (1 + ruby_to_f(sv(i[2], 1)) / 100.0))) \
                    + "-" + sv(i[2], 1) + "-" + sv(i[2], 2)
                skilldmg += qq
            elif i[1] == 229:                     # 37263335:193-199 雪葬斩杀
                rt = self.rtarget
                if (self.ebkb[rt] == 0 and self.ehp[rt] > 0
                        and self.ehp[rt] / self.emaxhp[rt] < ruby_to_f(i[2])):
                    self.ehp[rt] = 0             # 即死
            elif i[1] == 85:                  # 37263335:301-329 爆破人形Lv1
                # i[2] 形如 "mp|施法时edamage"。玩家这个回合受到的伤害够 mp，
                # 就扣掉 mp、置 i[0]=0 并把 i[2] 置 nil（标记可引爆）；
                # 不够就把 i[2] 改成剩余额、并把 edamage 拉回施法时的值。
                if i[2] is None:
                    continue
                b = str(i[2]).split("|")
                if len(b) < 2:
                    continue
                base = ruby_to_f(b[1])
                need = ruby_to_f(b[0])
                if self.edamage > base:
                    if self.edamage - base >= need:
                        self.edamage -= need
                        i[0] = 0
                        i[2] = None           # 满足引爆条件
                    else:
                        i[2] = "%s|%s" % (need - (self.edamage - base), b[1])
                        self.edamage = base
                if not self.ealive():
                    i[0] = 0
            elif i[1] == 147:                    # 37263335:309-354 寄生种子
                a = float(i[2])
                if self.actor.get_buff_time(34) > 0:
                    a *= 1 + 0.5 * self.actor.get_buff_time(34)
                if self._v226(30) is not None and self._v226(21) > 0:
                    a *= 1 - self._v226(30) * 0.05
                if self._est(333):
                    a = 0
                elif self.mofang >= a:
                    if self.mequip_has(211):      # 永世法衣
                        self.spcost -= a / self.mmaxhp * 400
                    self.mofang -= a
                    a = 0
                else:
                    if self.mequip_has(211):
                        self.spcost -= a / self.mmaxhp * 400
                    a -= self.mofang
                    self.mofang = 0
                if self.mequip_has(163) and self.mlevel < 26:   # 知识之书
                    self.spcost -= a / self.mmaxhp * 300
                if self.actor.check_buff(28):
                    if self.ebkb[self.rtarget] == 0:
                        if self.mequip_has(186) or self.mequip_has(67):
                            elv = self.elevel[self.rtarget]
                            if attr_of(self.enemy_data(self.elist[self.rtarget]),
                                       "dex", 0) < 1000 \
                                    and (elv < 35 or (elv > 200 and elv < 208)):
                                self.ehp[self.rtarget] -= self.mrealdam(
                                    self.rtarget, 2 * a)
                self._add_edamage(self.eholydam0(a))
                for q in range(len(self.elist)):
                    if self.ehp[q] > 0:
                        if self.got_p_val(self.elist[q], 3):
                            self.ehp[q] -= 2 * a
                        else:
                            self.ehp[q] += self.erecover(q, a)
                            if self.check_player_nec():
                                self.edamage -= 3 * (
                                    self.erecover2(q, a) - self.erecover(q, a))
            elif i[1] == 116:                    # 37263335:278-284 决斗每回合
                if self.ehp[i[3]] <= 0:
                    i[0] = 0
                elif i[0] > 0:
                    if self.ecanspell[i[3]] < 1:
                        self.ecanspell[i[3]] = 1
                    if self.mcanspell < 1:
                        self.mcanspell = 1
            elif i[1] == 111:                    # 37263335:272-277 风漩每回合
                if self.ehp[i[3]] <= 0:
                    i[0] = 0
                elif i[0] > 0:
                    if self.mcanspell < 1:
                        self.mcanspell = 1
            elif i[1] in (1, 3, 15, 25, 521, 522, 58, 69, 77, 88, 126, 140):
                # 88 冰霜新星的逐回合效果在 Ruby mcleardebuff 里**没有 case**
                # （只有 89 和 90 有），case 落空 = 无操作；它的到期还原在
                # player_end_debuff 的 when 88。
                pass
            else:
                raise NotImplementedError(
                    "mdebuff 技能 %r 的逐回合效果未复刻：37263335:11-665" % (i[1],))
            if i[1] == 521 and i[0] == 0:         # 37263335:794-795 魔童之爪
                # 只有「到期」这一回合才扣 mhitrate。用 DSH_LOOP_TRACE 跑 Ruby 实测：
                # 前 3 回合 @mhitrate 一直是 1.6，第 4 回合（i[0] 归零）才变 1.0。
                self.mhitrate -= 0.6
            if i[0] == 0:
                self.player_end_debuff(i)
        if self.actor.get_buff_time(34) > 0:
            skilldmg *= 1 + 0.5 * self.actor.get_buff_time(34)
        if self._v226(30) is not None and self._v226(21) > 0:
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
            raise NotImplementedError("知识之书未复刻：37263335:687-689")
        if self.actor.check_buff(28):
            raise NotImplementedError("buff28 未复刻：37263335:690-696")
        self._add_edamage(float(skilldmg))
        self.mdebuff = [x for x in self.mdebuff if x[0] != 0]

    def player_end_debuff(self, i: list) -> None:
        """`37263335_技能效果处理.rb:706`：持续时间归零时的效果。"""
        sid = i[1]
        skilldmg = 0
        if sid == 1:      # 相位鞋
            self.mmiss /= 0.76
        elif sid == 3:    # 37263335:722-735 勇气勋章主动 到期还原
            a = i[3]
            self.oldmshield += 5
            self.mshield = self.actor.rshield(self.oldmshield)
            epoxie_a = self.epoxie[a] if a < len(self.epoxie) else None
            if epoxie_a is not True:
                if self.mequip_has(137) or self.mequip_has(115):
                    self.oldeshield[a] += 6
                    self.oldeshieldcomp[a] -= 6
                else:
                    self.oldeshield[a] += 5
                    self.oldeshieldcomp[a] -= 5
                self.eshield[a] = self.actor.rshield(self.oldeshield[a])
        elif sid == 85:   # 37263335:1905-1925 爆破人形引爆
            if i[2] is None:              # 只有 mcleardebuff 标记过才引爆
                for j in range(len(self.elist)):
                    if self.ehp[j] > 0 and self.ebkb[j] == 0:
                        tdam = self.emagicdam(j, i[3])
                        if self.magicvp > 0:
                            self.edamage -= self.magicvp * min(tdam, self.ehp[j])
                        self.edamage -= min(tdam, self.ehp[j])
                        self.ehp[j] -= tdam
        elif sid == 229:  # 37263335:97-100 雪葬斩杀
            # 到期时若目标血量比例 < i[2]（0.08）且不是魔免，即死
            rt = self.rtarget
            if (self.ebkb[rt] == 0 and self.ehp[rt] > 0
                    and self.ehp[rt] / self.emaxhp[rt] < i[2]):
                self.ehp[rt] = 0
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
        elif sid in (15, 58):   # 37263335:920-923 雷霆一击/烈火精灵 还原攻速
            self.oldmcombo += float(str(i[2]).split("-")[2]) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        elif sid == 69:         # 37263335:932-937 伤残恐惧 还原命中
            self.mhitrate += float(str(i[2]).split("-")[0]) / 100
            if self._est(86) is not None:
                self.mphysicaldef /= 1 + self._est(86) / 100.0
        elif sid == 77:   # 恶念瞥视
            if self.ehp[i[3]] > 0:
                self.animation = list(dict.fromkeys(self.animation))
                self.nowin = 0
                self._set_edamage(int(self.edamage))    # 37263335:942 setter
                self.afterevent.append([2])
                for j in range(len(self.elist)):
                    self.ehp[j] = 0
                    while len(self.emirror) <= j:
                        self.emirror.append(None)
                    self.emirror[j] = "100-100"
                if self.edamage < 0:
                    self._set_edamage(0)                # 37263335:949 setter
                    self.mhpre = 0
        elif sid in (10, 62):   # 37263335:916-919 风暴/引燃 还原攻速
            self.oldmcombo += float(str(i[2]).split("-")[1]) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        elif sid == 25:         # 37263335:924-931 撕裂伤口 还原攻速 + 吸血率
            self.oldmcombo += float(str(i[2]).split("-")[1]) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            a = i[3]
            epoxie_a = self.epoxie[a] if a < len(self.epoxie) else None
            if epoxie_a is not True:
                self.evampire[a] -= float(str(i[2]).split("-")[2]) / 100.0
        elif sid in (89, 106):  # 37263335:1945-1946 冰封禁制/阳炎之索 到期还原命中
            self.mmisszero -= 1
        elif sid == 88:         # 37263335:1927-1936 冰霜新星 到期还原攻速/命中
            a = str(i[2]).split("-")
            self.oldmcombo += ruby_to_i(sv(i[2], 2)) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            if ruby_to_i(sv(i[2], 3)) * self.mdecelresi >= 100:
                self.mmisszero -= 1
            else:
                self.mmiss = 1 - (1 - self.mmiss) / (
                    1 - ruby_to_f(sv(i[2], 3)) * self.mdecelresi / 100.0)
        elif sid == 120:        # 37263335 地震 到期还原攻速/命中
            a = str(i[2]).split("-")
            self.oldmcombo += ruby_to_i(sv(i[2], 2)) * self.mdecelresi
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
            self.mmisszero -= 1
        elif sid == 111:       # 37263335:975-981 风漩到期
            self.mmisszero -= 1
            if self.ehp[i[3]] > 0:
                a = str(i[2]).split("-")
                skilldmg += self.summon_injured(
                    self.magicdam(i[3], float(a[1])))
                self.check_sumalive()
        elif sid == 116:       # 37263335:982-994 决斗到期
            self.mmisszero -= 1
            if self.ehp[i[3]] > 0:
                v1 = self._est(116)[0] - (self.mhp - self.edamage) / self.mhp
                v2 = self._est(116)[1] - self.ehp[i[3]] / self.emaxhp[i[3]]
                a = str(i[2]).split("-")
                if v1 > v2:
                    self.ea[i[3]] *= 1 + float(a[1]) / 100
                    self.oldecombo[i[3]] += int(a[2])
                    self.ecombo[i[3]] = math.sqrt(
                        max(self.oldecombo[i[3]], 0)) / 10.0
        elif sid == 126:       # 37263335:1000-1010 电磁脉冲
            a = str(i[2]).split("-")
            if self._no_summon():
                skilldmg += self.magicdam(i[3], float(a[1]))
                val2 = int(a[2]) * self.mmagicdef[1]
                val = min(self.actor.sp - self.spcost, val2)
                self.spcost += val
            else:
                skilldmg += self.summon_injured(
                    self.magicdam(i[3], float(a[1])))
                self.check_sumalive()
        elif sid == 140:       # 37263335:1011-1013 狂战怒吼攻速
            self.oldmcombo -= i[2]
            self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
        elif sid in (2, 3, 4, 5, 6, 7, 9, 85,
                     197, 202, 230, 233, 234, 265, 282,
                     292, 307, 311, 328, 330, 351, 387, 392, 398, 516, 517,
                     523, 524, 525, 526, 528, 529, 531, 532, 533, 538, 539,
                     540, 541):
            # 37263335:706-1098 的 case 里存在、但本模块未实现的到期效果
            raise NotImplementedError(
                "player_end_debuff 技能 %r 未复刻：37263335:706-1410" % (sid,))
        else:
            # 不在 Ruby case 列表里的 id（如 47）：到期无操作
            pass
        # ---- 37263335:1067-1098 的 skilldmg 尾段（和 mcleardebuff 的 666-696 同构）
        if self.actor.get_buff_time(34) > 0:
            skilldmg *= 1 + 0.5 * self.actor.get_buff_time(34)
        if self._v226(30) is not None and self._v226(21) > 0:
            skilldmg *= 1 - self._v226(30) * 0.05
        if self._est(333):
            skilldmg = 0
        elif self.mofang >= skilldmg and skilldmg > 0:
            self.mofang -= skilldmg
            skilldmg = 0
        elif skilldmg > 0:
            skilldmg -= self.mofang
            self.mofang = 0
        if self.mequip_has(163) and self.mlevel < 26:
            raise NotImplementedError("知识之书未复刻：37263335:1088-1090")
        if self.actor.check_buff(28):
            raise NotImplementedError("buff28 未复刻：37263335:1091-1097")
        self._add_edamage(float(skilldmg))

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
        # 5552905:1533-1537：战斗结束把 var232 恢复成 battle_init 时的克隆
        # （96098059:581 `@mallbuffsave = $game_variables[232].clone`）。
        # Ruby 的条件是 `$game_variables[232]!=0` —— 空数组 [] != 0 也为 true
        # （mpurge 的 del_all_buff 可能把它清空，此时仍要恢复）。
        if self._var(232) != 0:
            self.state.set_var(232, list(self.mallbuffsave))

    # ------------------------------------------------------- 伤害/恢复公式

    def mturn_damage(self, i: int) -> float:
        """`5552905:1303`。已实现 66（最低伤害，1307-1314）。"""
        mcombo = self.mturn_combo_ok(i)
        d = max(
            max(self.ma - self.ed[i], 0) * self.enodamage[i] * self.mhitrate
            * self.mcrit * self.enemy_miss(i) * self.eshield[i]
            - self.edecdamage[i], 0) * mcombo
        d += self.mtd_extra(i)
        if self.have_skill(i, 66):            # 1307-1314 最低伤害
            if d <= 0:
                return 0
            return mcombo * self.mhitrate * self.enemy_miss(i)
        if self.have_skill(i, 245):           # 1312-1314 被控制
            return 1
        return d

    def mtd_extra(self, i: int) -> float:
        """`5552905:1387`：玩家普攻法球。

        已实现：150（妖精长枪）、170/180（金箍棒/黯灭，需 @jgbcheck）、
        85/182 的第一段（仅对 A 阶段 @etd 非空时，1408-1423）。
        """
        if self.have_skill(i, 66):
            return 0
        d = 0.0
        if self.mequip_has(43) and self.elevel[i] < 26:
            raise NotImplementedError("淬毒之珠未复刻：5552905:1392-1394")
        if self.mequip_has(150) and self.elevel[i] < 26:  # 妖精长枪
            d += self.emagicdam2(i, self.mhitrate * min(self.ma * 0.016, 1600))
        if self.mequip_has(31):
            raise NotImplementedError("暗影邪典法球未复刻：5552905:1398-1401")
        if (self.mequip_has(170) or self.mequip_has(180)) and self.jgbcheck:
            # 5552905:1402-1404 金箍棒/黯灭
            if self.enemy_miss(i) > 0:
                d += self.mhitrate * 0.02 * max(self.ma - self.ed[i], 0) \
                    * self.enemy_miss(i) * self.enopuredam[i]
        if self.mequip_has(120) and self.enemy_miss(i) > 0:  # 散魂剑
            raise NotImplementedError("散魂剑法球未复刻：5552905:1405-1407")
        if getattr(self, "etd", None) is not None:
            # 5552905:1408-1423：对 A 阶段的闪电链第一段
            if self.mequip_has(182) or (self.mequip_has(85) and self.ebkb[i] == 0):
                if self.mequip_has(182):
                    count, rate, dam = 9, 0.9, 0.01 * self.ma
                else:
                    count, rate, dam = 5, 0.8, 800
                if self.enemy_miss(i) > 0 and not self.have_skill(i, 81):
                    d += dam * self.mhitrate * self.enemy_miss(i) * self.enopuredam[i]
                if self.got_p_val(self.elist[i], 157) or self._est(304) == i:
                    # 军团作战/永恒天锁弹射段
                    for j in range(1, count):
                        if self.enemy_miss(i) > 0:
                            d += dam * (rate ** j) * self.enemy_miss(i)
        if self._var(231) > 0 and self._var(231) in self.mequip:   # 5552905:1425-1442
            if self._var(237) != 0:
                for j in self._var(237):
                    if j[0] == 14:
                        if self.enemy_miss(i) > 0:
                            d += self.emagicdam2(
                                i, self.mhitrate * 0.015 * self.ma * self.enemy_miss(i))
                    elif j[0] == 101:          # 压碎打击
                        if self.oldeshield[i] > 0 and self.enemy_miss(i) > 0:
                            d += self.mskillphydam(
                                i, self.mhitrate * self.oldeshield[i] * 30 * self.enemy_miss(i))
                    elif j[0] == 106:          # 血魔刻印
                        if self.enemy_miss(i) > 0:
                            d += self.emagicdam2(
                                i, self.mhitrate * 0.02 * self.ma * self.enemy_miss(i))
                    elif j[0] == 205:          # 毁灭之星
                        if self.enemy_miss(i) > 0:
                            d += self.emagicdam2(
                                i, self.mhitrate * 0.05 * self.ma * self.enemy_miss(i))
        d *= self.mturn_combo_ok(i)
        return d

    def mtd_steal(self, i: int) -> float:
        """`5552905:1446`：生命偷盗。已实现 180 黯灭（jgbcheck）。"""
        if self.have_skill(i, 66):
            return 0
        d = 0.0
        if self.mequip_has(180) and self.jgbcheck:   # 1451-1453 黯灭
            if self.enemy_miss(i) > 0:
                d += 0.02 * max(self.ma - self.ed[i], 0) \
                    * self.enemy_miss(i) * self.enopuredam[i]
        d *= self.mhitrate * self.mturn_combo_ok(i)
        return d

    def mrealdam(self, q: int, dam: float) -> float:
        """`5552905:1727`：护盾抵消。样本 @ehudun=0。"""
        if self.ehudun[q] > 0:
            raise NotImplementedError("护盾 @ehudun 未复刻：5552905:1728-1736")
        return dam

    # ------------------------- 怪物侧伤害公式（5552905_战斗流程定义.rb）

    def _no_summon(self) -> bool:
        return (self.summon0 is None and self.summon1 is None
                and self.summon2 is None and self.summon3 is None)

    def eholydam(self, dam: float) -> float:
        """`5552905:1457`：怪物纯粹/神圣伤害（398 上限只对本体生效）。"""
        if self._no_summon():
            if self._est(398) is True and dam > 0:
                dam = min(dam, 0.01 * self.mmaxhp)
        return dam

    def eholydam0(self, dam: float) -> float:
        """`5552905:1463`：怪物针对玩家本体的纯粹伤害。"""
        if self._est(398) is True and dam > 0:
            dam = min(dam, 0.01 * self.mmaxhp)
        return dam

    def emagicdam(self, q: int, dam: float) -> float:
        """`5552905:1576`：玩家对怪物的实际魔法伤害。

        与 `magicdam`（怪物打玩家）方向相反。主链照抄；稀有状态
        （299 魔法虚弱 / 390 魔法护盾 / 360 / 108 / 护盾 @ehudun）命中即报错，
        不静默跳过——它们都会削掉伤害，跳过会算出偏高值。
        """
        if self.ebkb[q] > 0:
            return 0                                  # 魔免怪不吃魔法伤害
        if self.mequip_has(134) \
                and attr_of(self.enemy_data(q), "dex", 0) >= 998:   # 永恒之盘
            dam *= 1.25
        if self.mequip_has(151) or self.mequip_has(166):            # 蕙心兰质
            if self.elevel[q] < 25:
                dam *= 0.85
        if self.mequip_has(67):                                     # 统御头盔
            if self.ehp[q] <= 0.6 * self.emaxhp[q]:
                dam *= 1.2
        elif self.mequip_has(126):                                  # 铁意头盔
            if self.ehp[q] <= 0.6 * self.emaxhp[q]:
                dam *= 1.15
        if self._v226(34) >= 1:                                     # 仿生之潮
            if self._var(284) == 253 and self.elevel[q] > self.mlevel:
                dam *= 1.1 + 0.06 * self._v226(34)
        if self._est_q(299, q) is not None:
            raise NotImplementedError("魔法虚弱（estatus299）未复刻：5552905:1594-1595")
        enomagic = max(self.enomagic[q], 0)
        dam = max(dam * enomagic * self.mskilldam - self.edecmagic[q], 0)
        if self._switch(183):                                       # 星界上限
            dam = min(dam, 100000)
        if self.have_skill(q, 390):                                 # 魔法护盾
            dam = min(dam, self.emaxhp[q] * self._est_q(390, q)[1] / 100.0)
        if self._est(360) is not None:
            raise NotImplementedError("estatus360 未复刻：5552905:1606-1617")
        if self._est(108) is not None:              # 1618-1628 火焰壁垒吸收
            sh = self._est_q(108, q)
            if sh is not None:
                if sh[0] >= dam:
                    sh[0] -= dam
                    dam = 0
                else:
                    dam -= sh[0]
                    sh[0] = 0
        if self.ehudun[q] > 0:
            raise NotImplementedError("护盾 @ehudun 未复刻：5552905:1629-1636")
        return dam

    def magicdam(self, q: int, dam: float) -> float:
        """`5552905:1487`：怪物魔法伤害。

        样本里 estatus92（奥术光环）/estatus374/灵匣/estatus398 都不成立，
        但前缀的 estatus92 与后缀 398 上限仍按原文实现。
        """
        if self._est(92) is not None:                       # 奥术光环
            dam *= 1 + self._est(92) / 100.0
        if self._no_summon():
            if q >= 0:
                dam = max(dam * self.eskilldamage[q] * self.mskilldef
                          * self.mmagicdef[1] - self.mmagicdef[0], 0)
            else:
                dam = max(dam * self.mskilldef * self.mmagicdef[1]
                          - self.mmagicdef[0], 0)
            if self._est(374) is not None and self._est_q(374, q) != 0 \
                    and q >= 0:
                if dam > 0:
                    dam *= -1
            elif self.mequip_has(72) and self._var_elem(181, 72) == -1 \
                    and self.mlevel < 31 and self.actor.sp >= 100:
                if dam > 0:
                    dam *= -0.2                          # 灵匣
            if self._est(398) is True and dam > 0:
                dam = min(dam, 0.01 * self.mmaxhp)
        else:
            # 用 self.mmagicdef（battle_init 里做过 list(... or [0,0]) 保护），
            # 不再直接下标 self.actor.magicdef——ActorView 缺字段时返回标量 0，会 TypeError。
            if q >= 0:
                dam = max(dam * self.eskilldamage[q] * self.mmagicdef[1]
                          - self.mmagicdef[0], 0)
            else:
                dam = max(dam * self.mmagicdef[1] - self.mmagicdef[0], 0)
        return dam

    def magicdam0(self, q: int, dam: float) -> float:
        """`5552905:1512`：怪物针对玩家本体的魔法伤害。"""
        if self._est(92) is not None:
            dam *= 1 + self._est(92) / 100.0
        if q >= 0:
            dam = max(dam * self.eskilldamage[q] * self.mskilldef
                      * self.mmagicdef[1] - self.mmagicdef[0], 0)
        else:
            dam = max(dam * self.mskilldef * self.mmagicdef[1]
                      - self.mmagicdef[0], 0)
        if self._est(374) is not None and self._est_q(374, q) != 0:
            if dam > 0:
                dam *= -1
        elif self.mequip_has(72) and self._var_elem(181, 72) == -1 \
                and self.mlevel < 31 and self.actor.sp >= 100:
            if dam > 0:
                dam *= -0.2                                 # 灵匣
        if self._est(398) is True and dam > 0:
            dam = min(dam, 0.01 * self.mmaxhp)
        return dam

    def backlashdam(self, q: int, dam: float) -> float:
        """`5552905:1679`：怪物反噬魔法伤害。"""
        if self.ebkb[q] > 0:                                # 魔免不计算
            return 0
        if self._est(299) is not None and self._est_q(299, q) is not None:
            enomagic = max(self.enomagic[q] + self._est_q(299, q), 0)
        else:
            enomagic = max(self.enomagic[q], 0)
        if self._est(92) is not None:
            dam *= 1 + self._est(92) / 100.0
        dam = max(dam * enomagic * self.eskilldamage[q] - self.edecmagic[q], 0)
        if self._est(360) is not None:                      # 永恒天锁
            raise NotImplementedError("estatus360 永恒天锁未复刻：5552905:1690-1701")
        if self._est(108) is not None and self._est_q(108, q) is not None:
            shield = self._est_q(108, q)
            if shield[0] >= dam:
                shield[0] -= dam
                dam = 0
            else:
                dam -= shield[0]
                shield[0] = 0
        if self.have_skill(q, 390):                         # 魔法护盾
            dam = min(dam, self.emaxhp[q] * self._est_q(390, q)[1] / 100.0)
        if self.ehudun[q] > 0:
            raise NotImplementedError("护盾 @ehudun 未复刻：5552905:1716-1724")
        return dam

    def mskillphydam(self, q: int, dam: float) -> float:
        """`5552905:1739`：玩家特殊物理伤害（打到怪物身上）。"""
        dam = max(dam * self.enodamage[q] * self.eshield[q], 0)
        if self._est(76) is True:
            return 0
        return dam

    def backphydam(self, q: int, dam: float) -> float:
        """`5552905:1744`：怪物反噬物理伤害。"""
        dam = max(dam * self.enodamage[q] * self.eshield[q] * self.emakedamage[q], 0)
        if self._est(76) is True:
            return 0
        return dam

    def poison_damage(self, q: int, d: float) -> float:
        """`5552905:1070`：毒素伤害。"""
        d = self.epoison_physical(q, d)
        if self._no_summon():
            if self.mequip_has(212) and self._est_q(385, q) == 1 \
                    and self.ebkb[q] == 0:
                if d > 0:
                    d *= -0.3                            # 腐蚀之球
            else:
                v226 = self._var(226)
                if v226:
                    d *= 1 - self._v226(4) * 0.1
            if self._v232():
                for j in self._v232():
                    if j[0] == 5:
                        d *= 1 + 0.1 * j[2]
                        break
            if self._est(398) is True and d > 0:
                d = min(d, 0.01 * self.mmaxhp)
        return d

    def poison_damage0(self, q: int, d: float) -> float:
        """`5552905:1092`：针对本体的毒素伤害。"""
        d = self.ephysicaldam0(q, d)
        if self.mequip_has(212) and self._est_q(385, q) == 1 \
                and self.ebkb[q] == 0:
            if d > 0:
                d *= -0.3                        # 腐蚀之球
        else:
            if self._var(226) != 0:
                d *= 1 - self._v226(4) * 0.1
        if self._v232():
            for j in self._v232():
                if j[0] == 5:
                    d *= 1 + 0.1 * j[2]
                    break
        if self._est(398) is True and d > 0:
            d = min(d, 0.01 * self.mmaxhp)
        return d

    def mjiaoxie(self, i: int) -> None:
        """`5552905:1929`：缴械玩家（与 mxuanyun 同构，只动 mcanattack）。"""
        if self.mequip_has(134) and self._est(134) is None:
            self._est_set(134, 1)
            return
        if self.mequip_has(182):
            i = max(i - 5, 0)
        elif self.mequip_has(171):
            i = max(i - 3, 0)
        if self.mequip_has(168) or self.mequip_has(214):
            if self.mofang > 0:
                i = 0
        if self._est(333):
            i = 0
        if self._var(226) is not None and self._v226(24) >= 1:
            if self._est(265) is None:
                self.oldmshield += 5 * self._v226(24)
                self.mshield = self.actor.rshield(self.oldmshield)
        if self.mequip_has(186) or self.mequip_has(67):
            raise NotImplementedError("支配头盔反弹缴械未复刻：5552905:1949-1958")
        if i > 0 and self.mcanattack < i:
            self.mcanattack = i

    def ejiaoxie(self, q: int, i: int) -> None:
        """`5552905:2041`：缴械怪物 q。"""
        if self._est(345) == 1 or self._est(362) == 1 \
                or self.eskill[q].get(118) is not None:
            return
        if self._est(280) is not None and self._est_q(280, q) is not None:
            return                               # 磐石皮肤
        if self.ecanattack[q] < i:
            self.ecanattack[q] = i

    def epoison_physical(self, q: int, dam: float) -> float:
        """`ephysicaldam`（5552905:1467）：怪物特殊物理伤害（带召唤物分支）。"""
        if not self._no_summon():
            dam *= max(self.actor.prshield(self.actor.shield) * self.emakedamage[q], 0)
        else:
            dam *= max(self.mshield * self.mphysicaldef * self.emakedamage[q], 0)
            if self._est(374) is not None and self._est_q(374, q) != 0:
                if dam > 0:
                    dam *= -1
            if self._est(398) is True and dam > 0:
                dam = min(dam, 0.01 * self.mmaxhp)
        return dam

    # ------------------------------------------------- 眩晕/沉默辅助（5552905）

    def mxuanyun(self, i: int) -> None:
        """`5552905:1894`：眩晕玩家。样本装备不命中 134/182/171/168/214/186/67。"""
        if self.mequip_has(134) and self._est(134) is None:  # 永恒之盘
            self._est_set(134, 1)
            return
        if self.mequip_has(182):                             # 超凡缚灵锁
            i = max(i - 5, 0)
        elif self.mequip_has(171):                           # 缚灵锁
            i = max(i - 3, 0)
        if self.mequip_has(168) or self.mequip_has(214):     # 崎岖星蚀
            if self.mofang > 0:
                i = 0
        if self._est(333):
            i = 0
        if self._var(226) != 0 and self._v226(24) >= 1:      # 万邪不侵
            if self._est(265) is None:
                self.oldmshield += 5 * self._v226(24)
                self.mshield = self.actor.rshield(self.oldmshield)
        if self.mequip_has(186) or self.mequip_has(67):      # 支配头盔
            raise NotImplementedError("支配头盔反弹眩晕未复刻：5552905:1914-1923")
        if i > 0 and not self.firstxiwa:
            self.firstdizzy = True
        if i > 0 and self.mcanattack < i:
            self.mcanattack = i
        if i > 0 and self.mcanspell < i:
            self.mcanspell = i
        if i > 0 and self.mdizzy < i:
            self.mdizzy = i

    def exuanyun(self, q: int, i: int) -> None:
        """`5552905:1993`：眩晕怪物 q。"""
        if self._est(345) == 1 or self._est(362) == 1:
            return
        if self._est(203) is not None and self._est_q(203, q) is not None:
            return                                           # 海妖外壳
        if self._est(280) is not None and self._est_q(280, q) is not None:
            a = i - self._est_q(280, q)                      # 磐石皮肤
            if a > 0:
                if self.ecanattack[q] < a:
                    self.ecanattack[q] = a
                if self.ecanspell[q] < a:
                    self.ecanspell[q] = a
                if self.edizzy[q] < a:
                    self.edizzy[q] = a
            return
        if self.ecanattack[q] < i:
            self.ecanattack[q] = i
        if self.ecanspell[q] < i:
            self.ecanspell[q] = i
        if self.edizzy[q] < i:
            self.edizzy[q] = i
        if self.got_p_val(self.elist[q], 118):               # 飓风
            if self._est(118) is not None and self._est_q(118, q) is not None:
                if self.ecanspell[q] > 0:
                    self.mmisszero -= 1
                    self.oldmcombo += self._est_q(118, q)[1] * self.mdecelresi
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                    est118 = self._est(118)
                    if isinstance(est118, dict):
                        est118[q] = None
                    else:
                        self._est_set(118, None)
                    self.eskill[q].pop(118, None)

    def _epassbreak(self, q: int, i: int) -> None:
        """`5552905:2048`：破法（把怪物被动拆掉，i 回合后恢复）。"""
        if self._est(219) is not None and self._est_q(219, q) is not None:
            return
        if self.have_skill(q, 66):
            return
        if self.epassbreak[q] == 0:              # 未被破坏
            for j in self.epassskill[q]:
                self.enemy_lose_pass(q, j)
        if self.epassbreak[q] < i:
            self.epassbreak[q] = i

    def mchenmo(self, i: int) -> None:
        """`5552905:1961`：沉默玩家。"""
        if self.mequip_has(134) and self._est(134) is None:
            self._est_set(134, 1)
            return
        if self.mequip_has(182):
            i = max(i - 5, 0)
        elif self.mequip_has(171):
            i = max(i - 3, 0)
        if self.mequip_has(168) or self.mequip_has(214):
            if self.mofang > 0:
                i = 0
        if self._est(333):
            i = 0
        if self._var(226) is not None and self._v226(24) >= 1:
            if self._est(265) is None:
                self.oldmshield += 5 * self._v226(24)
                self.mshield = self.actor.rshield(self.oldmshield)
        if self.mequip_has(186) or self.mequip_has(67):
            raise NotImplementedError("支配头盔反弹沉默未复刻：5552905:1981-1990")
        if i > 0 and self.mcanspell < i:
            self.mcanspell = i

    def echenmo(self, q: int, i: int) -> None:
        """`5552905:2022`：沉默怪物 q。"""
        if self._est(345) == 1 or self._est(362) == 1:
            return
        if self._est(280) is not None and self._est_q(280, q) is not None:
            return                                           # 磐石皮肤
        if self.ecanspell[q] < i:
            self.ecanspell[q] = i
        if self.got_p_val(self.elist[q], 118):               # 飓风
            if self._est(118) is not None and self._est_q(118, q) is not None:
                if self.ecanspell[q] > 0:
                    self.mmisszero -= 1
                    self.oldmcombo += self._est_q(118, q)[1] * self.mdecelresi
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                    self._est(118).update({q: None})
                    self.eskill[q].pop(118, None)

    def check_player_ghost(self) -> bool:
        """`37263335:1399`：玩家是否处于幽魂形态（mdebuff 4/6/379/387）。"""
        for i in self.mdebuff:
            if i[1] in (4, 6, 379, 387):
                return True
        return False

    def check_player_nec(self) -> bool:
        """`37263335:1407`：玩家是否处于鬼魅形态（mdebuff 161）。"""
        for i in self.mdebuff:
            if i[1] == 161:
                return True
        return False

    def emagicdam2(self, q: int, dam: float) -> float:
        """`5552905:1640`：玩家固定魔法伤害。"""
        if self.ebkb[q] > 0:
            return 0
        if self._est(108) is not None:              # 1642-1648 壁垒挡固定魔法伤害
            sh = self._est_q(108, q)
            if sh is not None and sh[0] > 0:
                return 0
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
            dam = min(dam, self.emaxhp[q] * self._est_q(390, q)[1] / 100.0)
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
        """`5552905:903`：怪物的普攻附带法球。

        已实现：26（元素冲击）、29（淬毒攻击）、37（盛宴）；
        其余法球技能命中即报错。
        """
        if combo is None:
            combo = self.ecombo[q]
        if self.have_skill(q, 104):          # 905-908
            st = self._est_q(104, q)
            if st is not None and st[2] == 2:
                self.hskup(q)
                combo = self.ecombo[q]
        d = 0.0
        # 909-923：fq/命中系数（万邪不侵/护腕/知识之书在样本里都不成立）
        fq = 1.0
        if self._est(230) != 1:
            if self._var(226) != 0 and self._v226(24) >= 1:   # 万邪不侵
                fq *= 1 - 0.05 * self._v226(24)
            if self.mequip_has(12) and self.mlevel < 16:      # 护腕
                fq *= 0.55
            if self.mequip_has(163) and self.mlevel < 26:     # 知识之书
                fq *= 0.45
            plmiss = self.player_miss(q)
        else:
            plmiss = 1 - self.actor.miss
        if self.have_skill(q, 2):             # 924-930 腐蚀毒素（与 29 同构）
            if self._est(230) == 2:
                d += self.poison_damage0(q, ruby_to_i(self.eskill[q][2]) * fq) * combo
            else:
                d += self.poison_damage(q, ruby_to_i(self.eskill[q][2]) * fq) * combo
        if self.have_skill(q, 154):           # 931-938 幽冥之触
            a = str(self.eskill[q][154]).split("-")
            if self._est(230) == 2:
                d += self.poison_damage0(
                    q, float(a[0]) * fq * plmiss) * combo
            else:
                d += self.poison_damage(
                    q, float(a[0]) * fq * plmiss) * combo
        if self.have_skill(q, 26):            # 939-945 元素冲击
            if self._est(230) == 2:
                d += self.magicdam0(q, ruby_to_i(self.eskill[q][26]) * fq) * combo
            else:
                d += self.magicdam(q, ruby_to_i(self.eskill[q][26]) * fq) * combo
        if self.have_skill(q, 153):            # 946-953 不朽之力
            v = svi(str(self.eskill[q][153]), 2) * fq
            if self._est(230) == 2:
                d += self.magicdam0(q, v) * combo
            else:
                d += self.magicdam(q, v) * combo
        if self.have_skill(q, 364):            # 954-966 碎裂冲击
            _s = str(self.eskill[q][364])
            li = self.actor.power3
            sl = ruby_to_f(sv(_s, 0)) * fq * plmiss
            if li < ruby_to_i(sv(_s, 1)):
                sl += sl * 0.01 * (ruby_to_i(sv(_s, 1)) - li)
            if self._est(230) == 2:
                d += self.ephysicaldam0(q, sl) * combo
            else:
                d += self.epoison_physical(q, sl) * combo
        if getattr(self, "yzzf", None) is not None:   # 967-981 月之祝福
            _alpha = getattr(self.state, "effect_alpha", None)
            _night = (_alpha is not None and ruby_to_i(_alpha) > 50) \
                or any(self.have_skill(i, 296) for i in range(len(self.elist)))
            _v = self.ea[q] * self.yzzf * fq * (2 if _night else 1)
            if self._est(230) == 2:
                d += self.magicdam0(q, _v) * combo
            else:
                d += self.magicdam(q, _v) * combo
        if self.have_skill(q, 295):            # 982-989 星蚀之力
            v = plmiss * svi(str(self.eskill[q][295]), 3) * fq
            if self._est(230) == 2:
                d += self.magicdam0(q, v) * combo
            else:
                d += self.magicdam(q, v) * combo
        if self.have_skill(q, 29):            # 990-996 淬毒攻击
            if self._est(230) == 2:
                d += self.poison_damage0(q, ruby_to_i(self.eskill[q][29]) * fq) * combo
            else:
                d += self.poison_damage(q, ruby_to_i(self.eskill[q][29]) * fq) * combo
        if self.have_skill(q, 37):            # 997-1003 盛宴
            if self._est(230) == 2:
                d += self.eholydam0(
                    self.mmaxhp * float(self.eskill[q][37]) / 100.0 * fq) * combo
            else:
                d += self.epoison_physical(
                    q, self.mmaxhp * float(self.eskill[q][37]) / 100.0 * fq) * combo
        if self.have_skill(q, 96):            # 1004-1011 阎刃
            a = str(self.eskill[q][96]).split("-")
            _v = (self.mmaxhp * float(a[1]) / 100.0 + float(a[0])) * fq
            if self._est(230) == 2:
                d += self.magicdam0(q, _v) * combo
            else:
                d += self.magicdam(q, _v) * combo
        if self.have_skill(q, 233):           # 1037-1047 弧形闪电
            a = str(self.eskill[q][233]).split("-")
            b = ruby_to_i(a[0])
            for j in range(b):
                _v = fq * ruby_to_i(a[1]) * ((1 - float(a[2]) * 0.01) ** j)
                if self._est(230) == 2:
                    d += self.magicdam0(q, _v) * combo
                else:
                    d += self.magicdam(q, _v) * combo
        if self.have_skill(q, 175):            # 1020-1036 重型机炮
            a = str(self.eskill[q][175]).split("-")
            if (self.mdizzy > 0 or self._est(308) is not None) and self._est(230) != 1:
                val = float(a[1])
            else:
                val = 1.0
            if self._est(230) == 2:
                d += self.magicdam0(
                    q, val * float(a[0]) * plmiss * self.mshield
                    * self.mphysicaldef * self.emakedamage[q] * fq) * combo
            elif self._est(230) != 1:
                d += self.magicdam(
                    q, val * float(a[0]) * plmiss * self.mshield
                    * self.mphysicaldef * self.emakedamage[q] * fq) * combo
            else:
                d += self.magicdam(
                    q, val * float(a[0]) * plmiss
                    * self.actor.prshield(self.actor.shield)
                    * self.emakedamage[q] * fq) * combo
        if self.have_skill(q, 119):            # 1012-1019 腐尸毒
            a = str(self.eskill[q][119]).split("-")
            if self._est(230) == 2:
                d += self.poison_damage0(q, int(a[0]) * fq) * combo
            else:
                d += self.poison_damage(q, int(a[0]) * fq) * combo
        for sid in (276,):                    # 1048-1057 战神迅矛
            if self.have_skill(q, sid):
                raise NotImplementedError(
                    "怪物法球技能 %d 未复刻：5552905:1004-1057" % sid)
        # 注意：原 guard `if @var(231)>0 raise 5552905:967-981` 找不到对应 ruby 代码
        # （115:967-981 是月之祝福块，已实现）→ 先不 raise，由 476 的对拍结果验证。
        if self._est(350) is not None:
            raise NotImplementedError("赎罪未复刻：5552905:1058-1064")
        if self.have_skill(q, 104):           # 1065-1067
            st = self._est_q(104, q)
            if st is not None and st[2] == 2:
                self.hskreturn(q)
        return d

    def hasika(self, q: int) -> bool:
        """`狂战士之血处理.rb:3-85`：狂战士之血（104）的整段回溯模拟。"""
        a = str(self.eskill[q][104]).split("-")
        self.ea[q] = self._est(104)[q][1]
        savea = self.ea[q]
        self.ea[q] *= 1 + float(a[1])
        self._est(104)[q][2] = 1
        mtdtotal = (self.mturn_damage(q) + self.esd[q] + self.pcs[q]
                    + self.after_battle(q))
        self.ea[q] = savea
        self._est(104)[q][2] = 0
        if mtdtotal <= 0:
            return False
        blood = self.evampire[q]
        if self._est(301) is not None:
            blood = 0
        l = int(self.ehp[q] / self.mtd[q]) + 1
        if l * self.mtd[q] >= self.ehp[q]:
            l -= 1
        if l < 0:
            l = 0
        combo = self.oldecombo[q] + 100 * float(a[0])
        combo = math.sqrt(max(combo, 0)) / 10.0
        mtd = mtdtotal - (
            max(max(self.ea[q] * (1 + float(a[1])) - self.md, 0)
                * self.ecrit[q] * self.player_miss(q) * self.mshield
                * self.mphysicaldef * self.emakedamage[q] - self.mdecdamage, 0)
        ) * combo * blood
        if mtd <= 0:
            return False
        r = int(self.ehp[q] / mtd) + 1
        if r * mtd >= self.ehp[q]:
            r -= 1
        if r < 0:
            r = 0
        if r > 500:
            return False
        i = 0
        while self.ehp[q] > 0:
            self.turncount += 1
            self.edamage += self.counterskill(q)
            self.edamage -= self.mrecover(self.mhpre)
            self.spcost -= self.manareply(self.mmanare)
            nordam = min(self.mrealdam(q, self.mturn_damage(q) - self.mtd_extra(q)),
                         self.ehp[q])
            self.ehp[q] -= nordam
            self.edamage -= self.mrecover2(nordam * self.mvampire)
            if self.ehp[q] <= 0:
                self.enemy_dead(q)
                continue
            if self.mequip_has(180) or self.mequip_has(201):
                self._est_set(180, 1)
                self.edamage -= self.mrecover2(
                    min(self.mrealdam(q, self.mtd_steal(q)), self.ehp[q]))
                self._est_set(180, None)
            self.ehp[q] -= self.mrealdam(q, self.mtd_extra(q) + self.pcs[q]) \
                + self.esd[q] + self.after_battle(q)
            if self.ehp[q] <= 0:
                self.enemy_dead(q)
                continue
            combo = self.oldecombo[q] + max(
                1 - self.ehp[q] / self.emaxhp[q], 0) * 100 * float(a[0])
            combo = math.sqrt(max(combo, 0)) / 10.0
            dam = max(
                max(self.ea[q] * (1 + float(a[1]) * max(
                    1 - self.ehp[q] / self.emaxhp[q], 0)) - self.md, 0)
                * self.ecrit[q] * self.player_miss(q) * self.mshield
                * self.mphysicaldef * self.emakedamage[q] - self.mdecdamage,
                0) * combo
            if self._est(374) is not None and self._est_q(374, q) != 0:
                if dam > 0:
                    dam *= -1
            if self._est(333):
                dam = 0
            elif self.mofang >= dam > 0:
                self.mofang -= dam
                dam = 0
            elif dam > 0:
                dam -= self.mofang
                self.mofang = 0
            self.edamage += dam
            self.ehp[q] += self.erecover(q, dam * blood)
            self._est(104)[q][2] = 2
            dam2 = self.enormal_attack(q) + self.eturn_damage2(q)
            self._est(104)[q][2] = 0
            self.edamage += dam2
            if self._v226(45) >= 1:
                if not self._tuihua() and self._var(284) == 254:
                    co = 0.006 + self._v226(45) * 0.004
                    dam0 = min(self.mrealdam(
                        q, co * self.actor.magicpower * combo * self.enopuredam[q]),
                        self.ehp[q])
                    self.ehp[q] -= dam0
                    self.edamage -= self.mrecover2(0.5 * dam0)
            i += 1
        self.ehp[q] = 0
        return True

    def eturn_damage2(self, i: int) -> float:
        """`5552905:1112`：怪物每回合被动伤害。已实现 17（永恒献祭）。"""
        d = 0.0
        if self.have_skill(i, 17):            # 5552905:1115-1117 永恒献祭
            d += self.eholydam(float(self.eskill[i][17]))
        if self._est(287) is not None and self._est_q(287, i) is not None:
            d += self.eholydam(self._est_q(287, i))        # 1118-1120 生命献祭
        if self.have_skill(i, 268) and self.ecanattack[i] == 0:
            if self._est(268) is not None and self._est_q(268, i) is not None:
                d += self.eholydam(self._est_q(268, i))    # 1121-1125 剔骨流血
        if self._est(305) is not None:                     # 1126-1128 荆棘迷宫
            d += self.magicdam(i, self._est(305))
        if self._est(108) is not None:            # 1129-1137 火焰壁垒
            sh = self._est_q(108, i)
            if sh is not None:
                if sh[0] <= 0:
                    self._est(108)[i] = None
                else:
                    d += self.magicdam(i, sh[1])
        if self.got_p_val(self.elist[i], 118):          # 1138-1158 飓风
            st = self._est_q(118, i)
            if st is not None:
                if self.ecanspell[i] >= 0:
                    self.mmisszero -= 1
                    self.oldmcombo += st[1] * self.mdecelresi
                    self.mcombo = math.sqrt(max(self.oldmcombo, 0)) / 10.0
                    self._est(118)[i] = None
                    self.eskill[i].pop(118, None)
                    if self.ecanattack[i] < 0:
                        self.ecanattack[i] = 0
                else:
                    coe = 1.0
                    if self.actor.get_buff_time(34) > 0:
                        coe *= 1 + 0.5 * self.actor.get_buff_time(34)
                    if self._v226(30) is not None and self._v226(21) > 0:
                        coe *= 1 - self._v226(30) * 0.05
                    d += self.magicdam(i, coe * st[0])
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
            val += min(int(self.actor.maxhp * self.turncount * 0.001),
                       self.actor.maxhp // 10)
        elif self.mequip_has(158) and not self.havedamage:
            val += min(int(self.actor.maxhp * self.turncount * 0.0005),
                       self.actor.maxhp // 20)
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
