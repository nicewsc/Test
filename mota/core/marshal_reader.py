"""纯 Python 的 Ruby Marshal 4.8 读取器。

只依赖标准库。支持 RMXP / RGSS 里实际会出现的全部类型：

    nil / true / false / Fixnum / Bignum / Float / String / Symbol
    Array / Hash（含默认值）/ Object / UserDef / UserMarshal
    Struct / Class / Module / UClass / Data / IVar / Extended

设计取向是「忠实保留信息」而不是「尽量转成 Python 原生类型」：

* 对象保留为 :class:`RubyObject`，实例变量放到 ``attrs``；
* 字符串保留原始字节和编码信息（:class:`RubyString`）；
* 对象引用表严格按 Ruby 的规则登记，保证共享引用解码后 ``id()`` 相同；
* 未知的 userdef（Bitmap / Font / 自定义 C 扩展类型）不报错，
  保留为带 ``raw_bytes`` 的 :class:`RubyObject`。

入口：

    loads(data)                 -> 单个对象
    load(path)                  -> 单个对象（读文件）
    load_stream(data, offset)   -> (对象, 下一个起始偏移)
    loads_all(data)             -> 连续多段 Marshal
    dump(obj)                   -> 反向编码（本期可选实现）
"""
from __future__ import annotations

import struct
from typing import Any, Iterable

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

HEADER = b"\x04\x08"

# Marshal 类型字节
TYPE_NIL = ord("0")
TYPE_TRUE = ord("T")
TYPE_FALSE = ord("F")
TYPE_FIXNUM = ord("i")
TYPE_EXTENDED = ord("e")
TYPE_UCLASS = ord("C")
TYPE_OBJECT = ord("o")
TYPE_DATA = ord("d")
TYPE_USERDEF = ord("u")
TYPE_USRMARSHAL = ord("U")
TYPE_FLOAT = ord("f")
TYPE_BIGNUM = ord("l")
TYPE_STRING = ord('"')
TYPE_REGEXP = ord("/")
TYPE_ARRAY = ord("[")
TYPE_HASH = ord("{")
TYPE_HASH_DEF = ord("}")
TYPE_STRUCT = ord("S")
TYPE_MODULE_OLD = ord("M")
TYPE_CLASS = ord("c")
TYPE_MODULE = ord("m")
TYPE_SYMBOL = ord(":")
TYPE_SYMLINK = ord(";")
TYPE_LINK = ord("@")
TYPE_IVAR = ord("I")


class MarshalError(Exception):
    """Marshal 数据不合法、被截断或遇到不支持的类型。"""


# ---------------------------------------------------------------------------
# 数据结构
# ---------------------------------------------------------------------------


class RubyObject:
    """Marshal 里的普通 Ruby 对象（``o`` / ``S`` / ``U`` / ``d``）。

    Attributes
    ----------
    ruby_class:
        类名，例如 ``"RPG::Weapon"``、``"Game_Actor"``。
    attrs:
        实例变量字典，键已去掉前导 ``@``。Struct 的成员名本来就没有 ``@``。
    raw_bytes:
        未知 userdef（``u``）的原始 payload。
    marshal_value:
        ``U`` / ``d`` 里携带的那个普通 Marshal 对象。
    is_struct:
        是否是 ``S``（Struct）类型。
    struct_members:
        Struct 成员名顺序。
    extended:
        ``e`` 扩展进来的模块名列表。
    """

    __slots__ = (
        "ruby_class",
        "attrs",
        "raw_bytes",
        "marshal_value",
        "is_struct",
        "struct_members",
        "extended",
        "is_data",
        "is_usrmarshal",
    )

    def __init__(self, ruby_class: str, attrs: dict[str, Any] | None = None):
        self.ruby_class = ruby_class
        self.attrs: dict[str, Any] = attrs if attrs is not None else {}
        self.raw_bytes: bytes | None = None
        self.marshal_value: Any = None
        self.is_struct = False
        self.struct_members: list[str] = []
        self.extended: list[str] = []
        self.is_data = False
        self.is_usrmarshal = False

    def __repr__(self) -> str:
        if self.raw_bytes is not None:
            return f"RubyObject({self.ruby_class!r}, raw_bytes={len(self.raw_bytes)}B)"
        if self.is_struct:
            return f"RubyObject({self.ruby_class!r}, struct, {len(self.attrs)} members)"
        return f"RubyObject({self.ruby_class!r}, {len(self.attrs)} attrs)"


