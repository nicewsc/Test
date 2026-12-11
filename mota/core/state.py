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
        self.load_map()
        self._apply_enemy_overrides()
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
        return True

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
