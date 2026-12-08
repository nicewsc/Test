"""`Enemy_property` 的 Python 复刻（M2）。

Ruby 侧的 `Enemy_property` 被 7 个脚本重复打开、合计 2.8 万行，其中
`battle_init` 之后是一长串 `if @mequip.include?(N)` / `have_skill(q, N)`
的特判。逐行翻译不现实，所以这里按「差分驱动」的方式推进：

1. 先实现基础属性（`$data_enemies` 的原始值 + 通用修正），
2. 用 `mota/core/tests/battle_ref.rb --attrs` 的 Ruby 结果当 gold，
3. 对不上的字段，照 `--trace` 给出的「哪一行改成了什么」逐段补。

角色侧（`str` / `dex` / `maxhp` / `maxsp` / `vampire` 等）依赖 `★主角面板属性`
里的几百行，M2 阶段先由外部传入（`ActorView`），不在本模块复刻。

单位与取整约定（和 Ruby 1.8 保持一致）：

* Ruby 的 `Float#to_i` 是向零截断，Python 用 `int()` 同义；
* Ruby 的整数除法 `/` 在两边都是整数时是向下取整，Python 用 `//`；
* 但游戏代码里大量 `*0.98` 之类是浮点运算，别随手换成整数运算。
"""
from __future__ import annotations

import math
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


class ActorView:
    """当前出战角色的只读视图。

    M2 阶段这些值由参考计算器导出（`battle_ref.rb --actor-attrs`），
    等 M3/M4 再把 `★主角面板属性` 的公式搬过来。
    """

    FIELDS = (
        "level", "hp", "sp", "maxhp", "maxsp",
        "str", "dex", "agi", "int",
        "vampire", "magicvp", "sprecover2", "sprate",
        "equip_id", "skills", "states", "states_turn", "name",
        "armorbreak", "atkspeed", "hprecover", "sprecover", "shield",
        "hitrate", "miss", "defence", "magicdef", "skilldam",
    )

    def __init__(self, data: dict | None = None, ruby_obj: Any = None) -> None:
        self._data: dict = dict(data or {})
        self._obj = ruby_obj
        if ruby_obj is not None and not self._data:
            for key in self.FIELDS:
                value = attr_of(ruby_obj, key)
                if value is not None:
                    self._data[key] = value

    def __getattr__(self, item: str) -> Any:
        if item.startswith("_"):
            raise AttributeError(item)
        if item in self._data:
            return self._data[item]
        # 没提供的字段按 Ruby 的默认语义给 0 / 空数组，避免 AttributeError 到处炸
        return 0 if item not in ("equip_id", "skills", "states", "states_turn", "name") else (
            "" if item == "name" else []
        )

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

        # 以下字段在 battle_init 里初始化（名字与 Ruby 实例变量一一对应）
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
        self.eskill: list = []

        # 玩家侧派生量（Ruby: battle_init 里从 @actor 取的快照值）
        self.mlevel = self.actor.level
        self.mequip = list(self.actor.equip_id or [])
        self.mmaxhp = self.actor.maxhp
        self.mhp = self.actor.hp
        self.ma = self.actor.str
        self.md = self.actor.dex
        self.mvampire = self.actor.vampire
        self.magicvp = self.actor.magicvp

        # 结算态
        self.spcost = 0
        self.soulcost = 0
        self.edamage = 0
        self.alldamage = 0
        self.havedamage = False
        self.turncount = 0
        self.nowin = 0

    # ------------------------------------------------------------------ 工具

    def enemy_data(self, index: int) -> Any:
        return self.state.enemy_data(self.elist[index])

    def mequip_has(self, item_id: int) -> bool:
        return item_id in self.mequip

    # ------------------------------------------------------------ battle_init

    def battle_init(self) -> None:
        """对应 `★战斗属性初始化.rb:5` 的 `battle_init`。

        目前实现的是该脚本 182-270 行那段「基础属性」，已与
        `battle_ref.rb --attrs` 的 gold 对齐（eid 225/226/227 的
        ea/ed/emaxhp/ecombo/eshield/emiss 全中）。装备与怪物技能的特判
        分支按 `--trace` 的记录逐段补。
        """
        n = len(self.elist)
        for i in range(n):
            e = self.enemy_data(i)
            self.eskill.append({})

            # --- 原脚本 182-221：基础值 ---
            self.elevel.append(attr_of(e, "str", 0))     # 怪等级用的是 str 字段
            self.ea.append(attr_of(e, "atk", 0))
            self.eacomp.append(1)                         # 射击攻击补偿
            self.espcomp.append(0)                        # 射击攻速补偿
            self.ed.append(attr_of(e, "pdef", 0))
            self.ehp.append(attr_of(e, "maxhp", 0))
            self.ecombo.append(attr_of(e, "agi", 0))      # 此处还是「原始攻速」，951 行才开方
            self.enomagiccomp.append(1)
            self.oldeshieldcomp.append(0)
            if self.elevel[i] >= 16:
                self.oldeshield.append(attr_of(e, "eva", 0))
                self.enomagic.append((100 - attr_of(e, "mdef", 0)) / 100.0)
            else:
                self.oldeshield.append(0)
                self.enomagic.append(1)

            # --- 原脚本 236-270：护甲转换与各类系数初值 ---
            self.oldeshield[i] -= self.actor.armorbreak          # 破甲
            self.eshield.append(rshield(self.oldeshield[i]))
            self.eshieldcomp.append(0)
            self.emaxhp.append(self.ehp[i])
            self.emakedamage.append(1)      # 怪物造成伤害（物理）
            self.eskilldamage.append(1)     # 怪物造成伤害（魔法）
            self.enopuredam.append(1)       # 纯粹伤害抗性
            self.enodamage.append(1)        # 百分比减伤（物理）
            self.enodamagecomp.append(1)
            self.edecdamage.append(0)       # 固定减伤（物理）
            self.edecdamagecomp.append(0)
            self.edecmagic.append(0)        # 固定减伤（魔法）
            self.edecmagiccomp.append(0)
            self.evampire.append(0)
            self.ecrit.append(1)
            self.ecritvalue.append(1)
            self.ejianwu.append(1)
            self.emiss.append(1)
            self.emisszero.append(0)
            self.ebkb.append(0)             # 0 不魔免 / 1 魔免 / 2 全能魔免
            self.emohu.append(0)
            self.edead.append(False)
            self.ehudun.append(0)

        # --- 原脚本 376 / 951：@oldecombo=q 原始攻速，末了统一开方 ---
        self.oldecombo = list(self.ecombo)
        for i in range(n):
            self.ecombo[i] = math.sqrt(max(self.oldecombo[i], 0)) / 10.0

    # ------------------------------------------------------------------ 取数

    def got_damage(self) -> int:
        raise NotImplementedError("M2 还没复刻回合循环")

    def got_spcost(self) -> int:
        raise NotImplementedError("M2 还没复刻回合循环")

    def got_nowin(self) -> int:
        return self.nowin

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
            "kind": None,
            "bkb": first(self.ebkb),
        }