class RubyString(str):
    """Ruby String。

    值是按 UTF-8 解码后的文本（非法字节用 U+FFFD 替换）；``raw`` 保留原始字节。
    """

    __slots__ = ("raw", "ivars", "ruby_class", "extended", "encoding")

    def __new__(cls, text: str, raw: bytes | None = None) -> "RubyString":
        obj = str.__new__(cls, text)
        obj.raw = raw if raw is not None else text.encode("utf-8", "replace")
        obj.ivars = {}
        obj.ruby_class = "String"
        obj.extended = []
        obj.encoding = None
        return obj


class RubySymbol(str):
    """Ruby Symbol；作为 str 使用，方便和普通字符串比较。"""

    __slots__ = ()


class RubyClass(str):
    """Ruby Class 对象（``c``）。"""

    __slots__ = ()


class RubyModule(str):
    """Ruby Module 对象（``m`` / ``M``）。"""

    __slots__ = ()


class RubyRegexp:
    """Ruby Regexp（``/``）。本期存档里基本不会出现，保留最小信息。"""

    __slots__ = ("source", "options", "ivars", "extended", "ruby_class")

    def __init__(self, source: RubyString, options: int):
        self.source = source
        self.options = options
        self.ivars = {}
        self.extended = []
        self.ruby_class = "Regexp"

    def __repr__(self) -> str:
        return f"RubyRegexp({self.source!r}, options={self.options})"


class RubyArray(list):
    """Ruby Array；带 ivars / 子类信息。"""

    __slots__ = ("ivars", "ruby_class", "extended")

    def __init__(self, iterable: Iterable[Any] = ()):
        super().__init__(iterable)
        self.ivars = {}
        self.ruby_class = "Array"
        self.extended = []


class _UnhashableKey:
    """Hash 里出现不可哈希键时的包装（Ruby 允许数组等做键）。"""

    __slots__ = ("value",)

    def __init__(self, value: Any):
        self.value = value

    def __hash__(self) -> int:
        return id(self)

    def __eq__(self, other: object) -> bool:
        return self is other

    def __repr__(self) -> str:
        return f"_UnhashableKey({self.value!r})"


class RubyHash(dict):
    """Ruby Hash；保留默认值（``{`` ... ``}`` default）。"""

    __slots__ = ("ivars", "ruby_class", "extended", "default")

    def __init__(self):
        super().__init__()
        self.ivars = {}
        self.ruby_class = "Hash"
        self.extended = []
        self.default: Any = None


class Table:
    """RGSS Table（userdef ``Table``）。

    payload 布局（实测）：``<5i`` = dim, xsize, ysize, zsize, count，
    后面跟 count 个 ``<h``（int16）。
    """

    __slots__ = ("dim", "xsize", "ysize", "zsize", "data", "ivars", "extended")

    def __init__(self, dim: int, xsize: int, ysize: int, zsize: int, data: list[int]):
        self.dim = dim
        self.xsize = xsize
        self.ysize = ysize
        self.zsize = zsize
        self.data = data
        self.ivars = {}
        self.extended = []

    def __getitem__(self, xy: Any) -> int:
        """支持 ``t[x]``、``t[x, y]``、``t[x, y, z]``。"""
        if isinstance(xy, (tuple, list)):
            vals = list(xy)
            if len(vals) == 0:
                raise IndexError("Table index is empty")
            if len(vals) > 3:
                raise IndexError("Table index takes at most 3 dimensions")
            x = int(vals[0])
            y = int(vals[1]) if len(vals) > 1 else 0
            z = int(vals[2]) if len(vals) > 2 else 0
        else:
            x, y, z = int(xy), 0, 0
        return self.data[x + y * self.xsize + z * self.xsize * self.ysize]

    def __len__(self) -> int:
        return len(self.data)

    def __repr__(self) -> str:
        return f"Table(dim={self.dim}, {self.xsize}x{self.ysize}x{self.zsize})"


