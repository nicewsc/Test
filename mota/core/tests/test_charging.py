#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""充能点数机制（``$game_variables[181]``）的测试。

跑法（不依赖 pytest）：

    python mota/core/tests/test_charging.py

装了 pytest 也可以 ``python -m pytest mota/core/tests/test_charging.py -q``。

覆盖：

1. 读表：两份仓库内 fixture（``fixtures/world_148.bin`` 快照、
   ``fixtures/autosave3_easy.rxdata`` 存档）的 181 表与 Ruby 侧参考一致。
   gold 值来自便携 Ruby（照 ``battle_ref.rb`` 的 stub Marshal 加载方式，
   读 ``$game_variables[181]``），本文件内嵌了同一段 Ruby 脚本，
   ``test_ruby_reference_live`` 会在运行时重新做一次实时比对。
2. 派生效果：魔法芒果 185 → ``hprecover += 点数*5``（★主角面板属性 527-530），
   含 nil 兜底副作用；以及吸血鬼獠牙 / 散魂剑 / 纷争面纱。
3. 战斗结算：case 100 消耗 / 105 精神力 / 101 击杀积累（战斗结算 425-461）。
4. 技能门槛：怪物技能 95（怪物技能 704-716，@fairycost）、
   主角技能 468/829/1099/1185/1829。
5. 合成初始化：充能武器描述累加（★物品合成 1211-1227）。
6. 战斗初始化：先手判定 + 神镜盾/黑皇杖/猎鹰战刃开场消耗（★战斗属性初始化 1121-1166）。

重测试（要跑 battle_ref.rb 两遍游戏脚本 eval，约 1-2 分钟）默认跳过，
设 ``MOTA_CHARGING_HEAVY=1`` 开启：生成 185=7 的快照变体，验证
hprecover 差值 == 7*5*1.2 = 42（1.2 来自本档 actor 装备 147 恐鳖之戒1
的 smhf 乘区，实测 gold：hprecover 63.6 -> 105.6）。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))          # mota/core/tests
CORE = os.path.dirname(HERE)                               # mota/core
ROOT = os.path.dirname(os.path.dirname(CORE))              # 仓库根（mota 的上一级）
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from mota.core.marshal_reader import (  # noqa: E402
    RubyArray,
    RubyObject,
    RubyString,
    dump,
    load,
)
from mota.core.state import State  # noqa: E402

from mota.core.charging import (  # noqa: E402
    FAIRY_ALT,
    FAIRY_CAP_ALT,
    FAIRY_CAP_ORIGINAL,
    FAIRY_ORIGINAL,
    MANGO,
    MIRROR_SHIELD,
    WIZARD_BLADE,
    ChargingState,
    apply_battle_result,
)

GAME_DIR = os.environ.get("MOTA_GAME_DIR", r"C:\Users\wsc\Desktop\MagicTower")
WORLD_FIXTURE = os.path.join(HERE, "fixtures", "world_148.bin")
SAVE_FIXTURE = os.path.join(HERE, "fixtures", "autosave3_easy.rxdata")
RUBY = os.environ.get(
    "MOTA_RUBY",
    os.path.join(
        ROOT, "mota", "_tools", "ruby", "rubyinstaller-3.3.6-1-x64", "bin", "ruby.exe"
    ),
)
BATTLE_REF = os.path.join(HERE, "battle_ref.rb")

# ---------------------------------------------------------------------------
# Ruby 侧参考（第 1 步验证用的极小脚本，照 battle_ref.rb 的 stub Marshal 加载）
# ---------------------------------------------------------------------------

