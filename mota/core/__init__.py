"""mota 纯 Python 计算核心。

目前包含：

* :mod:`mota.core.marshal_reader` —— Ruby Marshal 4.8 读取器；
* :mod:`mota.core.adapters` —— RMXP 存档 / rxdata 适配器。
"""

from .marshal_reader import (
    Color,
    MarshalError,
    Rect,
    RubyArray,
    RubyClass,
    RubyHash,
    RubyModule,
    RubyObject,
    RubyRegexp,
    RubyString,
    RubySymbol,
    Table,
    Tone,
    dump,
    load,
    load_stream,
    loads,
    loads_all,
)

__all__ = [
    "MarshalError",
    "RubyObject",
    "RubyString",
    "RubySymbol",
    "RubyClass",
    "RubyModule",
    "RubyRegexp",
    "RubyArray",
    "RubyHash",
    "Table",
    "Color",
    "Tone",
    "Rect",
    "loads",
    "load",
    "load_stream",
    "loads_all",
    "dump",
]