class Color:
    """RGSS Color（userdef ``Color``）。"""

    __slots__ = ("r", "g", "b", "a", "ivars", "extended")

    def __init__(self, r: float, g: float, b: float, a: float = 255.0):
        self.r = r
        self.g = g
        self.b = b
        self.a = a
        self.ivars = {}
        self.extended = []

    def __repr__(self) -> str:
        return f"Color({self.r}, {self.g}, {self.b}, {self.a})"


class Tone:
    """RGSS Tone（userdef ``Tone``）。"""

    __slots__ = ("r", "g", "b", "gray", "ivars", "extended")

    def __init__(self, r: float, g: float, b: float, gray: float = 0.0):
        self.r = r
        self.g = g
        self.b = b
        self.gray = gray
        self.ivars = {}
        self.extended = []

    def __repr__(self) -> str:
        return f"Tone({self.r}, {self.g}, {self.b}, {self.gray})"


class Rect:
    """RGSS Rect（userdef ``Rect``）。"""

    __slots__ = ("x", "y", "width", "height", "ivars", "extended")

    def __init__(self, x: int, y: int, width: int, height: int):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.ivars = {}
        self.extended = []

    def __repr__(self) -> str:
        return f"Rect({self.x}, {self.y}, {self.width}, {self.height})"


# ---------------------------------------------------------------------------
# 读取器
# ---------------------------------------------------------------------------