CHARGE_REF_RB = r'''#!/usr/bin/env ruby
# encoding: utf-8
# 读 $game_variables[181]（充能表），按 battle_ref.rb 的 stub Marshal 方式加载。
# 输出：VAR181 kind=<类名> len=<长度> / VAR181 entries=<id>=<值>,...
require 'zlib'
require 'stringio'

def define_stub(name)
  parts = name.split('::')
  mod = Object
  parts[0...-1].each do |pname|
    mod = mod.const_defined?(pname, false) ? mod.const_get(pname, false) : mod.const_set(pname, Module.new)
  end
  return if mod.const_defined?(parts[-1], false)
  mod.const_set(parts[-1], Class.new do
    def self._load(_s); allocate; end
    def marshal_load(_h); end
    def method_missing(*_a); nil; end
    def respond_to_missing?(*_a); true; end
  end)
end

def stub_load(raw, tag = 'marshal')
  tries = 0
  begin
    Marshal.load(raw)
  rescue ArgumentError => e
    raise unless e.message =~ /undefined class\/module (.+)/
    define_stub(Regexp.last_match(1).strip)
    tries += 1
    retry if tries < 500
    raise
  end
end

def inflate_section(packed)
  return nil if packed.nil?
  stub_load(Zlib::Inflate.inflate(packed), 'save')
end

# 外层 5 段是流式拼接（无长度前缀），遇到未定义类只能整段重来。
def stub_load_save(raw)
  tries = 0
  begin
    io = StringIO.new(raw)
    outer = []
    5.times { outer << Marshal.load(io) }
    outer
  rescue ArgumentError => e
    raise unless e.message =~ /undefined class\/module (.+)/
    define_stub(Regexp.last_match(1).strip)
    tries += 1
    retry if tries < 500
    raise
  end
end

def print_181(vars_obj)
  data = vars_obj.respond_to?(:instance_variable_get) ? vars_obj.instance_variable_get(:@data) : nil
  if data.nil? || data[181].nil?
    puts 'VAR181 <none>'
    return
  end
  table = data[181]
  kind = table.is_a?(Array) ? 'Array' : table.class.name
  pairs = []
  if table.is_a?(Array)
    table.each_with_index { |v, i| pairs << "#{i}=#{v.inspect}" unless v.nil? }
  elsif table.is_a?(Hash)
    table.each { |k, v| pairs << "#{k.inspect}=#{v.inspect}" }
  else
    pairs << "class=#{table.class.name}"
  end
  puts "VAR181 kind=#{kind} len=#{table.respond_to?(:size) ? table.size : '?'}"
  puts "VAR181 entries=#{pairs.join(',')}"
end

mode = ARGV[0]
path = ARGV[1]
if mode == '--world'
  print_181(stub_load(File.binread(path), 'world')[:vars])
elsif mode == '--save'
  raw = Zlib::GzipReader.open(path) { |gz| gz.read }
  outer = stub_load_save(raw)
  raise 'save format: section 5 not array' unless outer[4].is_a?(Array)
  print_181(inflate_section(outer[4][1])) # Game_Variables
else
  warn 'usage: ruby charge_ref.rb --world|--save <path>'
  exit 2
end
'''

# 实测 gold（2026-12-08 便携 Ruby 3.3.6 跑 CHARGE_REF_RB 的输出）：
#   world_148.bin : VAR181 kind=Array len=186 entries=15=17,16=0,42=0,140=0,185=0
#   autosave3_easy: VAR181 kind=Array len=186 entries=15=0,16=0,42=0,123=0,140=0,185=0
GOLD_WORLD = {15: 17, 16: 0, 42: 0, 140: 0, 185: 0}
GOLD_SAVE = {15: 0, 16: 0, 42: 0, 123: 0, 140: 0, 185: 0}


