"""RMXP / 魔法塔存档读取适配器。

真实存档不是一个裸 Marshal，而是两层容器（实测 motaSave1/100/186/273、
AutoSave*.rxdata 都是这样）：

* 外层是 gzip；
* 解压后是 5 段连续 Marshal：
  ``[Bitmap, [标题...], Integer(时间), [校验...], [14 个 zlib 字符串]]``；
* 最后一段数组里每个字符串再 zlib 解压，才是
  ``Game_System / Game_Variables / ... / Game_Party`` 等实际存档对象。

本模块同时兼容「所有 Game_* 对象直接作为一个数组/多段 Marshal」的旧格式：
只要能在对象树里找到对应类名，就按类名取值。

对外接口：

    read_save(path) -> dict
    dump_all_chunks(path) -> list[dict]
"""
from __future__ import annotations

import gzip
import os
import zlib
from typing import Any

from ..marshal_reader import RubyArray, RubyHash, RubyObject, load_stream

__all__ = ["read_save", "dump_all_chunks"]


def _class_name(obj: Any) -> str:
    if isinstance(obj, RubyObject):
        return obj.ruby_class
    if isinstance(obj, RubyArray):
        return "Array"
    if isinstance(obj, RubyHash):
        return "Hash"
    if obj is None:
        return "NilClass"
    if isinstance(obj, bool):
        return "TrueClass" if obj else "FalseClass"
    if isinstance(obj, int):
        return "Integer"
    if isinstance(obj, float):
        return "Float"
    if isinstance(obj, str):
        return "String"
    return type(obj).__name__


def _is_gzip(data: bytes) -> bool:
    return len(data) >= 3 and data[:3] == b"\x1f\x8b\x08"


def decompress_if_gzip(data: bytes) -> tuple[bytes, bool]:
    """返回 ``(解压后数据, 是否是 gzip)``。"""
    if _is_gzip(data):
        return gzip.decompress(data), True
    return data, False


def _read_outer_chunks(inner: bytes) -> list[tuple[int, int, Any]]:
    """顺序读取多段裸 Marshal，返回 ``[(offset, size, obj), ...]``。"""
    chunks: list[tuple[int, int, Any]] = []
    offset = 0
    total = len(inner)
    while offset < total:
        obj, next_offset = load_stream(inner, offset)
        chunks.append((offset, next_offset - offset, obj))
        offset = next_offset
    return chunks


def _string_bytes(value: Any) -> bytes | None:
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    raw = getattr(value, "raw", None)
    if isinstance(raw, (bytes, bytearray)):
        return bytes(raw)
    if isinstance(value, str):
        return value.encode("utf-8", "surrogatepass")
    return None


def _try_decode_sections(value: Any) -> list[Any] | None:
    """如果 ``value`` 是「zlib 字符串数组」，解出里面的对象列表。"""
    if not isinstance(value, (list, tuple)) or not value:
        return None
    blobs: list[bytes] = []
    for item in value:
        raw = _string_bytes(item)
        if raw is None:
            return None
        blobs.append(raw)
    result: list[Any] = []
    for raw in blobs:
        try:
            packed = zlib.decompress(raw)
        except zlib.error:
            return None
        try:
            obj, used = load_stream(packed, 0)
        except Exception:
            return None
        if used != len(packed):
            return None
        result.append(obj)
    return result


def _flatten_sections(chunks: list[Any]) -> list[Any]:
    """把外层 chunk 展开成实际的 Game_* section 列表。

    真实存档的外层是 ``[Bitmap, 标题, 时间, 校验, [zlib sections...]]``，
    只有最后一段是 section 容器；一旦发现容器，就只用容器里的对象，
    外层 Bitmap/Array/Integer 不再当作 section。
    """
    decoded = [_try_decode_sections(chunk) for chunk in chunks]
    if any(item is not None for item in decoded):
        sections: list[Any] = []
        for item in decoded:
            if item is not None:
                sections.extend(item)
        return sections
    return list(chunks)