class _Reader:
    def __init__(self, data: bytes, offset: int = 0):
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("marshal data must be bytes-like")
        self.data = bytes(data)
        self.start = offset
        if offset < 0 or offset + len(HEADER) > len(self.data):
            raise MarshalError(f"marshal data too short at offset {offset}")
        if self.data[offset : offset + 2] != HEADER:
            got = self.data[offset : offset + 2].hex()
            raise MarshalError(
                f"invalid marshal 4.8 header at offset {offset}: 0x{got} (expected 0x0408)"
            )
        self.pos = offset + 2
        self.symbols: list[str] = []
        self.objects: list[Any] = []

    # -- 基础读取 ---------------------------------------------------------

    def _need(self, n: int) -> None:
        if self.pos + n > len(self.data):
            raise MarshalError(
                f"truncated marshal data: need {n} byte(s) at offset {self.pos}, "
                f"total {len(self.data)} (stream started at {self.start})"
            )

    def byte(self) -> int:
        self._need(1)
        value = self.data[self.pos]
        self.pos += 1
        return value

    def long(self) -> int:
        """Ruby Marshal 的变长整数（见 marshal.c 的 r_long）。

        0                -> 0
        1..4             -> 后跟 1..4 字节无符号小端
        5..127           -> c - 5          (0..122)
        128..250         -> c - 251        (-123..-1)
        252..255         -> 256-c 字节有符号小端（-124..-2^31）
        """
        c = self.byte()
        if c == 0:
            return 0
        if 1 <= c <= 4:
            self._need(c)
            value = int.from_bytes(self.data[self.pos : self.pos + c], "little")
            self.pos += c
            return value
        if 5 <= c <= 127:
            return c - 5
        if 128 <= c <= 250:
            return c - 251
        if c >= 252:
            n = 256 - c
            self._need(n)
            # Ruby 的负数变长整数：读 n 个字节无符号小端，再减去 2^(8n)。
            # 不能用 signed=True：-227 编码为 ff 1d（1 个字节只装得下 29），
            # 最高位并没有置 1，按有符号解出来会是 +29。
            value = int.from_bytes(
                self.data[self.pos : self.pos + n], "little"
            )
            self.pos += n
            return value - (1 << (8 * n))
        # c == 251：Ruby 的 w_long 不会生成这个字节。
        raise MarshalError(f"invalid long marker 0x{c:02x} at offset {self.pos - 1}")

    def raw(self, n: int) -> bytes:
        if n < 0:
            raise MarshalError(f"negative length {n} at offset {self.pos}")
        self._need(n)
        value = self.data[self.pos : self.pos + n]
        self.pos += n
        return value

    def symbol(self) -> str:
        t = self.byte()
        if t == TYPE_SYMBOL:
            n = self.long()
            raw = self.raw(n)
            text = raw.decode("utf-8", "replace")
            self.symbols.append(text)
            return text
        if t == TYPE_SYMLINK:
            idx = self.long()
            if idx < 0 or idx >= len(self.symbols):
                raise MarshalError(f"bad symbol link index {idx} at offset {self.pos}")
            return self.symbols[idx]
        raise MarshalError(
            f"expected symbol (type ':' or ';') at offset {self.pos - 1}, got 0x{t:02x}"
        )

    def _register(self, obj: Any) -> Any:
        """登记进对象引用表。

        Ruby 只登记有实体的对象：String / Array / Hash / Object(o) /
        UserDef(u) / UserMarshal(U) / Struct(S) / Bignum(l) / Float(f) /
        Class(c) / Module(m) / Data(d) / Regexp(/)。nil / true / false /
        Fixnum(i) / Symbol 不登记。
        """
        self.objects.append(obj)
        return obj

    # -- 类型分发 ---------------------------------------------------------

    def value(self) -> Any:
        t = self.byte()
        if t == TYPE_NIL:
            return None
        if t == TYPE_TRUE:
            return True
        if t == TYPE_FALSE:
            return False
        if t == TYPE_FIXNUM:
            return self.long()
        if t == TYPE_FLOAT:
            return self._float()
        if t == TYPE_BIGNUM:
            return self._bignum()
        if t == TYPE_STRING:
            return self._string()
        if t == TYPE_SYMBOL or t == TYPE_SYMLINK:
            self.pos -= 1
            return RubySymbol(self.symbol())
        if t == TYPE_LINK:
            idx = self.long()
            if idx < 0 or idx >= len(self.objects):
                raise MarshalError(
                    f"bad object link index {idx} at offset {self.pos} "
                    f"(object table has {len(self.objects)} entries)"
                )
            return self.objects[idx]
        if t == TYPE_ARRAY:
            return self._array()
        if t == TYPE_HASH or t == TYPE_HASH_DEF:
            return self._hash(t == TYPE_HASH_DEF)
        if t == TYPE_OBJECT:
            return self._object()
        if t == TYPE_USERDEF:
            return self._userdef()
        if t == TYPE_USRMARSHAL:
            return self._usrmarshal()
        if t == TYPE_STRUCT:
            return self._struct()
        if t == TYPE_CLASS:
            return self._class_object()
        if t == TYPE_MODULE or t == TYPE_MODULE_OLD:
            return self._module_object(t)
        if t == TYPE_UCLASS:
            return self._uclass()
        if t == TYPE_IVAR:
            return self._ivar()
        if t == TYPE_EXTENDED:
            return self._extended()
        if t == TYPE_REGEXP:
            return self._regexp()
        if t == TYPE_DATA:
            return self._data()
        raise MarshalError(
            f"unsupported marshal type 0x{t:02x} ({chr(t)!r}) at offset {self.pos - 1}"
        )

    # -- 各类型实现 -------------------------------------------------------

    def _float(self) -> float:
        n = self.long()
        raw = self.raw(n)
        # RMXP（Ruby 1.8 / RGSS）写出的 float 有时是 NUL 结尾、后面还带额外字节；
        # Ruby 自己读的时候按 C 字符串处理，所以这里也截断到第一个 NUL。
        text = raw.split(b"\x00", 1)[0].decode("ascii", "replace").strip()
        try:
            value = float(text)
        except ValueError as exc:
            raise MarshalError(
                f"bad float payload {text!r} at offset {self.pos - n}"
            ) from exc
        return self._register(value)

    def _bignum(self) -> int:
        sign = self.byte()
        if sign not in (ord("+"), ord("-")):
            raise MarshalError(
                f"bad bignum sign 0x{sign:02x} at offset {self.pos - 1}"
            )
        n = self.long()
        raw = self.raw(2 * n)
        value = 0
        for i in range(n):
            value |= int.from_bytes(raw[2 * i : 2 * i + 2], "little") << (16 * i)
        if sign == ord("-"):
            value = -value
        return self._register(value)

    def _string(self) -> RubyString:
        n = self.long()
        raw = self.raw(n)
        text = raw.decode("utf-8", "replace")
        return self._register(RubyString(text, raw))

    def _array(self) -> RubyArray:
        n = self.long()
        if n < 0:
            raise MarshalError(f"negative array size {n} at offset {self.pos}")
        arr = self._register(RubyArray())
        for _ in range(n):
            arr.append(self.value())
        return arr

    def _hash(self, has_default_marker: bool) -> RubyHash:
        # `}` 是 Hash 类型的另一种前缀：它表示后面还有默认值对象。
        n = self.long()
        if n < 0:
            raise MarshalError(f"negative hash size {n} at offset {self.pos}")
        h = self._register(RubyHash())
        for _ in range(n):
            key = self.value()
            val = self.value()
            self._hash_set(h, key, val)
        if has_default_marker:
            h.default = self.value()
        return h

    @staticmethod
    def _hash_set(h: RubyHash, key: Any, val: Any) -> None:
        try:
            h[key] = val
        except TypeError:
            h[_UnhashableKey(key)] = val

    def _object(self) -> RubyObject:
        cls = self.symbol()
        n = self.long()
        if n < 0:
            raise MarshalError(f"negative ivar count {n} at offset {self.pos}")
        obj = self._register(RubyObject(cls))
        for _ in range(n):
            key = self.symbol()
            obj.attrs[_strip_at(key)] = self.value()
        return obj

    def _struct(self) -> RubyObject:
        cls = self.symbol()
        n = self.long()
        if n < 0:
            raise MarshalError(f"negative struct size {n} at offset {self.pos}")
        obj = self._register(RubyObject(cls))
        obj.is_struct = True
        for _ in range(n):
            key = self.symbol()
            obj.attrs[_strip_at(key)] = self.value()
            obj.struct_members.append(_strip_at(key))
        return obj

    def _usrmarshal(self) -> RubyObject:
        cls = self.symbol()
        # Ruby 先分配对象并登记，再读取 marshal_dump 的返回值；这样环引用才正确。
        obj = self._register(RubyObject(cls))
        obj.is_usrmarshal = True
        obj.marshal_value = self.value()
        return obj

    def _data(self) -> RubyObject:
        cls = self.symbol()
        obj = self._register(RubyObject(cls))
        obj.is_data = True
        obj.marshal_value = self.value()
        return obj

    def _userdef(self) -> RubyObject | Table | Color | Tone | Rect:
        cls = self.symbol()
        n = self.long()
        payload = self.raw(n)
        obj = _make_userdef(cls, payload)
        return self._register(obj)

    def _class_object(self) -> RubyClass:
        n = self.long()
        name = self.raw(n).decode("utf-8", "replace")
        return self._register(RubyClass(name))

    def _module_object(self, t: int) -> RubyModule:
        if t == TYPE_MODULE:
            n = self.long()
            name = self.raw(n).decode("utf-8", "replace")
        else:  # TYPE_MODULE_OLD：旧格式里是 symbol
            name = self.symbol()
        return self._register(RubyModule(name))

    def _uclass(self) -> Any:
        cls = self.symbol()
        inner = self.value()
        # Ruby 的 C 类型只用于 String/Array/Hash 的子类，改变的是同一个对象。
        if isinstance(inner, (RubyString, RubyArray, RubyHash, RubyRegexp)):
            inner.ruby_class = cls
            return inner
        if isinstance(inner, RubyObject):
            # 理论上不会走到这里；保留类名，避免丢信息。
            inner.extended.append(cls)
            return inner
        # 极端情况下是别的内建类型：包一层，至少不崩。
        return RubyObject(cls, {"value": inner})

    def _ivar(self) -> Any:
        obj = self.value()
        n = self.long()
        if n < 0:
            raise MarshalError(f"negative ivar count {n} at offset {self.pos}")
        for _ in range(n):
            key = _strip_at(self.symbol())
            val = self.value()
            _attach_ivar(obj, key, val)
        return obj

    def _extended(self) -> Any:
        mod = self.symbol()
        obj = self.value()
        if isinstance(obj, RubyObject):
            obj.extended.append(mod)
        elif hasattr(obj, "extended"):
            obj.extended.append(mod)
        elif isinstance(obj, str):
            # str 子类 / 普通 str 没有 extended 槽位时，记到模块级旁表
            _EXTRA_EXTENDED.setdefault(id(obj), []).append(mod)
        return obj

    def _regexp(self) -> RubyRegexp:
        n = self.long()
        raw = self.raw(n)
        options = self.byte()
        source = RubyString(raw.decode("utf-8", "replace"), raw)
        return self._register(RubyRegexp(source, options))


