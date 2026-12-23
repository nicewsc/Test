#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Marshal 读取器 / RMXP 存档适配器的测试。

既可以用 pytest 跑：

    python -m pytest mota/core/tests -q

也可以直接跑（不依赖 pytest）：

    python mota/core/tests/test_marshal.py

直接跑会打印每一项的统计，失败时以非 0 退出。
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mota.core.marshal_reader import (  # noqa: E402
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
from mota.core.adapters.save_reader import dump_all_chunks, read_save  # noqa: E402

GAME_DIR = Path(os.environ.get("MOTA_GAME_DIR", r"C:\Users\wsc\Desktop\MagicTower"))
DATA_DIR = GAME_DIR / "Data"
SAVE_DIR = GAME_DIR / "Save"
DB_PATH = ROOT / "mota" / "panel" / "out" / "database.json"
RUBY = Path(
    os.environ.get(
        "MOTA_RUBY",
        str(
            ROOT
            / "mota"
            / "_tools"
            / "ruby"
            / "rubyinstaller-3.3.6-1-x64"
            / "bin"
            / "ruby.exe"
        ),
    )
)
RUBY_REF = ROOT / "mota" / "core" / "tests" / "ruby_ref.rb"

DB_KEYS = [
    ("Weapons", "Weapons.rxdata"),
    ("Armors", "Armors.rxdata"),
    ("Enemies", "Enemies.rxdata"),
    ("Skills", "Skills.rxdata"),
    ("States", "States.rxdata"),
    ("Items", "Items.rxdata"),
]

SAVE_CASES = ["motaSave1.rxdata", "motaSave100.rxdata", "AutoSave3-Easy.rxdata"]

# Ruby 参考比对的临时目录必须落在仓库内（.tmp 已在 .gitignore）：
# 某些受限环境下 ruby.exe 子进程只能写仓库内路径，系统 Temp 不可写。
_TMP_ROOT = ROOT / ".tmp"
_TMP_ROOT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 规范化 / 比较工具（与 ruby_ref.rb 的 norm 保持一致）
# ---------------------------------------------------------------------------


def _sort_rank(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return 1
    if isinstance(value, float):
        return 2
    if isinstance(value, (str, RubySymbol)):
        return 3
    return 4


def _sort_key(value: Any):
    return (_sort_rank(value), str(value))


# 用来显式区分「没有 default 属性」（普通 dict）和「default 是 None」
# （RubyHash 无默认值）。二者都不该输出 __default__；而 default=0 这类
# falsy 但确实存在的默认值必须保留。
_NO_DEFAULT = object()


def norm(value: Any, seen: dict[int, int] | None = None, counter: list[int] | None = None) -> Any:
    """把 Python 解码结果转成和 ruby_ref.rb 完全一致的 JSON 结构。"""
    if seen is None:
        seen = {}
    if counter is None:
        counter = [0]
    if value is None or isinstance(value, bool) or isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return {"__float__": "nan"}
        if math.isinf(value):
            return {"__float__": "inf" if value > 0 else "-inf"}
        return value
    if isinstance(value, RubySymbol):
        return {"__symbol__": str(value)}
    if isinstance(value, (RubyClass, RubyModule)):
        return {"__class_ref__": str(value)}
    if isinstance(value, str):
        return str(value)
    if isinstance(value, Table):
        return {
            "__class__": "Table",
            "dim": value.dim,
            "xsize": value.xsize,
            "ysize": value.ysize,
            "zsize": value.zsize,
            "data": list(value.data),
        }
    if isinstance(value, Color):
        return {"__class__": "Color", "r": value.r, "g": value.g, "b": value.b, "a": value.a}
    if isinstance(value, Tone):
        return {
            "__class__": "Tone",
            "r": value.r,
            "g": value.g,
            "b": value.b,
            "gray": value.gray,
        }
    if isinstance(value, Rect):
        return {
            "__class__": "Rect",
            "x": value.x,
            "y": value.y,
            "width": value.width,
            "height": value.height,
        }
    if isinstance(value, (list, tuple)):
        oid = id(value)
        if oid in seen:
            return {"__ref__": seen[oid]}
        seen[oid] = counter[0]
        counter[0] += 1
        return [norm(x, seen, counter) for x in value]
    if isinstance(value, dict):
        oid = id(value)
        if oid in seen:
            return {"__ref__": seen[oid]}
        seen[oid] = counter[0]
        counter[0] += 1
        items = []
        for key, val in value.items():
            if hasattr(key, "value"):  # _UnhashableKey
                key = key.value
            items.append((key, val))
        items.sort(key=lambda kv: _sort_key(kv[0]))
        out = {
            "__hash__": [
                [norm(k, seen, counter), norm(v, seen, counter)] for k, v in items
            ]
        }
        default = getattr(value, "default", _NO_DEFAULT)
        if default is not _NO_DEFAULT and default is not None:
            out["__default__"] = norm(default, seen, counter)
        return out
    if isinstance(value, RubyObject):
        oid = id(value)
        if oid in seen:
            return {"__ref__": seen[oid]}
        seen[oid] = counter[0]
        counter[0] += 1
        if value.raw_bytes is not None:
            return {
                "__class__": value.ruby_class,
                "__userdef_hex__": value.raw_bytes.hex(),
            }
        if value.is_usrmarshal or value.is_data:
            return {
                "__class__": value.ruby_class,
                "__marshal_value__": norm(value.marshal_value, seen, counter),
            }
        return {
            "__class__": value.ruby_class,
            "attrs": {k: norm(value.attrs[k], seen, counter) for k in sorted(value.attrs)},
        }
    if isinstance(value, RubyRegexp):
        return {"__class__": "Regexp", "source": str(value.source), "options": value.options}
    return value


def norm_attrs(attrs: dict[str, Any]) -> dict[str, Any]:
    seen: dict[int, int] = {}
    counter = [0]
    return {k: norm(attrs[k], seen, counter) for k in sorted(attrs)}


def diff(a: Any, b: Any, path: str = "") -> list[tuple[str, Any, Any]]:
    """返回差异列表；空列表表示完全一致。"""
    out: list[tuple[str, Any, Any]] = []
    if type(a) is not type(b):
        numeric = (
            isinstance(a, (int, float))
            and isinstance(b, (int, float))
            and not isinstance(a, bool)
            and not isinstance(b, bool)
        )
        if not numeric:
            return [(path + ".type", type(a).__name__, type(b).__name__)]
    if isinstance(a, dict):
        if set(a) != set(b):
            out.append((path + ".keys", sorted(set(a) - set(b)), sorted(set(b) - set(a))))
        for key in sorted(set(a) & set(b)):
            out.extend(diff(a[key], b[key], path + "." + str(key)))
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append((path + ".len", len(a), len(b)))
        for i in range(min(len(a), len(b))):
            out.extend(diff(a[i], b[i], path + "[%d]" % i))
    elif isinstance(a, float):
        if not (a == b or (math.isnan(a) and math.isnan(b))):
            out.append((path, a, b))
    elif a != b:
        out.append((path, a, b))
    return out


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
    return type(obj).__name__


def sanitize_database(value: Any, seen: set[int] | None = None) -> Any:
    """复刻 panel/out/database.json 的导出规则（对象/Tables 只留 __cls__）。"""
    if seen is None:
        seen = set()
    if isinstance(value, (RubyObject, Table, Color, Tone, Rect)):
        return {"__cls__": _class_name(value)}
    if isinstance(value, (list, dict)):
        if id(value) in seen:
            return None
        seen.add(id(value))
        if isinstance(value, list):
            return [sanitize_database(x, seen) for x in value]
        return {str(k): sanitize_database(v, seen) for k, v in value.items()}
    if isinstance(value, (RubyString, RubySymbol)):
        return str(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return value


# ---------------------------------------------------------------------------
# Ruby 参考
# ---------------------------------------------------------------------------


def ruby_ref(mode: str, path: Path, out_path: Path) -> dict:
    if not RUBY.exists():
        raise RuntimeError("找不到 Ruby：%s" % RUBY)
    if not RUBY_REF.exists():
        raise RuntimeError("找不到 ruby_ref.rb：%s" % RUBY_REF)
    env = dict(os.environ)
    env["RUBYOPT"] = "--disable-gems"
    cp = subprocess.run(
        [str(RUBY), str(RUBY_REF), "--mode", mode, "--out", str(out_path), str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=300,
    )
    if cp.returncode != 0:
        raise AssertionError(
            "ruby_ref.rb 失败（%s %s）\nstdout:\n%s\nstderr:\n%s"
            % (mode, path, cp.stdout, cp.stderr)
        )
    with open(out_path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 单元测试
# ---------------------------------------------------------------------------


def test_header_and_loads_all():
    assert loads(b"\x04\x08i\x06") == 1
    one = dump(1)
    two = dump(RubyString("x"))
    data = one + two
    assert loads_all(data) == [1, "x"]
    obj, offset = load_stream(data, 0)
    assert obj == 1 and offset == len(one)
    obj2, offset2 = load_stream(data, offset)
    assert obj2 == "x" and offset2 == len(data)


def test_bad_marshal_data():
    for bad in (b"", b"\x04", b"\x03\x08i\x06", b"\x04\x08", b"\x04\x08\x99"):
        try:
            loads(bad)
        except MarshalError:
            pass
        else:
            raise AssertionError("应该抛 MarshalError: %r" % (bad,))


def test_long_encoding():
    # 这些字节是 Ruby 3.3.6 Marshal.dump 的真实输出（去掉 04 08 头）。
    for value, body_hex in [
        (0, "6900"),
        (1, "6906"),
        (122, "697f"),
        (123, "69017b"),
        (255, "6901ff"),
        (256, "69020001"),
        (-1, "69fa"),
        (-2, "69f9"),
        (-123, "6980"),
        (-124, "69ff84"),
        # 下面几个的最高位没有置 1：按 signed=True 解会变成正数（如 -227 -> 29）
        (-227, "69ff1d"),
        (-129, "69ff7f"),
        (-255, "69ff01"),
        (-300, "69fed4fe"),
        (-999, "69fe19fc"),
        (-2**30, "69fc000000c0"),
    ]:
        got = loads(b"\x04\x08" + bytes.fromhex(body_hex))
        assert got == value, (value, got, body_hex)


def test_scalar_roundtrip():
    values = [
        None,
        True,
        False,
        0,
        1,
        122,
        123,
        124,
        255,
        256,
        -1,
        -123,
        -124,
        -999,
        -2**30,
        2**100,
        1.5,
        -0.25,
        "abc",
        "勇气勋章:BA5:D5",
        RubySymbol("sym"),
    ]
    for value in values:
        got = loads(dump(value))
        assert got == value, (value, got)


def test_float_nul_padding():
    # RGSS 存档里 0.34 的 payload 是 "0.34000000000000002\0\xf5\xc3"
    raw = b"\x04\x08f\x1b0.34000000000000002\x00\xf5\xc3"
    got = loads(raw)
    assert abs(got - 0.34) < 1e-15


def test_ivar_on_string():
    # Marshal.dump('abc')（Ruby 3.3，带 E=false 的 I 包装）
    got = loads(bytes.fromhex("0408492208616263063a064546"))
    assert isinstance(got, RubyString)
    assert got == "abc"
    assert got.encoding == "US-ASCII"
    assert not isinstance(got, RubyObject)


def test_uclass_string():
    # class MyStr < String; MyStr.new('abc')
    got = loads(bytes.fromhex("040849433a0a4d795374722208616263063a064554"))
    assert isinstance(got, RubyString)
    assert got == "abc"
    assert got.ruby_class == "MyStr"


def test_struct():
    # Pt = Struct.new(:x, :y); Pt.new(1, 2)
    got = loads(bytes.fromhex("0408533a075074073a067869063a06796907"))
    assert isinstance(got, RubyObject)
    assert got.ruby_class == "Pt"
    assert got.is_struct
    assert got.attrs == {"x": 1, "y": 2}


def test_class_and_module():
    cls = loads(bytes.fromhex("0408630b537472696e67"))
    assert isinstance(cls, RubyClass) and cls == "String"
    mod = loads(bytes.fromhex("04086d0f456e756d657261626c65"))
    assert isinstance(mod, RubyModule) and mod == "Enumerable"


def test_usrmarshal_and_data():
    # U :X 7
    u = loads(bytes.fromhex("0408553a0658690c"))
    assert isinstance(u, RubyObject)
    assert u.ruby_class == "X" and u.is_usrmarshal and u.marshal_value == 7
    # d :Y [1]
    d = loads(bytes.fromhex("0408643a06595b066906"))
    assert isinstance(d, RubyObject)
    assert d.ruby_class == "Y" and d.is_data and d.marshal_value == [1]


def test_unknown_userdef():
    # u :Xxx "abc"
    got = loads(bytes.fromhex("0408753a0858787808616263"))
    assert isinstance(got, RubyObject)
    assert got.ruby_class == "Xxx"
    assert got.raw_bytes == b"abc"


def test_table_color_tone_rect_roundtrip():
    table = Table(1, 2, 2, 1, [1, 2, 3, 4])
    got = loads(dump(table))
    assert isinstance(got, Table)
    assert (got.dim, got.xsize, got.ysize, got.zsize) == (1, 2, 2, 1)
    assert got.data == [1, 2, 3, 4]
    assert got[0, 0] == 1
    assert got[1, 0] == 2
    assert got[1, 1] == 4

    color = Color(1.5, 2.5, 3.5, 4.5)
    got = loads(dump(color))
    assert isinstance(got, Color)
    assert (got.r, got.g, got.b, got.a) == (1.5, 2.5, 3.5, 4.5)

    tone = Tone(1.0, 2.0, 3.0, 4.0)
    got = loads(dump(tone))
    assert isinstance(got, Tone)
    assert (got.r, got.g, got.b, got.gray) == (1.0, 2.0, 3.0, 4.0)

    rect = Rect(1, 2, 3, 4)
    got = loads(dump(rect))
    assert isinstance(got, Rect)
    assert (got.x, got.y, got.width, got.height) == (1, 2, 3, 4)


def test_shared_refs_and_cycles():
    shared = []
    data = dump([shared, shared])
    got = loads(data)
    assert got[0] is got[1]

    cyclic = []
    cyclic.append(cyclic)
    got = loads(dump(cyclic))
    assert got[0] is got

    h = RubyHash()
    h["a"] = shared
    h["b"] = shared
    got = loads(dump(h))
    assert got["a"] is got["b"]


def test_hash_default():
    h = RubyHash()
    h["a"] = 1
    h.default = 7
    got = loads(dump(h))
    assert got["a"] == 1
    assert got.default == 7


def test_bare_hash_does_not_consume_default_marker():
    # 回归：Ruby 里 `{`（TYPE_HASH）永远不带默认值，只有 `}`（TYPE_HASH_DEF）
    # 才在条目后跟一个默认值对象。旧实现会在读完 `{}` 后偷看下一个字节，
    # 若恰好是 `}` 就把它当自己的默认值后缀消费掉，导致合法的
    # ``[{}, Hash.new(0)]`` 被误读（抛 unsupported marshal type 0x00，
    # 或在长度字节碰巧是合法类型字节时静默产出错误对象）。
    #
    # 字节是 Ruby 3.3.6 的 Marshal.dump([{}, Hash.new(0)])，硬编码以便
    # 不依赖 ruby 存在：
    #   04 08 5b 07 7b 00 7d 00 69 00
    got = loads(bytes.fromhex("04085b077b007d006900"))
    assert isinstance(got, RubyArray) and len(got) == 2
    first, second = got
    assert isinstance(first, RubyHash) and list(first.items()) == []
    assert first.default is None
    assert isinstance(second, RubyHash) and list(second.items()) == []
    assert second.default == 0

    # norm 也要保留 default=0（0 在 Python 是 falsy，但确实有默认值）。
    normalized = norm(got)
    assert "__default__" not in normalized[0]
    assert normalized[1]["__default__"] == 0


def test_object_roundtrip():
    obj = RubyObject("RPG::Weapon", {"id": 42, "name": RubyString("勇气勋章"), "price": 17000})
    got = loads(dump(obj))
    assert isinstance(got, RubyObject)
    assert got.ruby_class == "RPG::Weapon"
    assert got.attrs["id"] == 42
    assert got.attrs["name"] == "勇气勋章"
    assert got.attrs["price"] == 17000


def test_real_file_has_shared_references():
    """CommonEvent.rxdata 里同一个对象会被 @ 多次引用，解码后 id() 应相同。"""
    path = DATA_DIR / "CommonEvent.rxdata"
    if not path.exists():
        print("SKIP: 找不到 %s" % path)
        return
    root = load(path)
    counts: dict[int, int] = {}
    seen: set[int] = set()
    stack = [root]
    while stack:
        obj = stack.pop()
        if not isinstance(obj, (RubyObject, RubyArray, RubyHash, RubyString)):
            continue
        oid = id(obj)
        counts[oid] = counts.get(oid, 0) + 1
        if oid in seen:
            continue
        seen.add(oid)
        if isinstance(obj, RubyObject):
            stack.extend(obj.attrs.values())
        elif isinstance(obj, RubyString):
            continue
        elif isinstance(obj, RubyArray):
            stack.extend(obj)
        else:
            stack.extend(obj.values())
    shared = sum(1 for c in counts.values() if c > 1)
    print("CommonEvent.rxdata: shared objects=%d, distinct=%d" % (shared, len(counts)))
    assert shared > 0


# ---------------------------------------------------------------------------
# Data/*.rxdata 全量读取
# ---------------------------------------------------------------------------


def test_all_data_rxdata_load():
    if not DATA_DIR.exists():
        print("SKIP: 找不到 Data 目录 %s" % DATA_DIR)
        return
    files = sorted(p for p in DATA_DIR.glob("*.rxdata"))
    ok = 0
    skipped: list[str] = []
    failures: list[tuple[str, str, str]] = []
    for path in files:
        if path.name.startswith("Challenge"):
            with open(path, "rb") as f:
                head = f.read(3)
            skipped.append("%s(%s)" % (path.name, head.hex()))
            continue
        try:
            load(path)
            ok += 1
        except Exception as exc:  # noqa: BLE001
            failures.append((path.name, type(exc).__name__, str(exc)))
    print(
        "Data/*.rxdata: ok=%d skipped=%d failed=%d"
        % (ok, len(skipped), len(failures))
    )
    if skipped:
        print("  skipped: %s" % ", ".join(skipped))
    for item in failures:
        print("  FAIL %s: %s: %s" % item)
    assert not failures


# ---------------------------------------------------------------------------
# 与 panel/out/database.json 逐字段比对
# ---------------------------------------------------------------------------


def test_database_json_matches():
    if not DB_PATH.exists() or not DATA_DIR.exists():
        print("SKIP: 缺少 database.json 或 Data 目录")
        return
    with open(DB_PATH, encoding="utf-8") as f:
        db = json.load(f)
    total_bad = 0
    for key, filename in DB_KEYS:
        arr = load(DATA_DIR / filename)
        rows = []
        for obj in arr:
            if obj is None:
                rows.append(None)
            else:
                rows.append({k: sanitize_database(v) for k, v in obj.attrs.items()})
        base = db[key]
        compared = skipped = mismatched = 0
        first: list[tuple[int, list]] = []
        assert len(rows) == len(base), "%s 条数不一致: %d vs %d" % (key, len(rows), len(base))
        for i, (row, expected) in enumerate(zip(rows, base)):
            if row is None and expected is None:
                skipped += 1
                continue
            if row is None or expected is None:
                mismatched += 1
                first.append((i, [("row", row, expected)]))
                continue
            d = diff(row, expected, "%s[%d]" % (key, i))
            if d:
                mismatched += 1
                if len(first) < 3:
                    first.append((i, d[:5]))
            else:
                compared += 1
        total_bad += mismatched
        print(
            "%s: compared=%d skipped=%d mismatched=%d total=%d"
            % (key, compared, skipped, mismatched, len(base))
        )
        for i, d in first:
            print("  row %d: %s" % (i, d))
    assert total_bad == 0, "database.json 有 %d 行不一致" % total_bad


# ---------------------------------------------------------------------------
# 与 Ruby 参考逐字段比对（Data）
# ---------------------------------------------------------------------------


def test_data_matches_ruby_reference():
    if not DATA_DIR.exists() or not RUBY.exists():
        print("SKIP: 缺少 Data 目录或 Ruby")
        return
    with tempfile.TemporaryDirectory(prefix="mota_ref_data_", dir=_TMP_ROOT) as tmp:
        for key, filename in DB_KEYS:
            ref = ruby_ref("data", DATA_DIR / filename, Path(tmp) / (key + ".json"))
            py = norm(load(DATA_DIR / filename))
            d = diff(py, ref["value"], key)
            print("%s: Ruby 参考差异=%d" % (key, len(d)))
            for item in d[:5]:
                print("  ", item)
            assert not d, "%s 与 Ruby 参考不一致（%d 处）" % (key, len(d))


# ---------------------------------------------------------------------------
# 存档读取 + Ruby 参考比对
# ---------------------------------------------------------------------------


def _save_summary(save: dict) -> dict:
    return {
        "chunk_classes": save["chunk_classes"],
        "section_classes": save["section_classes"],
        "map_id": save["map_id"],
        "player_pos": save["player_pos"],
        "gold": save["gold"],
        "actor": norm_attrs(save["actor"]) if save["actor"] is not None else None,
        "equips": norm(save["equips"]),
        "variables": norm(save["variables"]),
        "switches": norm(save["switches"]),
        "self_switches": norm(save["self_switches"]),
        "items": norm(save["items"]),
        "weapons": norm(save["weapons"]),
        "armors": norm(save["armors"]),
        "party_actor_ids": norm(save["party_actor_ids"]),
        "steps": save["steps"],
        "save_count": save["save_count"],
    }


def test_saves_match_ruby_reference():
    if not SAVE_DIR.exists() or not RUBY.exists():
        print("SKIP: 缺少 Save 目录或 Ruby")
        return
    with tempfile.TemporaryDirectory(prefix="mota_ref_save_", dir=_TMP_ROOT) as tmp:
        for filename in SAVE_CASES:
            path = SAVE_DIR / filename
            if not path.exists():
                print("SKIP: 找不到存档 %s" % path)
                continue
            ref = ruby_ref("save", path, Path(tmp) / (filename + ".json"))
            save = read_save(path)

            # 必需字段至少这几个要能读出来
            for key in ("map_id", "actor", "equips", "variables", "switches"):
                assert save[key] is not None, "%s 的 %s 是 None" % (filename, key)

            # 外层 chunk 偏移 / 大小 / 类名也必须和 Ruby 的 io.pos 一致
            py_chunks = [
                {
                    "index": c["index"],
                    "offset": c["offset"],
                    "size": c["size"],
                    "ruby_class": c["ruby_class"],
                }
                for c in dump_all_chunks(path)
            ]
            ref_chunks = [
                {
                    "index": c["index"],
                    "offset": c["offset"],
                    "size": c["size"],
                    "ruby_class": c["ruby_class"],
                }
                for c in ref["chunks"]
            ]
            assert py_chunks == ref_chunks, "%s chunk 边界不一致: %r != %r" % (
                filename,
                py_chunks,
                ref_chunks,
            )

            py = _save_summary(save)
            expected = {k: ref[k] for k in py}
            d = diff(py, expected, filename)
            print(
                "%s: map_id=%s pos=%s gold=%s actor=%s equips=%s vars=%d switches=%d 差异=%d"
                % (
                    filename,
                    save["map_id"],
                    save["player_pos"],
                    save["gold"],
                    (save["actor"] or {}).get("name"),
                    save["equips"],
                    len(save["variables"] or []),
                    len(save["switches"] or []),
                    len(d),
                )
            )
            for item in d[:5]:
                print("  ", item)
            assert not d, "%s 与 Ruby 参考不一致（%d 处）" % (filename, len(d))


# ---------------------------------------------------------------------------
# 直接运行入口（pytest 未安装时）
# ---------------------------------------------------------------------------


def main() -> int:
    tests = [
        test_header_and_loads_all,
        test_bad_marshal_data,
        test_long_encoding,
        test_scalar_roundtrip,
        test_float_nul_padding,
        test_ivar_on_string,
        test_uclass_string,
        test_struct,
        test_class_and_module,
        test_usrmarshal_and_data,
        test_unknown_userdef,
        test_table_color_tone_rect_roundtrip,
        test_shared_refs_and_cycles,
        test_hash_default,
        test_bare_hash_does_not_consume_default_marker,
        test_object_roundtrip,
        test_real_file_has_shared_references,
        test_all_data_rxdata_load,
        test_database_json_matches,
        test_data_matches_ruby_reference,
        test_saves_match_ruby_reference,
    ]
    failures = 0
    for test in tests:
        print("\n--- %s ---" % test.__name__)
        try:
            test()
        except Exception:
            failures += 1
            traceback.print_exc()
        else:
            print("PASS %s" % test.__name__)
    print("\n===== %d passed, %d failed =====" % (len(tests) - failures, failures))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