def _walk_top_objects(sections: list[Any]):
    """遍历 section 顶层的对象（数组/哈希只展开一层层的容器）。"""
    stack: list[Any] = list(reversed(sections))
    seen: set[int] = set()
    while stack:
        obj = stack.pop()
        oid = id(obj)
        if oid in seen:
            continue
        seen.add(oid)
        yield obj
        if isinstance(obj, (list, tuple)):
            stack.extend(reversed(list(obj)))
        elif isinstance(obj, dict):
            stack.extend(reversed(list(obj.values())))
        elif isinstance(obj, RubyObject):
            # 旧格式可能把所有 Game_* 塞进一个对象的属性里；这里只展开
            # 一层，避免误把 Game_Party.actors 里的 Game_Actor 当成顶层 section。
            for key in ("data", "sections", "objects", "chunks"):
                val = obj.attrs.get(key)
                if isinstance(val, (list, tuple, dict)):
                    stack.extend(reversed(list(val.values()) if isinstance(val, dict) else list(val)))


def _find_object(sections: list[Any], class_name: str) -> RubyObject | None:
    for obj in _walk_top_objects(sections):
        if isinstance(obj, RubyObject) and obj.ruby_class == class_name:
            return obj
    return None


def _attr(obj: RubyObject | None, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    return obj.attrs.get(key, default)


def _as_list(value: Any) -> list | None:
    if isinstance(value, (list, tuple)):
        return list(value)
    return None


def _as_pairs(value: Any) -> list | None:
    """把 Hash/数组形式的 id->数量 统一成 ``[[id, count], ...]``。

    保留原始顺序；如果本来就是 list[int]，原样返回（接口允许 list）。
    """
    if isinstance(value, dict):
        out = []
        for k, v in value.items():
            if hasattr(k, "value"):  # _UnhashableKey
                k = k.value
            out.append([k, v])
        return out
    if isinstance(value, (list, tuple)):
        return [list(x) if isinstance(x, (list, tuple)) else x for x in value]
    return None


def _load_sections_from_file(path: str) -> tuple[list[Any], list[tuple[int, int, Any]], bool]:
    with open(path, "rb") as f:
        raw = f.read()
    inner, is_gz = decompress_if_gzip(raw)
    chunks = _read_outer_chunks(inner)
    sections = _flatten_sections([obj for _, _, obj in chunks])
    return sections, chunks, is_gz


# 字段抽取阶段可容忍的异常：这些都属于「字段形状不匹配 / 缺属性」，
# 不是坏文件；坏文件在 _load_sections_from_file 阶段就已经抛出。
_TOLERATED_FIELD_ERRORS = (AttributeError, TypeError, KeyError, IndexError, ValueError)


def _extract_fields(sections: list[Any], result: dict[str, Any]) -> None:
    """逐字段抽取，把失败记录进 ``result["errors"]``。

    适配器的承诺是「缺字段不抛」：任一步失败只影响该步涉及的键（保持
    None），其余步骤照常执行，因此最多是缺字段而不是返回半截后静默丢
    掉后面的字段。非字段形状类的异常（如坏文件导致的 MarshalError）不
    会在这里被吞掉。
    """
    errors: list[dict[str, str]] = []

    def run(step: str, fn) -> None:
        try:
            fn()
        except _TOLERATED_FIELD_ERRORS as exc:
            errors.append(
                {"step": step, "error": "%s: %s" % (type(exc).__name__, exc)}
            )

    party: RubyObject | None = None
    actor: RubyObject | None = None

    def step_map() -> None:
        game_map = _find_object(sections, "Game_Map")
        if game_map is not None:
            result["map_id"] = _attr(game_map, "map_id")
            es = _attr(game_map, "effect_surface")
            if es is not None:
                a = _attr(es, "a")
                if a is not None:
                    result["effect_alpha"] = a

    def step_player() -> None:
        player = _find_object(sections, "Game_Player")
        if player is not None:
            x = _attr(player, "x")
            y = _attr(player, "y")
            if x is None and y is None:
                x = _attr(player, "real_x")
                y = _attr(player, "real_y")
            if x is not None or y is not None:
                result["player_pos"] = [x, y]
            opacity = _attr(player, "opacity")
            if opacity is not None:
                result["player_opacity"] = opacity

    def step_party() -> None:
        nonlocal party
        party = _find_object(sections, "Game_Party")
        if party is not None:
            # 原始对象也留给调用方（State 需要 $game_party 本体，而不只是拆开的字段）
            result["_raw_party"] = party
            result["gold"] = _attr(party, "gold")
            result["steps"] = _attr(party, "steps")
            result["items"] = _as_pairs(_attr(party, "items"))
            result["weapons"] = _as_pairs(_attr(party, "weapons"))
            result["armors"] = _as_pairs(_attr(party, "armors"))
            party_actors = _attr(party, "actors")
            if isinstance(party_actors, (list, tuple)):
                result["party_actor_ids"] = [
                    _attr(a, "actor_id") if isinstance(a, RubyObject) else a
                    for a in party_actors
                ]

    def step_actor() -> None:
        nonlocal actor
        # 原始 Game_Actors 留一份：State 要用它模拟 `$game_actors[idx]` 的取值
        actors_obj = _find_object(sections, "Game_Actors")
        if actors_obj is not None:
            result["_raw_actors"] = actors_obj
        if party is not None:
            party_actors = _attr(party, "actors")
            if isinstance(party_actors, (list, tuple)):
                actor = next(
                    (a for a in party_actors if isinstance(a, RubyObject)), None
                )
        if actor is None:
            data = _attr(actors_obj, "data") if actors_obj is not None else None
            if isinstance(data, (list, tuple)):
                actor = next(
                    (a for a in data if isinstance(a, RubyObject)), None
                )
        if actor is not None:
            result["actor"] = dict(actor.attrs)
            equips = actor.attrs.get("equips")
            if equips is None:
                equips = actor.attrs.get("equip_id")
            result["equips"] = _as_list(equips)

    def step_variables() -> None:
        variables = _find_object(sections, "Game_Variables")
        result["variables"] = _as_list(_attr(variables, "data"))

    def step_switches() -> None:
        switches = _find_object(sections, "Game_Switches")
        result["switches"] = _as_list(_attr(switches, "data"))

    def step_self_switches() -> None:
        self_switches = _find_object(sections, "Game_SelfSwitches")
        self_data = _attr(self_switches, "data")
        if not isinstance(self_data, dict) and len(sections) > 2:
            # 有些存档把 `$game_self_switches` 直接存成普通 Hash（游戏脚本把它
            # 换成了 Hash），按类名找不到；存档的分段位置固定，第 3 段一定是它。
            if isinstance(sections[2], RubyHash):
                self_data = sections[2]
        if isinstance(self_data, dict):
            result["self_switches"] = [
                [getattr(k, "value", k), v] for k, v in self_data.items()
            ]

    def step_system() -> None:
        system = _find_object(sections, "Game_System")
        result["save_count"] = _attr(system, "save_count")

    run("map", step_map)
    run("player", step_player)
    run("party", step_party)
    run("actor", step_actor)
    run("variables", step_variables)
    run("switches", step_switches)
    run("self_switches", step_self_switches)
    run("system", step_system)

    result["errors"] = errors


def read_save(path: str) -> dict:
    """读取一个真实 RMXP 存档，返回结构化 dict。

    拿不到的字段一律给 ``None``，不会因为某个字段缺失而抛异常。
    文件本身不是可解析的 Marshal 时，异常会向上抛（这是真的坏文件）。
    """
    path = os.fspath(path)
    sections, chunks, is_gzip = _load_sections_from_file(path)

    result: dict[str, Any] = {
        "path": path,
        "gzip": is_gzip,
        "chunk_classes": [_class_name(obj) for _, _, obj in chunks],
        "section_classes": [_class_name(obj) for obj in sections],
        "map_id": None,
        "player_pos": None,
        "gold": None,
        "actor": None,
        "equips": None,
        "variables": None,
        "switches": None,
        "self_switches": None,
        "items": None,
        "weapons": None,
        "armors": None,
        # 额外但调试时很有用的字段
        "party_actor_ids": None,
        "steps": None,
        "save_count": None,
        # 字段抽取阶段被容忍、并记录下来的失败（正常为空列表）。
        "errors": [],
    }

    _extract_fields(sections, result)
    return result


def dump_all_chunks(path: str) -> list[dict]:
    """调试用：列出每段外层对象的 ruby_class。

    返回的每项包含 ``index / offset / size / ruby_class``；
    如果某段是「zlib 字符串数组」，会额外带一个 ``sections`` 列表。
    """
    path = os.fspath(path)
    with open(path, "rb") as f:
        raw = f.read()
    inner, is_gzip = decompress_if_gzip(raw)
    chunks = _read_outer_chunks(inner)
    result: list[dict] = []
    for index, (offset, size, obj) in enumerate(chunks):
        item: dict[str, Any] = {
            "index": index,
            "offset": offset,
            "size": size,
            "ruby_class": _class_name(obj),
        }
        nested = _try_decode_sections(obj)
        if nested is not None:
            item["sections"] = [
                {"index": i, "ruby_class": _class_name(sub)} for i, sub in enumerate(nested)
            ]
        result.append(item)
    if result:
        result[0]["gzip"] = is_gzip
    return result