_EXTRA_EXTENDED: dict[int, list[str]] = {}


def _strip_at(key: str) -> str:
    return key[1:] if key.startswith("@") else key


def _attach_ivar(obj: Any, key: str, val: Any) -> None:
    """把 ``I`` 携带的实例变量挂到内部对象上。"""
    if isinstance(obj, RubyObject):
        obj.attrs[key] = val
        return
    if isinstance(obj, RubyString):
        obj.ivars[key] = val
        if key == "E":
            obj.encoding = "UTF-8" if val else "US-ASCII"
        return
    if isinstance(obj, (RubyArray, RubyHash, RubyRegexp)):
        obj.ivars[key] = val
        return
    if isinstance(obj, (Table, Color, Tone, Rect)):
        obj.ivars[key] = val
        return
    # 立即值（nil/true/false/Fixnum/Symbol/Float）在 Ruby 里不能带 ivar。
    _EXTRA_IVARS.setdefault(id(obj), {})[key] = val


_EXTRA_IVARS: dict[int, dict[str, Any]] = {}


def _make_userdef(cls: str, payload: bytes) -> Any:
    if cls == "Table":
        if len(payload) < 20:
            raise MarshalError(
                f"Table payload too short: {len(payload)} bytes (need 20-byte header)"
            )
        dim, xsize, ysize, zsize, count = struct.unpack("<5i", payload[:20])
        if count < 0:
            raise MarshalError(f"Table with negative element count {count}")
        end = 20 + 2 * count
        if end > len(payload):
            raise MarshalError(
                f"Table payload truncated: header says {count} elements "
                f"({end} bytes), payload only {len(payload)}"
            )
        data = list(struct.unpack("<%dh" % count, payload[20:end]))
        return Table(dim, xsize, ysize, zsize, data)
    if cls == "Color":
        if len(payload) < 32:
            raise MarshalError(f"Color payload too short: {len(payload)} bytes")
        r, g, b, a = struct.unpack("<4d", payload[:32])
        return Color(r, g, b, a)
    if cls == "Tone":
        if len(payload) < 32:
            raise MarshalError(f"Tone payload too short: {len(payload)} bytes")
        r, g, b, gray = struct.unpack("<4d", payload[:32])
        return Tone(r, g, b, gray)
    if cls == "Rect":
        if len(payload) < 16:
            raise MarshalError(f"Rect payload too short: {len(payload)} bytes")
        x, y, width, height = struct.unpack("<4l", payload[:16])
        return Rect(x, y, width, height)
    obj = RubyObject(cls)
    obj.raw_bytes = payload
    return obj


