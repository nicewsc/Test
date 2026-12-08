"""RMXP 数据文件（Data/*.rxdata）读取适配器。

这些文件是裸 Marshal 4.8；本模块只是 :mod:`mota.core.marshal_reader` 的
薄封装，另外提供一个把解码结果转成普通 dict/list 的 ``to_plain`` 工具，
方便上层计算逻辑使用。
"""
from __future__ import annotations

import gzip
import os
from typing import Any

from ..marshal_reader import (
    Color,
    Rect,
    RubyArray,
    RubyHash,
    RubyObject,
    RubyRegexp,
    RubyString,
    RubySymbol,
    Table,
    Tone,
    loads,
    loads_all,
)

__all__ = ["read_rxdata", "read_rxdata_all", "to_plain"]


def _read_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) >= 3 and raw[:3] == b"\x1f\x8b\x08":
        return gzip.decompress(raw)
    return raw


def read_rxdata(path: str) -> Any:
    """读取一个 ``.rxdata``，返回 Marshal 解出的对象。

    会自动识别 gzip（Challenge*.rxdata 就是 gzip 包着的 Marshal Bitmap）。
    """
    return loads(_read_bytes(os.fspath(path)))


def read_rxdata_all(path: str) -> list[Any]:
    """读取一个可能包含多段连续 Marshal 的 ``.rxdata``。"""
    return loads_all(_read_bytes(os.fspath(path)))


def _class_name(obj: Any) -> str:
    if isinstance(obj, RubyObject):
        return obj.ruby_class
    if isinstance(obj, Table):
        return "Table"
    if isinstance(obj, Color):
        return "Color"
    if isinstance(obj, Tone):
        return "Tone"
    if isinstance(obj, Rect):
        return "Rect"
    if isinstance(obj, RubyArray):
        return "Array"
    if isinstance(obj, RubyHash):
        return "Hash"
    return type(obj).__name__


def to_plain(obj: Any, _seen: set[int] | None = None) -> Any:
    """把解码结果转成只含 dict/list/基础类型的结构。

    对象会变成 ``{"__class__": "RPG::Weapon", "attrs": {...}}``；
    Table 会带 ``dim/xsize/ysize/zsize/data``。循环引用用 ``None`` 截断。
    """
    if _seen is None:
        _seen = set()
    if obj is None or isinstance(obj, (bool, int, float)):
        return obj
    if isinstance(obj, (RubyString, RubySymbol)):
        return str(obj)
    if isinstance(obj, RubyRegexp):
        return {"__class__": "Regexp", "source": str(obj.source), "options": obj.options}
    if isinstance(obj, Table):
        return {
            "__class__": "Table",
            "dim": obj.dim,
            "xsize": obj.xsize,
            "ysize": obj.ysize,
            "zsize": obj.zsize,
            "data": list(obj.data),
        }
    if isinstance(obj, Color):
        return {"__class__": "Color", "r": obj.r, "g": obj.g, "b": obj.b, "a": obj.a}
    if isinstance(obj, Tone):
        return {
            "__class__": "Tone",
            "r": obj.r,
            "g": obj.g,
            "b": obj.b,
            "gray": obj.gray,
        }
    if isinstance(obj, Rect):
        return {
            "__class__": "Rect",
            "x": obj.x,
            "y": obj.y,
            "width": obj.width,
            "height": obj.height,
        }
    if isinstance(obj, RubyObject):
        oid = id(obj)
        if oid in _seen:
            return None
        _seen.add(oid)
        return {
            "__class__": obj.ruby_class,
            "attrs": {k: to_plain(v, _seen) for k, v in obj.attrs.items()},
        }
    if isinstance(obj, (list, tuple)):
        oid = id(obj)
        if oid in _seen:
            return None
        _seen.add(oid)
        return [to_plain(x, _seen) for x in obj]
    if isinstance(obj, dict):
        oid = id(obj)
        if oid in _seen:
            return None
        _seen.add(oid)
        out = {}
        for k, v in obj.items():
            if hasattr(k, "value"):
                k = k.value
            out[str(k)] = to_plain(v, _seen)
        return out
    return obj
