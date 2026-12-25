"""战斗计算的全局状态容器。

Ruby 侧的 `Enemy_property` 直接读 `$game_actors` / `$game_variables` / `$data_enemies`
等全局变量。Python 复刻时如果照抄这种写法，代码会彻底粘死在全局上，
既没法单测也没法并发。所以 core 里所有全局状态都收进这个显式的 `State` 对象，
计算函数一律以 `(state, ...)` 的形式接收它。

两个输入来源：

    State.from_world(path)   读注入端导出的世界快照（dsh_world.bin）
    State.from_save(path)    读 RMXP 存档（Save/*.rxdata）

静态数据表（Weapons / Enemies / Skills …）从游戏目录的 `Data/*.rxdata` 读，
只读一次并缓存。

注意几个 Ruby 侧的索引约定（复刻时必须一致）：

    $game_variables[1]          当前出战角色在 party 里的下标
    $game_actors[下标 + 1]      取角色对象（Game_Actors 的 [] 是 1-based）
    $game_variables[1] + 1      也直接用作角色 id
"""
from __future__ import annotations

import json
import os
from typing import Any

from .marshal_reader import RubyArray, RubyHash, RubyObject, Table, load

__all__ = ["State", "StateError", "DEFAULT_GAME_DIR"]

DEFAULT_GAME_DIR = os.environ.get("DSH_GAME_DIR") or r"C:\Users\wsc\Desktop\MagicTower"

# 静态数据表：快照里没有、必须从 Data/*.rxdata 读的那些
DATA_TABLES = {
    "actors": "Actors.rxdata",
    "classes": "Classes.rxdata",
    "skills": "Skills.rxdata",
    "items": "Items.rxdata",
    "weapons": "Weapons.rxdata",
    "armors": "Armors.rxdata",
    "enemies": "Enemies.rxdata",
    "troops": "Troops.rxdata",
    "states": "States.rxdata",
    "animations": "Animations.rxdata",
    "tilesets": "Tilesets.rxdata",
    "common_events": "CommonEvents.rxdata",
    "system": "System.rxdata",
    "mapinfos": "MapInfos.rxdata",
}

# `93778811_伟大的数组.rb:209-217` 的 `$expmax`：升级到下一级所需经验。
# `Monster.special_set(1)` 用 `exp / $expmax[level]` 算「带小数的等级」，
# 所以这张表是 active 的输入，不能省。
EXPMAP = [
    0, 80, 240, 400, 800, 3500, 8000, 20000, 0, 25000, 40000, 65000, 100000,
    210000, 200000, 340000, 530000, 800000, 1030000, 1600000, 2000000,
    2500000, 3000000, 4510000, 30000000, 20000000, 18000000, 20000000,
    50000000, 0, 50000000, 50000000,
]


class StateError(Exception):
    """状态不完整或格式不对。"""


def _as_list(value: Any) -> list:
    if isinstance(value, RubyArray):
        return list(value)
    if isinstance(value, (list, tuple)):
        return list(value)
    return []


def _read_supskill_sidecar(world_path: str) -> list | None:
    """读 world 快照同目录的 `dsh_supskill.txt`（支援技能旁路文件）。

    格式（panel 侧约定，2026-12-10）：

        kind<TAB>value     一行一条
        例如  35\t50-100

    返回 `[[kind, value], ...]`（和 world 快照里 supskill 的结构一致）；
    文件不存在时返回 None（调用方保持快照里的值）。
    """
    path = os.path.join(os.path.dirname(os.fspath(world_path)), "dsh_supskill.txt")
    try:
        if not os.path.exists(path):
            return None
        out: list = []
        # utf-8-sig：对面导出可能带 BOM（Windows 侧容易加），去掉再解析
        with open(path, encoding="utf-8-sig", errors="replace") as handle:
            for line in handle:
                line = line.rstrip("\r\n")
                if not line.strip():
                    continue
                parts = line.split("\t")
                if len(parts) < 2:
                    continue
                try:
                    kind = int(parts[0])
                except ValueError:
                    continue
                out.append([kind, parts[1]])
        return out
    except OSError:
        return None