# ---------------------------------------------------------------------------
# 公开入口
# ---------------------------------------------------------------------------


def load_stream(data: bytes, offset: int = 0) -> tuple[Any, int]:
    """从 ``offset`` 开始读取一段 Marshal，返回 ``(对象, 下一段起始偏移)``。"""
    reader = _Reader(data, offset)
    obj = reader.value()
    return obj, reader.pos


def loads(data: bytes) -> Any:
    """解码单段 Marshal 数据。"""
    obj, _ = load_stream(data, 0)
    return obj


def load(path: str) -> Any:
    """读取文件并解码单段 Marshal。"""
    with open(path, "rb") as f:
        return loads(f.read())


def loads_all(data: bytes) -> list[Any]:
    """解码连续多段裸 Marshal（没有长度前缀）。"""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("marshal data must be bytes-like")
    data = bytes(data)
    result: list[Any] = []
    offset = 0
    while offset < len(data):
        obj, offset = load_stream(data, offset)
        result.append(obj)
    return result


# ---------------------------------------------------------------------------
# 反向编码（可选，但保证 dump 出来的数据能被本模块 loads 回来）
# ---------------------------------------------------------------------------


class _Dumper:
    def __init__(self):
        self.symbols: dict[str, int] = {}
        self.objects: dict[int, int] = {}

    def write_long(self, value: int) -> bytes:
        if value == 0:
            return b"\x00"
        if 0 < value < 123:
            return bytes([value + 5])
        if -124 < value < 0:
            return bytes([value + 251])
        if value > 0:
            raw = value.to_bytes((value.bit_length() + 7) // 8, "little")
            if len(raw) > 4:
                raise MarshalError("dump: integer too large for Marshal long")
            return bytes([len(raw)]) + raw
        # 负数：取最小补码字节数，前缀 256-len。
        n = 1
        while value < -(1 << (8 * n - 1)):
            n += 1
        raw = value.to_bytes(n, "little", signed=True)
        return bytes([256 - n]) + raw

    def write_symbol(self, name: str) -> bytes:
        if name in self.symbols:
            return b";" + self.write_long(self.symbols[name])
        self.symbols[name] = len(self.symbols)
        raw = name.encode("utf-8")
        return b":" + self.write_long(len(raw)) + raw

    def write_string_raw(self, raw: bytes) -> bytes:
        return b'"' + self.write_long(len(raw)) + raw

    def write_value(self, obj: Any) -> bytes:
        if obj is None:
            return b"0"
        if obj is True:
            return b"T"
        if obj is False:
            return b"F"
        if isinstance(obj, RubySymbol):
            return self.write_symbol(str(obj))
        if isinstance(obj, bool):
            return b"T" if obj else b"F"
        if isinstance(obj, int):
            if -0x40000000 <= obj <= 0x3FFFFFFF:
                return b"i" + self.write_long(obj)
            return self._ref(obj, lambda: self.write_bignum(obj))
        if isinstance(obj, float):
            text = repr(obj)
            if obj != obj:
                text = "nan"
            elif obj == float("inf"):
                text = "inf"
            elif obj == float("-inf"):
                text = "-inf"
            raw = text.encode("ascii")
            return self._ref(
                obj, lambda: b"f" + self.write_long(len(raw)) + raw
            )
        if isinstance(obj, RubyString):
            return self._ref(obj, lambda: self.write_string_raw(obj.raw))
        if isinstance(obj, RubyClass):
            raw = str(obj).encode("utf-8")
            return self._ref(
                obj, lambda: b"c" + self.write_long(len(raw)) + raw
            )
        if isinstance(obj, RubyModule):
            raw = str(obj).encode("utf-8")
            return self._ref(
                obj, lambda: b"m" + self.write_long(len(raw)) + raw
            )
        if isinstance(obj, str):
            raw = obj.encode("utf-8")
            return self._ref(obj, lambda: self.write_string_raw(raw))
        if isinstance(obj, RubyRegexp):
            raw = obj.source.raw
            return self._ref(
                obj,
                lambda: b"/"
                + self.write_long(len(raw))
                + raw
                + bytes([obj.options & 0xFF]),
            )
        if isinstance(obj, Table):
            payload = struct.pack("<5i", obj.dim, obj.xsize, obj.ysize, obj.zsize, len(obj.data))
            payload += struct.pack("<%dh" % len(obj.data), *obj.data)
            return self._ref(obj, lambda: self.write_userdef("Table", payload))
        if isinstance(obj, Color):
            payload = struct.pack("<4d", obj.r, obj.g, obj.b, obj.a)
            return self._ref(obj, lambda: self.write_userdef("Color", payload))
        if isinstance(obj, Tone):
            payload = struct.pack("<4d", obj.r, obj.g, obj.b, obj.gray)
            return self._ref(obj, lambda: self.write_userdef("Tone", payload))
        if isinstance(obj, Rect):
            payload = struct.pack("<4l", obj.x, obj.y, obj.width, obj.height)
            return self._ref(obj, lambda: self.write_userdef("Rect", payload))
        if isinstance(obj, RubyObject):
            return self.write_ruby_object(obj)
        if isinstance(obj, RubyArray):
            return self.write_array(obj)
        if isinstance(obj, RubyHash):
            return self.write_hash(obj)
        if isinstance(obj, list):
            return self.write_array(obj)
        if isinstance(obj, dict):
            return self.write_hash(obj)
        raise MarshalError(f"dump: unsupported object type {type(obj).__name__}")

    def write_bignum(self, value: int) -> bytes:
        sign = b"+" if value >= 0 else b"-"
        value = abs(value)
        words = []
        while value:
            words.append(value & 0xFFFF)
            value >>= 16
        if not words:
            words = [0]
        return (
            b"l"
            + sign
            + self.write_long(len(words))
            + b"".join(struct.pack("<H", w) for w in words)
        )

    def write_userdef(self, cls: str, payload: bytes) -> bytes:
        return b"u" + self.write_symbol(cls) + self.write_long(len(payload)) + payload

    def _ref(self, obj: Any, write_body) -> bytes:
        key = id(obj)
        if key in self.objects:
            return b"@" + self.write_long(self.objects[key])
        self.objects[key] = len(self.objects)
        return write_body()

    def write_array(self, obj: list) -> bytes:
        def body() -> bytes:
            out = [b"[" + self.write_long(len(obj))]
            for item in obj:
                out.append(self.write_value(item))
            return b"".join(out)

        return self._ref(obj, body)

    def write_hash(self, obj: dict) -> bytes:
        def body() -> bytes:
            has_default = getattr(obj, "default", None) is not None
            head = b"}" if has_default else b"{"
            out = [head + self.write_long(len(obj))]
            for k, v in obj.items():
                if isinstance(k, _UnhashableKey):
                    k = k.value
                out.append(self.write_value(k))
                out.append(self.write_value(v))
            if has_default:
                out.append(self.write_value(obj.default))
            return b"".join(out)

        return self._ref(obj, body)

    def write_ruby_object(self, obj: RubyObject) -> bytes:
        if obj.is_struct:
            def body() -> bytes:
                out = [b"S" + self.write_symbol(obj.ruby_class) + self.write_long(len(obj.attrs))]
                for key in obj.struct_members or list(obj.attrs):
                    out.append(self.write_symbol(key))
                    out.append(self.write_value(obj.attrs.get(key)))
                return b"".join(out)
            return self._ref(obj, body)
        if obj.raw_bytes is not None:
            return self._ref(
                obj, lambda: self.write_userdef(obj.ruby_class, obj.raw_bytes)
            )
        if obj.is_usrmarshal or obj.is_data or obj.marshal_value is not None:
            kind = b"d" if obj.is_data else b"U"
            def body() -> bytes:
                return kind + self.write_symbol(obj.ruby_class) + self.write_value(obj.marshal_value)
            return self._ref(obj, body)

        def body() -> bytes:
            out = [b"o" + self.write_symbol(obj.ruby_class) + self.write_long(len(obj.attrs))]
            for key, val in obj.attrs.items():
                out.append(self.write_symbol("@" + key))
                out.append(self.write_value(val))
            return b"".join(out)

        return self._ref(obj, body)


def dump(obj: Any) -> bytes:
    """把本模块解出来的对象重新编码成 Ruby Marshal 4.8。

    本期不要求完整兼容所有 Ruby 类型，但保证 ``loads(dump(x))`` 结构一致。
    """
    return HEADER + _Dumper().write_value(obj)