def run_ruby_ref(mode: str, path: str) -> str:
    """跑内嵌 Ruby 参考脚本，返回 VAR181 输出行。"""
    tmp_dir = os.path.join(ROOT, ".tmp")
    os.makedirs(tmp_dir, exist_ok=True)
    script = os.path.join(tmp_dir, "charging_ref_%d.rb" % os.getpid())
    with open(script, "w", encoding="utf-8") as f:
        f.write(CHARGE_REF_RB)
    env = dict(os.environ)
    env["RUBYOPT"] = "--disable-gems"
    cp = subprocess.run(
        [RUBY, script, mode, path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=120,
    )
    if cp.returncode != 0:
        raise AssertionError("charge_ref.rb 失败：\n%s\n%s" % (cp.stdout, cp.stderr))
    for line in cp.stdout.splitlines():
        if line.startswith("VAR181 entries="):
            return line[len("VAR181 entries="):].strip()
    raise AssertionError("Ruby 输出里没有 VAR181 entries=：%r" % (cp.stdout,))


def parse_ruby_entries(text: str) -> dict:
    """把 `15=17,16=0,...` 解析成 {15: 17, ...}。"""
    out = {}
    if not text:
        return out
    for pair in text.split(","):
        key, _, value = pair.partition("=")
        out[int(key)] = json.loads(value) if value in ("null", "true", "false") else int(value)
    return out


# ---------------------------------------------------------------------------
# 合成测试用 State
# ---------------------------------------------------------------------------


def make_state(var181=None, switch180=False, var371=None, equips=(),
               map_name=None, weapons=None):
    """手工搭一个最小 State（不读游戏目录，纯单测用）。"""
    st = State()
    data = [None] * 400
    if var181 is not None:
        data[181] = var181
    data[371] = var371
    st.variables = RubyObject("Game_Variables", {"data": RubyArray(data)})
    sw = [False] * 400
    sw[180] = bool(switch180)
    st.switches = RubyObject("Game_Switches", {"data": RubyArray(sw)})
    actor = RubyObject("Game_Actor", {"equip_id": RubyArray(list(equips))})
    st.actors = RubyObject("Game_Actors", {"data": RubyArray([None, actor])})
    if map_name is not None:
        infos = [None] * 300
        infos[148] = RubyObject("RPG::MapInfo", {"name": RubyString(map_name)})
        st.data = {"mapinfos": infos}
    else:
        st.data = {"mapinfos": None}
    st.map_id = 148
    if weapons is not None:
        st.data["weapons"] = weapons
    return st


def weapon(desc):
    return RubyObject("RPG::Weapon", {"description": RubyString(desc)})


# ---------------------------------------------------------------------------
# 测试本体
# ---------------------------------------------------------------------------


class TestReadFixtures(unittest.TestCase):
    """第 1 步验收：从两份输入读 181 表，与 Ruby 参考一致。"""

    @unittest.skipUnless(
        os.path.isdir(GAME_DIR) and os.path.exists(WORLD_FIXTURE),
        "需要游戏目录（Data/*.rxdata）与 fixture",
    )
    def test_world_fixture_table(self):
        st = State.from_world(WORLD_FIXTURE)
        c = ChargingState(st)
        self.assertEqual(c.table(), GOLD_WORLD)
        # 语义抽查
        self.assertEqual(c.points(185), 0)
        self.assertEqual(c.raw(999), None)          # 越界读 = nil
        self.assertEqual(c.points(999), 0)
        self.assertFalse(c.is_active(42))           # 42 值是 0，不是 -1
        self.assertEqual(st.var(181).ruby_class, "Array")  # 本档是稀疏数组

    @unittest.skipUnless(
        os.path.isdir(GAME_DIR) and os.path.exists(SAVE_FIXTURE),
        "需要游戏目录（Data/*.rxdata）与 fixture",
    )
    def test_save_fixture_table(self):
        st = State.from_save(SAVE_FIXTURE)
        c = ChargingState(st)
        self.assertEqual(c.table(), GOLD_SAVE)
        self.assertFalse(c.is_active(42))

    def test_ruby_reference_live(self):
        """运行时用内嵌 Ruby 脚本重读两份 fixture，与 Python 侧比对。"""
        if not os.path.isfile(RUBY):
            self.skipTest("找不到便携 Ruby：%s" % RUBY)
        if not os.path.exists(WORLD_FIXTURE) or not os.path.exists(SAVE_FIXTURE):
            self.skipTest("fixture 缺失")
        self.assertEqual(parse_ruby_entries(run_ruby_ref("--world", WORLD_FIXTURE)),
                         GOLD_WORLD)
        self.assertEqual(parse_ruby_entries(run_ruby_ref("--save", SAVE_FIXTURE)),
                         GOLD_SAVE)


class TestTableSemantics(unittest.TestCase):
    """值语义：-1 开启 / >0 点数 / nil 无记录 / 数组自动扩容。"""

    def setUp(self):
        arr = RubyArray([None] * 5)
        arr[1] = -1
        arr[2] = 37
        self.state = make_state(var181=arr)
        self.c = ChargingState(self.state)

    def test_active_vs_points(self):
        self.assertTrue(self.c.is_active(1))
        self.assertFalse(self.c.is_active(2))
        self.assertFalse(self.c.is_active(3))  # nil 记录
        self.assertEqual(self.c.points(1), -1)  # 原样返回，调用方用 is_active 区分
        self.assertEqual(self.c.points(2), 37)
        self.assertEqual(self.c.points(3), 0)
        self.assertEqual(self.c.points(99), 0)  # 越界 = nil
        self.assertEqual(self.c.raw(99), None)

    def test_table_view(self):
        self.assertEqual(self.c.table(), {1: -1, 2: 37})

    def test_set_raw_extends_array(self):
        self.assertTrue(self.c.set_raw(9, 5))
        self.assertEqual(self.state.var(181)[9], 5)
        self.assertEqual(self.state.var(181)[8], None)  # Ruby 扩容语义：nil 填充
        self.assertEqual(self.c.points(9), 5)

    def test_missing_table_read(self):
        st = make_state(var181=None)
        c = ChargingState(st)
        self.assertEqual(c.table(), {})
        self.assertEqual(c.points(169), 0)
        self.assertFalse(c.is_active(42))

    def test_scalar_zero_table_read(self):
        # 面板 527 行的守卫场景：$game_variables[181] 可能是标量 0
        st = make_state(var181=0)
        c = ChargingState(st)
        self.assertEqual(c.points(MANGO), 0)
        self.assertFalse(c.is_active(42))

    def test_missing_table_write_creates_array(self):
        st = make_state(var181=None)
        c = ChargingState(st)
        self.assertTrue(c.set_raw(FAIRY_ORIGINAL, 10))
        self.assertEqual(st.var(181)[FAIRY_ORIGINAL], 10)

    def test_scalar_zero_table_write_creates_array(self):
        st = make_state(var181=0)
        c = ChargingState(st)
        self.assertTrue(c.set_raw(FAIRY_ORIGINAL, 10))
        self.assertEqual(st.var(181)[FAIRY_ORIGINAL], 10)


class TestRefreshEffects(unittest.TestCase):
    """第 2 步验收：★主角面板属性.rb:527-530 芒果 -> hprecover。"""

    def test_mango_bonus(self):
        arr = RubyArray([None] * 200)
        arr[MANGO] = 7
        c = ChargingState(make_state(var181=arr))
        effects = c.refresh_effects()
        self.assertEqual(effects["mango_points"], 7)
        self.assertEqual(effects["hprecover_bonus"], 35)  # 7 * 5
        self.assertEqual(effects["table_exists"], True)

    def test_mango_nil_gets_initialized(self):
        # 面板 527-528：181 存在且 [185]==nil 时先置 0（写回副作用）
        arr = RubyArray([None] * 200)
        c = ChargingState(make_state(var181=arr))
        effects = c.refresh_effects()
        self.assertEqual(effects["mango_points"], 0)
        self.assertEqual(effects["hprecover_bonus"], 0)
        self.assertEqual(arr[MANGO], 0)  # 副作用写回了底层数组

    def test_mango_scalar_zero_table(self):
        # 181 是标量 0 时整段跳过（面板 527 行守卫），不新建表
        st = make_state(var181=0)
        c = ChargingState(st)
        effects = c.refresh_effects()
        self.assertEqual(effects, {"mango_points": 0, "hprecover_bonus": 0,
                                   "table_exists": False})
        self.assertEqual(st.var(181), 0)  # 没有被写坏

    def test_vampire_bonus(self):
        # 面板 990：181[161].to_f/100（吸血鬼獠牙）
        arr = RubyArray([None] * 200)
        c = ChargingState(make_state(var181=arr))
        self.assertEqual(c.vampire_bonus(), 0.0)  # nil.to_f == 0（Ruby 1.8 语义）
        arr[161] = 35
        self.assertAlmostEqual(c.vampire_bonus(), 0.35)

    def test_sanhun_str_bonus(self):
        # 面板 1636-1640：散魂剑 120，nil 先置 0；level>32 用 100000 否则 40000
        arr = RubyArray([None] * 200)
        c = ChargingState(make_state(var181=arr))
        self.assertEqual(c.sanhun_str_bonus(30), 0)
        self.assertEqual(arr[120], 0)  # nil 兜底副作用
        arr[120] = 3
        self.assertEqual(c.sanhun_str_bonus(30), 120000)   # 40000 * 3
        self.assertEqual(c.sanhun_str_bonus(33), 300000)   # 100000 * 3

    def test_veil_str_bonus(self):
        # 面板 1616：181[172]==-1 时 base_str += 0.333*magicpower
        arr = RubyArray([None] * 200)
        c = ChargingState(make_state(var181=arr))
        self.assertEqual(c.veil_str_bonus(9000), 0.0)
        arr[172] = -1
        self.assertAlmostEqual(c.veil_str_bonus(9000), 0.333 * 9000)


class TestBattleSettlement(unittest.TestCase):
    """第 3 步验收：59685100_战斗结算.rb:425-461。"""

    def setUp(self):
        self.arr = RubyArray([None] * 200)
        self.arr[FAIRY_ORIGINAL] = 100
        self.arr[FAIRY_ALT] = 50
        self.arr[WIZARD_BLADE] = 60
        self.arr[MIRROR_SHIELD] = 40

    def test_case100_spend(self):
        c = ChargingState(make_state(var181=self.arr))
        result = c.battle_cost(30)
        self.assertEqual(result, {"id": FAIRY_ORIGINAL, "delta": -30,
                                  "points": 70, "note": ""})
        self.assertEqual(self.arr[FAIRY_ORIGINAL], 70)
        self.assertEqual(self.arr[FAIRY_ALT], 50)  # 开关 180 关，55 不动

    def test_case100_clamps_at_zero(self):
        self.arr[FAIRY_ORIGINAL] = 10
        c = ChargingState(make_state(var181=self.arr))
        result = c.battle_cost(35)
        self.assertEqual(result["delta"], -10)
        self.assertEqual(result["points"], 0)
        self.assertEqual(self.arr[FAIRY_ORIGINAL], 0)

    def test_case100_switch180_uses_55(self):
        c = ChargingState(make_state(var181=self.arr, switch180=True))
        result = c.battle_cost(20)
        self.assertEqual(result["id"], FAIRY_ALT)
        self.assertEqual(self.arr[FAIRY_ALT], 30)
        self.assertEqual(self.arr[FAIRY_ORIGINAL], 100)  # 169 不动

    def test_case100_missing_record(self):
        arr = RubyArray([None] * 200)  # 169/55 都没有记录
        c = ChargingState(make_state(var181=arr))
        result = c.battle_cost(35)
        self.assertEqual(result["delta"], 0)
        self.assertIn("无记录", result["note"])
        self.assertEqual(arr[FAIRY_ORIGINAL], None)  # 没被写坏

    def test_case105_cost_requires_equips(self):
        # 只装了 67（巫师之刃），没装 186 → 只扣 67（战斗结算 435-442）
        c = ChargingState(make_state(var181=self.arr, equips=(67,)))
        out = c.spirit_cost(25)
        self.assertEqual(out[WIZARD_BLADE], -25)
        self.assertIsNone(out[MIRROR_SHIELD])
        self.assertEqual(self.arr[WIZARD_BLADE], 35)
        self.assertEqual(self.arr[MIRROR_SHIELD], 40)

    def test_case105_cost_clamps_independently(self):
        self.arr[WIZARD_BLADE] = 10
        c = ChargingState(make_state(var181=self.arr, equips=(67, 186)))
        out = c.spirit_cost(25)
        self.assertEqual(out[WIZARD_BLADE], -10)   # 钳到 0
        self.assertEqual(out[MIRROR_SHIELD], -25)  # 各自独立扣
        self.assertEqual(self.arr[WIZARD_BLADE], 0)
        self.assertEqual(self.arr[MIRROR_SHIELD], 15)

    def test_case105_gain_base_caps(self):
        # 战斗结算 448-449：基础上限 67->100 / 186->50
        self.arr[WIZARD_BLADE] = 99
        self.arr[MIRROR_SHIELD] = 49
        c = ChargingState(make_state(var181=self.arr, equips=(67, 186)))
        out = c.spirit_gain(3)
        self.assertEqual(out[WIZARD_BLADE], 1)   # 99 -> 100 封顶
        self.assertEqual(out[MIRROR_SHIELD], 1)  # 49 -> 50 封顶

    def test_case105_gain_dominion_caps(self):
        # 战斗结算 445-446：支配领悟（var371==4）上限 67->125 / 186->63
        self.arr[WIZARD_BLADE] = 99
        self.arr[MIRROR_SHIELD] = 49
        c = ChargingState(make_state(var181=self.arr, equips=(67, 186), var371=4))
        out = c.spirit_gain(5)
        self.assertEqual(out[WIZARD_BLADE], 5)   # 99 -> 104（上限 125 没到）
        self.assertEqual(out[MIRROR_SHIELD], 5)  # 49 -> 54（上限 63 没到）

    def test_case101_gain_and_caps(self):
        # 战斗结算 452-461：+1/次，nil 先置 0，上限 500
        arr = RubyArray([None] * 200)
        c = ChargingState(make_state(var181=arr))
        result = c.on_kill(3)
        self.assertEqual(result, {"id": FAIRY_ORIGINAL, "points": 3,
                                  "gained": 3, "skipped": None})
        self.assertEqual(arr[FAIRY_ORIGINAL], 3)
        arr[FAIRY_ORIGINAL] = 499
        result = c.on_kill(5)
        self.assertEqual(result["gained"], 1)    # 499 -> 500 封顶
        self.assertEqual(arr[FAIRY_ORIGINAL], 500)

    def test_case101_switch180_uses_55(self):
        # 55 分支：459 行原版 bug（少写 $），Python 按意图复刻 nil 兜底
        arr = RubyArray([None] * 200)
        c = ChargingState(make_state(var181=arr, switch180=True))
        result = c.on_kill(2)
        self.assertEqual(result["id"], FAIRY_ALT)
        self.assertEqual(result["points"], 2)
        self.assertEqual(arr[FAIRY_ALT], 2)
        self.assertEqual(arr[FAIRY_ORIGINAL], None)

    def test_case101_map_guard(self):
        # 战斗结算 453：地图名以绝望之塔开头 → 跳过
        arr = RubyArray([None] * 200)
        arr[FAIRY_ORIGINAL] = 10
        c = ChargingState(make_state(var181=arr, map_name="绝望之塔60F"))
        result = c.on_kill(3)
        self.assertEqual(result["skipped"], "地图名以绝望之塔开头")
        self.assertEqual(result["gained"], 0)
        self.assertEqual(arr[FAIRY_ORIGINAL], 10)
        # 名字不同就正常积累
        c2 = ChargingState(make_state(var181=arr, map_name="绝望回廊"))
        result = c2.on_kill(1)
        self.assertIsNone(result["skipped"])
        self.assertEqual(arr[FAIRY_ORIGINAL], 11)

    def test_case101_ember_guard(self):
        # 战斗结算 454：战斗结果含 [1]（余烬）→ 跳过
        arr = RubyArray([None] * 200)
        arr[FAIRY_ORIGINAL] = 10
        c = ChargingState(make_state(var181=arr))
        result = c.on_kill(3, ember_in_result=True)
        self.assertEqual(result["skipped"], "余烬（战斗结果含 [1]）")
        self.assertEqual(arr[FAIRY_ORIGINAL], 10)

    def test_apply_battle_result(self):
        # 任务接口：apply_battle_result(c, killed, spent) -> (点数变化, 说明)
        arr = RubyArray([None] * 200)
        arr[FAIRY_ORIGINAL] = 100
        c = ChargingState(make_state(var181=arr))
        delta, note = apply_battle_result(c, killed=3, spent=30)
        self.assertEqual(delta, {FAIRY_ORIGINAL: -27})  # -30 + 3
        self.assertEqual(arr[FAIRY_ORIGINAL], 73)
        self.assertIn("case 100", note)
        self.assertIn("case 101", note)

    def test_apply_battle_result_ember(self):
        arr = RubyArray([None] * 200)
        arr[FAIRY_ORIGINAL] = 100
        c = ChargingState(make_state(var181=arr))
        delta, note = apply_battle_result(c, killed=3, spent=30, ember_in_result=True)
        self.assertEqual(delta, {FAIRY_ORIGINAL: -30})
        self.assertIn("跳过", note)

    def test_apply_battle_result_fresh_table(self):
        arr = RubyArray([None] * 200)
        c = ChargingState(make_state(var181=arr))
        delta, note = apply_battle_result(c, killed=2, spent=10)
        # 169 无记录：case 100 不扣（原版会抛 NoMethodError，见模块注释），
        # case 101 的 nil 兜底照常积累
        self.assertEqual(delta, {FAIRY_ORIGINAL: 2})
        self.assertIn("无记录", note)


class TestSkillGates(unittest.TestCase):
    """第 4 步（可选）：65115778_怪物技能.rb:704-716 / 75381327_主角技能.rb。"""

    def setUp(self):
        self.arr = RubyArray([None] * 200)
        self.arr[FAIRY_ORIGINAL] = 100

    def test_monster_gate_95(self):
        c = ChargingState(make_state(var181=self.arr))
        self.assertFalse(c.monster_fairy_insufficient(30))       # 100 够
        self.assertFalse(c.monster_fairy_insufficient(100))      # 恰好够
        self.assertTrue(c.monster_fairy_insufficient(101))       # 差 1 点
        self.assertTrue(c.monster_fairy_insufficient(30, fairycost=80))  # 扣掉本回合已耗
        # 开关 180 切到 55
        c2 = ChargingState(make_state(var181=self.arr, switch180=True))
        self.assertTrue(c2.monster_fairy_insufficient(1))        # 55 无记录 → 不够

    def test_player_gate_and_semantics(self):
        c = ChargingState(make_state(var181=self.arr))
        # 468-469 的 AND 语义：两把仙灵都不够才拦；只装 169 时 55 恒 nil
        self.assertFalse(c.player_fairy_insufficient(35))         # 169=100 够 35
        self.assertFalse(c.player_fairy_insufficient(100))
        self.assertTrue(c.player_fairy_insufficient(101))         # 两把都不够
        self.assertTrue(c.player_fairy_insufficient(35, fairycost=70))  # 100-70=30 < 35
        # 装了 55（169 无记录）时靠 55 过门
        arr2 = RubyArray([None] * 200)
        arr2[FAIRY_ALT] = 40
        c2 = ChargingState(make_state(var181=arr2))
        self.assertFalse(c2.player_fairy_insufficient(35))
        self.assertTrue(c2.player_fairy_insufficient(41))

    def test_player_gate_thresholds_from_script(self):
        # 主角技能 468/1099/1185/1829 的门槛常量表（35/30/20/80）
        from mota.core.charging import PLAYER_FAIRY_GATES
        self.assertEqual(
            sorted(PLAYER_FAIRY_GATES.values()), [20, 30, 35, 80]
        )

    def test_mirror_gate_829(self):
        # 主角技能 829：181[186]<20 且 181[67]<20 → 不能施放
        self.arr[WIZARD_BLADE] = 20
        self.arr[MIRROR_SHIELD] = 19
        c = ChargingState(make_state(var181=self.arr))
        self.assertFalse(c.mirror_gate_insufficient())  # 67 恰好 20
        self.arr[WIZARD_BLADE] = 19
        self.assertTrue(c.mirror_gate_insufficient())   # 两把都 < 20
        self.arr[MIRROR_SHIELD] = 20
        self.assertFalse(c.mirror_gate_insufficient())


class TestCraftWeapon(unittest.TestCase):
    """59503850_★物品合成.rb:1211-1227：充能武器合成累加。"""

    def _weapons(self, *descs):
        return [None] + [weapon(d) for d in descs]  # id 从 1 起，0 位留 nil

    def test_craft_initial_and_accumulate(self):
        st = make_state(var181=RubyArray([None] * 200),
                        weapons=self._weapons("充能100"))
        c = ChargingState(st)
        self.assertEqual(c.craft_weapon(1), 100)   # 没有记录 → 写入
        self.assertEqual(c.craft_weapon(1), 200)   # 已有记录 → 累加（再合成 +100）
        self.assertEqual(st.var(181)[1], 200)

    def test_craft_zero_value_still_records(self):
        # 描述 "充能0"：size>6 成立，to_i=0 → 写入 0（原版同样会写）
        st = make_state(var181=RubyArray([None] * 200),
                        weapons=self._weapons("充能0"))
        c = ChargingState(st)
        self.assertEqual(c.craft_weapon(1), 0)
        self.assertEqual(st.var(181)[1], 0)

    def test_craft_non_charge_description(self):
        st = make_state(var181=RubyArray([None] * 200),
                        weapons=self._weapons("勇者之剑", "充能"))
        c = ChargingState(st)
        self.assertIsNone(c.craft_weapon(1))       # 前缀不对
        self.assertIsNone(c.craft_weapon(2))       # 只有前缀（size==6，不 >6）
        self.assertEqual(c.table(), {})            # 表完全没被写入


class TestBattleInit(unittest.TestCase):
    """96098059_★战斗属性初始化.rb:1118-1166。"""

    def setUp(self):
        self.arr = RubyArray([None] * 300)
        self.arr[FAIRY_ORIGINAL] = 100
        self.arr[WIZARD_BLADE] = 25
        self.arr[MIRROR_SHIELD] = 30

    def test_first_strike_active_equips(self):
        c = ChargingState(make_state(var181=self.arr, equips=(42, 222)))
        self.arr[222] = -1
        self.assertTrue(c.has_first_strike((222,)))       # 先锋盾开启
        self.arr[222] = 0
        self.assertFalse(c.has_first_strike((222,)))      # 没开启
        self.assertTrue(c.has_first_strike((170,)))       # 自动先手无需记录

    def test_init_events_mirror_shield(self):
        # 1131-1137：神镜盾开启且 186/67 >=20 → [105,20]
        self.arr[233] = -1
        c = ChargingState(make_state(var181=self.arr, equips=(233,)))
        events = c.battle_init_charge_events((233,))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], 105)
        self.assertEqual(events[0]["value"], 20)
        # 点数不够 → 不触发
        self.arr[WIZARD_BLADE] = 19
        self.arr[MIRROR_SHIELD] = 19
        self.assertEqual(c.battle_init_charge_events((233,)), [])
        # 神镜盾没开启 → 不触发
        self.arr[233] = 0
        self.assertEqual(c.battle_init_charge_events((233,)), [])

    def test_init_events_hades_and_falcon(self):
        # 1141-1164：黑皇杖 74 / 猎鹰战刃 156 开启且仙灵 >=66 → 各 push [100,66]
        self.arr[74] = -1
        self.arr[156] = -1
        c = ChargingState(make_state(var181=self.arr, equips=(74, 156)))
        events = c.battle_init_charge_events((74, 156))
        self.assertEqual([(e["type"], e["value"], e["source"]) for e in events],
                         [(100, 66, 74), (100, 66, 156)])
        self.assertEqual(sum(e["fairycost"] for e in events), 132)  # @fairycost 累计
        # 仙灵点数 < 66 → 都不触发
        self.arr[FAIRY_ORIGINAL] = 65
        self.assertEqual(c.battle_init_charge_events((74, 156)), [])
        # 开关 180 后看 55（>=66 且非 nil）
        arr2 = RubyArray([None] * 300)
        arr2[FAIRY_ALT] = 66
        arr2[74] = -1
        c2 = ChargingState(make_state(var181=arr2, equips=(74,), switch180=True))
        self.assertEqual(len(c2.battle_init_charge_events((74,))), 1)