def _attr(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, RubyObject):
        return obj.attrs.get(key, default)
    return default


class State:
    """一份可传给计算核心的游戏状态快照。"""

    def __init__(self) -> None:
        self.actors: RubyObject | None = None
        self.party: RubyObject | None = None
        self.variables: Any = None
        self.switches: Any = None
        self.self_switches: Any = None
        self.map_id: int = 0
        self.events: dict = {}
        self.supskill: list = []
        self.new_map: list = []
        self.data: dict[str, Any] = {}
        self.source: str = ""
        self.game_dir: str = DEFAULT_GAME_DIR
        self.map: RubyObject | None = None
        self.map_events: dict = {}
        self.enemy_skills: list[list[int]] = []
        self.overrides_applied: bool = False
        self.overrides_dynamic: list = []
        self.player_opacity: Any = None
        self.effect_alpha: Any = None

    # ------------------------------------------------------------------ 构造

    @classmethod
    def from_world(cls, path: str, game_dir: str | None = None) -> "State":
        """读世界快照（dsh_world.bin）。

        快照是个 Hash，键固定为：
        supskill / vars / new_map / map_id / self_switches / party / mstates /
        actors / switches / v130 / events
        """
        raw = load(path)
        if not isinstance(raw, RubyHash):
            raise StateError("世界快照不是 Hash：%r" % (type(raw).__name__,))

        st = cls()
        st.source = os.fspath(path)
        st.actors = raw.get("actors")
        st.party = raw.get("party")
        st.variables = raw.get("vars")
        st.switches = raw.get("switches")
        st.self_switches = raw.get("self_switches")
        st.map_id = int(raw.get("map_id") or 0)
        st.supskill = _as_list(raw.get("supskill"))
        # 快照同目录若有 dsh_supskill.txt（实机 EnemyReady.refresh 之后的导出），
        # 优先用它——快照里的 supskill 字段目前恒为空（注入脚本没导出）。
        _side = _read_supskill_sidecar(path)
        if _side is not None:
            st.supskill = _side
        st.new_map = _as_list(raw.get("new_map"))
        ev = raw.get("events")
        st.events = dict(ev) if isinstance(ev, (dict, RubyHash)) else {}
        st._load_data(game_dir)
        return st

    @classmethod
    def from_save(cls, path: str, game_dir: str | None = None) -> "State":
        """读 RMXP 存档。

        存档是 gzip -> 多段 Marshal -> 末段是一组 zlib 压缩的 section。
        用 adapters.save_reader 已经验证过的解析路径，这里只做映射。
        """
        from .adapters.save_reader import read_save

        info = read_save(path)
        st = cls()
        st.source = os.fspath(path)
        st.map_id = int(info.get("map_id") or 0)
        st.variables = info.get("variables")
        st.switches = info.get("switches")
        st.self_switches = info.get("self_switches")
        st.player_opacity = info.get("player_opacity")
        st.effect_alpha = info.get("effect_alpha")
        # 存档里没有 Game_Actors 对象时会退化成 dict，下面的 actor() 两种都认
        st.actors = info.get("_raw_actors")
        st.party = info.get("_raw_party")
        st._load_data(game_dir)
        return st

    def _load_data(self, game_dir: str | None) -> None:
        base = os.path.join(game_dir or DEFAULT_GAME_DIR, "Data")
        self.game_dir = game_dir or DEFAULT_GAME_DIR
        for key, filename in DATA_TABLES.items():
            path = os.path.join(base, filename)
            if not os.path.exists(path):
                self.data[key] = None
                continue
            if key not in self.data:
                self.data[key] = load(path)
        # 顺序必须和 Ruby 一致：`Monster.Load`（静态覆盖表）先跑，
        # 然后 `Game_Map#setup` 才按地图名调 `Monster.special_set`
        # （45114136_▲●Game_Map.rb:137-153）。反过来的话 special_set
        # 算出的动态属性会被静态表整片覆盖回去。
        self._apply_enemy_overrides()
        self.load_map()
        self._build_enemy_skills()

    def _build_enemy_skills(self) -> None:
        """复刻 `Monster.Load` 里的 `$enemies_skills`。

        Ruby（`1212556_怪物属性拓展.rb:11-16`）：

            $enemies_skills[j] = []
            for q in 1...i.element_ranks.xsize
              $enemies_skills[j].push(q) if i.element_ranks[q] == 1
            end

        即「这只怪拥有哪些技能 id」，`have_skill(q, id)` 全靠它。
        注意 j 从 1 开始按非空怪计数，与 eid 一致（数组下标同 eid）。
        """
        enemies = self.data.get("enemies") or []
        skills: list[list[int]] = [[] for _ in range(len(enemies))]
        for eid, e in enumerate(enemies):
            if e is None:
                continue
            ranks = _attr(e, "element_ranks")
            if not isinstance(ranks, Table):
                continue
            ids = skills[eid]
            size = ranks.xsize
            for q in range(1, size):
                try:
                    if ranks[q] == 1:
                        ids.append(q)
                except (IndexError, TypeError):
                    continue
        self.enemy_skills = skills

    def _apply_enemy_overrides(self) -> None:
        """应用 `Monster.Load` 的属性覆盖表。

        `Data/Enemies.rxdata` 里的 atk/pdef 是原始值，游戏在 `Monster.Load`
        里用 `set(id, hp, atk, pdef, agi, armor, gold, exp)` 整表覆盖
        （eid 225 原始 atk=0，覆盖后 6200）。不做这一步，所有怪物属性都错。
        """
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "data", "enemy_overrides.json")
        if not os.path.exists(path):
            self.overrides_applied = False
            return
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        enemies = self.data.get("enemies")
        if not isinstance(enemies, (list, tuple)):
            self.overrides_applied = False
            return
        total = len(enemies)
        for row in data.get("sets", []):
            # `set(id, hp, atk, pdef, atkspeed, armor=0, gold=-1, exp=-1)`
            # 后三个有默认值，所以 5 个元素的行也是合法的（实测 eid 174 就是
            # [174, 7900, 2100, 1650, 260]）。早先写成 `< 6` 会把这些行全跳过，
            # 导致 maxhp/atk/pdef 停留在 Data 里的原始值（50000/0/0）。
            if len(row) < 5:
                continue
            eid = int(row[0])
            if not (0 <= eid < total) or enemies[eid] is None:
                continue
            attrs = enemies[eid].attrs
            attrs["maxhp"] = row[1]
            attrs["atk"] = row[2]
            attrs["pdef"] = row[3]
            attrs["agi"] = row[4]
            attrs["eva"] = row[5] if len(row) > 5 else 0
            if len(row) > 6 and row[6] >= 0:
                attrs["gold"] = row[6]
            if len(row) > 7 and row[7] >= 0:
                attrs["exp"] = row[7]
        # 1212556:1371/1513/1517 —— set() 之后又单独改了三处 mdef
        for eid, mdef in data.get("mdefs", []):
            eid = int(eid)
            if 0 <= eid < total and enemies[eid] is not None:
                enemies[eid].attrs["mdef"] = mdef
        for eid, name in data.get("names", []):
            eid = int(eid)
            if 0 <= eid < total and enemies[eid] is not None:
                enemies[eid].attrs["name"] = name
        self.overrides_applied = True
        self.overrides_dynamic = data.get("dynamic", [])

    def load_map(self, map_id: int | None = None) -> bool:
        """加载 `Data/MapNNN.rxdata`；成功返回 True。

        Ruby 侧是 `Game_Map.new.setup(map_id)`；这里只取静态事件表，
        运行时的 x/y/character_name 等状态由快照的 `events` 单独提供。

        注意：**会更新 `self.map_id`**——和 Ruby 的 `$game_map.setup` 一致。
        找不到地图文件时返回 False（`map`/`map_events` 置空，`map_id` 不变）。
        """
        mid = int(map_id if map_id is not None else self.map_id)
        path = os.path.join(self.game_dir, "Data", "Map%03d.rxdata" % mid)
        if not os.path.exists(path):
            self.map = None
            self.map_events = {}
            return False
        self.map = load(path)
        events = _attr(self.map, "events", {})
        self.map_events = dict(events) if isinstance(events, (dict, RubyHash)) else {}
        self.map_id = mid
        # `Scripts.rxdata[20]`（`▲●Game_Map`）的 `setup(map_id)` 里 69-77 行：
        #   if $data_mapname[map_id].name[0,6]=="归亡"   → Monster.special_set(1)
        #   if $data_mapname[map_id].name[0,6]=="闪烁"   → Monster.special_set(2)
        #   if $data_mapname[map_id].name[0,12]=="绝望之塔" → Monster.special_set(3)
        #
        # 注意 Ruby 的 `name` 在 Marshal 里是 ASCII-8BIT 字节串，`name[0,6]` 取的是
        # **6 个字节**（正好是「归亡」的 UTF-8 三字节 ×2），所以 `== "归亡"` 成立。
        # Python 的 `str` 按字符切，这里必须用字符长度（归亡=2、闪烁=2、绝望之塔=4）。
        mname = self.map_name(mid)
        if mname[:2] == "归亡":                 # 归亡死域等
            self._special_set(1)
        elif mname[:2] == "闪烁":               # 闪烁之塔等
            self._special_set(2)
        elif mname[:4] == "绝望之塔":
            self._special_set(3)
        return True

    def map_name(self, map_id: int) -> str:
        """`$data_mapname[map_id].name`（读 `MapInfos.rxdata`）。"""
        infos = self.data.get("mapinfos")
        if not isinstance(infos, (dict, RubyHash)):
            return ""
        try:
            info = infos.get(int(map_id))
        except (TypeError, ValueError):
            return ""
        name = _attr(info, "name", "") if info is not None else ""
        return name if isinstance(name, str) else ""

    def _special_set(self, kind: int) -> None:
        """`1212556_怪物属性拓展.rb:1799-1919` 的 `Monster.special_set`。

        由 `Game_Map#setup` 按地图名前缀调用：
          归亡*    → `special_set(1)`：按玩家等级（带小数）动态生成
                     217/218/219/220/221/238/239 的整套属性与名字后缀
          闪烁*    → `special_set(2)`：固定改 343/344
          绝望之塔* → `special_set(3)`：第 3-5 章 BOSS 整表 + sw176 时按 var255 覆盖
        """
        enemies = self.data.get("enemies")
        if not isinstance(enemies, list):
            return

        def _get(eid: int):
            if 1 <= eid < len(enemies) and enemies[eid] is not None:
                return enemies[eid].attrs
            return None

        def _set(eid, hp, atk, pdef, atkspeed, armor=0, gold=-1, exp=-1) -> None:
            a = _get(eid)
            if a is None:
                return
            a["maxhp"] = hp
            a["atk"] = atk
            a["pdef"] = pdef
            a["agi"] = atkspeed
            a["eva"] = armor
            if gold >= 0:
                a["gold"] = gold
            if exp >= 0:
                a["exp"] = exp

        if kind == 1:
            # `State.actor` 是取角色的方法（存档路径下返回带 attrs 的对象，
            # 世界快照下是 `RubyObject`），所以必须调用，不能当属性直接读。
            actor = self.actor() if callable(getattr(self, "actor", None)) else None
            lv = _attr(actor, "level", 1)
            try:
                lv = int(lv)
            except (TypeError, ValueError):
                lv = 1
            try:
                exp = float(_attr(actor, "exp", 0) or 0)
            except (TypeError, ValueError):
                exp = 0.0
            em = EXPMAP[lv] if 0 <= lv < len(EXPMAP) else 0
            l = float(lv) + (exp / em if em else 0.0)
            l = max(l, 16.5)
            a = 4 + (l - 15) * 4
            table = [
                # eid, hp, atk, pdef, atkspeed, armor
                (217, 6400 + 3200 * a, 1700 + 850 * a, 1100 + 550 * a, 180,
                 int(5 + 2 * a)),
                (218, 5500 + 2750 * a, 1800 + 900 * a, 760 + 380 * a, 900,
                 int(3 + 1.6 * a)),
                (219, 3600 + 1800 * a, 1500 + 750 * a, 0, 260, int(5 + 4 * a)),
                (220, 11000 + 5500 * a, 0, 1200 + 600 * a, 120,
                 int(4 + 1.8 * a)),
                (221, 7000 + 3500 * a, 1760 + 880 * a, 1020 + 510 * a, 240,
                 int(10 + 1.2 * a)),
                (238, 12000 + 6000 * a, 1600 + 800 * a, 1060 + 530 * a, 130,
                 int(12 + 2 * a)),
                (239, 9000 + 4500 * a, 1600 + 800 * a, 1060 + 530 * a, 500,
                 int(10 + 3 * a)),
            ]
            for eid, hp, atk, pdef, spd, armor in table:
                _set(eid, int(hp), int(atk), int(pdef), spd, armor)
                attr = _get(eid)
                if attr is not None:
                    attr["str"] = int(l)
            # 1212556:1821/1835/1849/1857 的 name 后缀（a 的整数部分参与拼装）
            names = {
                218: "绝不信任:%d" % int(a * 200),
                220: "永无宁静:%d:6666-300" % int(a * 70),
                238: "尽数掠夺:%d:10:2" % int(a * 400),
                239: "致死蹂躏:%d:4-100-10" % int(a * 450),
            }
            for eid, nm in names.items():
                attr = _get(eid)
                if attr is not None:
                    attr["name"] = nm
        elif kind == 2:
            # 1212556:1865-1871：只改这三项，其余保持 Data 原值
            attr = _get(343)
            if attr is not None:
                attr["maxhp"] = 176000
            attr = _get(344)
            if attr is not None:
                attr["maxhp"] = 465000
                attr["atk"] = 48000
                attr["pdef"] = 30000
        elif kind == 3:
            # 1212556:1875-1895：第 3-5 章 BOSS 整表
            for eid, hp, atk, pdef, spd, armor in (
                (464, 600000, 95000, 65000, 900, 72),
                (463, 1200000, 115000, 82000, 2000, 82),
                (462, 780000, 120000, 60000, 580, 73),
                (461, 820000, 98000, 70000, 2500, 68),
                (460, 450000, 105000, 68000, 850, 62),
                (459, 700000, 96000, 65000, 900, 66),
                (458, 640000, 85000, 65000, 650, 63),
                (457, 530000, 115000, 34000, 1200, 60),
                (456, 480000, 99000, 54000, 1460, 60),
                (455, 510000, 81000, 63000, 800, 63),
                (465, 1720000, 118000, 75000, 1280, 85),
            ):
                _set(eid, hp, atk, pdef, spd, armor)
            # 1212556:1897-1915：sw176 时用 var255 的每组 [hp, atk, pdef] 覆盖 455+i
            if self.switch(176):
                v255 = self.var(255)
                if isinstance(v255, (list, tuple)):
                    for i in range(min(10, len(v255))):
                        row = v255[i]
                        if not isinstance(row, (list, tuple)) or len(row) < 3:
                            continue
                        attr = _get(455 + i)
                        if attr is None:
                            continue
                        attr["maxhp"] = row[0]
                        attr["atk"] = row[1]
                        attr["pdef"] = row[2]

    def event_name(self, evid: int) -> str:
        """事件名（Ruby 里是 `event.event.name`，不是 `event.name`）。"""
        ev = self.map_events.get(evid)
        name = _attr(ev, "name", "")
        return name if isinstance(name, str) else str(name)

    # ------------------------------------------------------------------ 读取

    def var(self, index: int, default: Any = None) -> Any:
        data = self.variables
        if isinstance(data, RubyObject):
            data = data.attrs.get("data")
        if isinstance(data, (list, tuple)) and 0 <= index < len(data):
            value = data[index]
            return default if value is None else value
        return default

    def set_var(self, index: int, value) -> None:
        """写 `$game_variables[index]`（calc_service 的 tag 需要临时改技能组合）。"""
        data = self.variables
        if isinstance(data, RubyObject):
            data = data.attrs.get("data")
        if isinstance(data, list):
            while len(data) <= index:
                data.append(None)
            data[index] = value

    def switch(self, index: int) -> bool:
        data = self.switches
        if isinstance(data, RubyObject):
            data = data.attrs.get("data")
        if isinstance(data, (list, tuple)) and 0 <= index < len(data):
            return bool(data[index])
        return False

    def set_switch(self, index: int, value: bool) -> None:
        """写 `$game_switches[index]`（calc_service 的被动切换需要）。"""
        data = self.switches
        if isinstance(data, RubyObject):
            data = data.attrs.get("data")
        if isinstance(data, list):
            while len(data) <= index:
                data.append(False)
            data[index] = bool(value)

    @property
    def player_index(self) -> int:
        """`$game_variables[1]`：当前出战角色的下标。"""
        return int(self.var(1, 0) or 0)

    @property
    def actor_id(self) -> int:
        """`$game_variables[1] + 1`：游戏里到处用这个取角色。"""
        return self.player_index + 1

    def actor(self) -> RubyObject:
        """取当前出战角色，等价于 Ruby 的 `$game_actors[$game_variables[1]+1]`。"""
        actors = self.actors
        idx = self.actor_id
        if isinstance(actors, RubyObject):
            data = actors.attrs.get("data")
            if isinstance(data, (list, tuple)) and 0 <= idx < len(data) and data[idx] is not None:
                return data[idx]
        if isinstance(actors, (list, tuple)) and 0 <= idx < len(actors) and actors[idx] is not None:
            return actors[idx]
        # 存档路径：save_reader 已经把第一个角色拆成 dict
        if isinstance(actors, dict):
            return actors  # type: ignore[return-value]
        raise StateError("拿不到角色：actor_id=%d" % idx)

    def enemy_data(self, eid: int) -> RubyObject:
        table = self.data.get("enemies") or []
        if not (0 <= eid < len(table)) or table[eid] is None:
            raise StateError("没有这只怪的数据：eid=%d" % eid)
        return table[eid]

    def skill(self, sid: int) -> RubyObject | None:
        table = self.data.get("skills") or []
        if 0 <= sid < len(table):
            return table[sid]
        return None

    # ------------------------------------------------------------------ 调试

    def summary(self) -> dict:
        actor = None
        try:
            a = self.actor()
            actor = {
                "name": _attr(a, "name"),
                "level": _attr(a, "level"),
                "hp": _attr(a, "hp"),
                "sp": _attr(a, "sp"),
                "maxhp": _attr(a, "maxhp"),
                "maxsp": _attr(a, "maxsp"),
                "equip_id": _attr(a, "equip_id") or _attr(a, "equips"),
            }
        except StateError:
            actor = None
        return {
            "source": self.source,
            "map_id": self.map_id,
            "events": len(self.events),
            "actor": actor,
            "vars": len(_as_list(self.variables) if not isinstance(self.variables, RubyObject)
                        else _as_list(self.variables.attrs.get("data"))),
            "supskill": len(self.supskill),
            "data_tables": {
                k: (len(v) if isinstance(v, (list, tuple)) else (None if v is None else 1))
                for k, v in self.data.items()
            },
        }