class TestFairyHelpers(unittest.TestCase):
    """fairy_id / fairy_cap / summary 的辅助行为。"""

    def test_fairy_id_and_cap(self):
        c = ChargingState(make_state())
        self.assertEqual(c.fairy_id(), FAIRY_ORIGINAL)
        self.assertEqual(c.fairy_cap(), FAIRY_CAP_ORIGINAL)
        c2 = ChargingState(make_state(switch180=True))
        self.assertEqual(c2.fairy_id(), FAIRY_ALT)
        self.assertEqual(c2.fairy_cap(), FAIRY_CAP_ALT)

    def test_summary(self):
        arr = RubyArray([None] * 200)
        arr[42] = -1
        arr[FAIRY_ORIGINAL] = 100
        arr[MANGO] = 4
        c = ChargingState(make_state(var181=arr, equips=(42,)))
        s = c.summary()
        self.assertEqual(s["actives"], {42: "勇气勋章"})
        self.assertEqual(s["mango_points"], 4)
        self.assertEqual(s["fairy_points"], {FAIRY_ORIGINAL: 100, FAIRY_ALT: 0})


class TestRubyHeavyBattleRef(unittest.TestCase):
    """端到端：battle_ref.rb --actor-attrs 验证芒果 -> hprecover（默认跳过）。

    设 MOTA_CHARGING_HEAVY=1 运行。实测 gold（2026-12-08）：
        world 185=0 -> hprecover 63.6；185=7 -> hprecover 105.6；差 42 = 7*5*1.2
        （1.2 = 本档 actor 装备 147 恐鳖之戒1 的 smhf 乘区，面板 575-576/586 行）
    """

    GOLD_HPRECOVER = {0: 63.599999999999994, 7: 105.6}

    @unittest.skipUnless(os.environ.get("MOTA_CHARGING_HEAVY"), "设 MOTA_CHARGING_HEAVY=1 开启")
    def test_mango_delta_via_battle_ref(self):
        if not os.path.isfile(RUBY) or not os.path.isfile(BATTLE_REF):
            self.skipTest("找不到 Ruby 或 battle_ref.rb")
        tmp_dir = os.path.join(ROOT, ".tmp")
        os.makedirs(tmp_dir, exist_ok=True)
        paths = {}
        for mango, name in ((0, "world_mango0.bin"), (7, "world_mango7.bin")):
            raw = load(WORLD_FIXTURE)
            raw.get("vars").attrs["data"][181][MANGO] = mango
            path = os.path.join(tmp_dir, name)
            with open(path, "wb") as f:
                f.write(dump(raw))
            paths[mango] = path
        hprecover = {}
        for mango, path in paths.items():
            env = dict(os.environ)
            env["RUBYOPT"] = "--disable-gems"
            cp = subprocess.run(
                [RUBY, BATTLE_REF, "--world", path, "--actor-attrs"],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", env=env, timeout=600,
            )
            if cp.returncode != 0:
                self.fail("battle_ref.rb 失败：\n%s\n%s" % (cp.stdout, cp.stderr))
            hprecover[mango] = json.loads(cp.stdout.strip())["hprecover"]
        self.assertAlmostEqual(hprecover[0], self.GOLD_HPRECOVER[0], places=6)
        self.assertAlmostEqual(hprecover[7], self.GOLD_HPRECOVER[7], places=6)
        # 7 点 * 5 + 恐鳖之戒1 的 smhf 1.2 乘区
        self.assertAlmostEqual(hprecover[7] - hprecover[0], 42.0, places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
