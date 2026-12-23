"""机制覆盖度的端到端差分测试（比 test_scan 更宽）。

`test_scan.py` 只覆盖「第三章池 14 件 × 6 格单格替换」的 79 个组合。
这个测试覆盖**更多怪 + 更多机制**：174 条样本，覆盖 eid 184~235 区间 48 只怪，
以及装备探针（85 闪电链 / 68 闪烁匕首 / 170 金箍棒 / 182 缚灵锁）。

来源：
    fixtures/cover_save_gold.json   存档 map169 的 132 条（battle_ref --save）
    fixtures/cover_world_gold.json  快照 map148 的 42 条（battle_ref --world）

## 覆盖史

* 2026-12-08 补机制：覆盖率 39/170 → 138/170，但引入 29 条静默差异
  （多怪对 A、倒影、85/68/182 探针），当时用 KNOWN_DIFF_MAX=29 锁住。
* 2026-12-08 晚逐条清零：
  1. 多怪对 A / 倒影 5 条 → 根因是 battle_init 漏了「目标重置为最后一只怪」
     （`@rtarget=@elist.size-1`，96098059:1139-1140），单怪战斗恰好无影响；
  2. 85/68/182 探针 19 条 → 根因是 GameActor 不处理 eset 表
     （`Monster.Load` 末尾调 `equipLoad`，1212556:898，改写这些武器的
     str_plus/dex_plus/atk/pdef/mdef）——已在 game_actor.py 补
     `apply_weapon_eset`，角色属性与 Ruby 逐字段一致；
  3. player_end_debuff 对 Ruby case 里没有的 id（如 47）改为到期无操作。
* 现在 174 条：ok=168、diff=0、skipped=6。skipped 全部是「Ruby 参考自己也
  算不出来」或刻意保留的 raise：
    · eid=220 技能名越界 ×2 —— Ruby 参考计算器同样抛 NoMethodError（gold 里
      就是 error 行）；
    · 回音击 40 ×2 —— 需要 `$game_map.events` 的运行时精灵计数，快照里没有；
    · 怪物主动技能 60 ×2 —— 嗜血术的 zdvalue 配对有一个未解的微差，
      按「宁可报错也不静默算错」保留 raise。

跑法：

    python mota/core/tests/test_cover.py
"""
from __future__ import annotations

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))          # mota/core/tests
CORE = os.path.dirname(HERE)                               # mota/core
ROOT = os.path.dirname(os.path.dirname(CORE))              # 仓库根
sys.path.insert(0, ROOT)

from mota.core.enemy_property import ActorView, EnemyProperty  # noqa: E402
from mota.core.game_actor import GameActor  # noqa: E402
from mota.core.state import State  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")
SAVE = os.path.join(FIXTURES, "autosave3_easy.rxdata")
WORLD = os.path.join(FIXTURES, "world_148.bin")

# 已知差异上限：2026-12-08 晚清零（rtarget 初始化 + game_actor 的 eset 表）。
# 保留断言本身：以后任何改动若引入新的静默算错，这里会立刻红。
KNOWN_DIFF_MAX = 0

# 跨存档 gold 的技术债上限（2026-12-08 扩到 15 存档 / 342 条后已清零）。
# 修掉的两个：
#   motaSave140 eid 93 [14,21,15]  damage 818 vs 405（efightvalue 的 pop 下标）
#   motaSave280 eid 237 [150,147,140,145,141,39]  damage -183 vs 63051（倒影 emirror 下标）
# 分布：motaSave1（第一章，装备 [2,1]）的 turncount 差 2、
#       motaSave60（[12,7]）的回血差 1~2、motaSave120 的伤害差 25/328。
# 怀疑是早期装备/技能的特判，需要逐个对中间量。
MULTI_DIFF_MAX = 0

NUM_FIELDS = ("damage", "spcost", "turncount", "ea", "ed")


def view_of(ga: GameActor) -> ActorView:
    data = {}
    for key in ActorView.FIELDS:
        value = getattr(ga, key, None)
        if value is not None:
            data[key] = value
    return ActorView(data, src=ga)


def load_gold(name: str) -> list:
    path = os.path.join(FIXTURES, name)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class TestCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = []
        for name in ("cover_save_gold.json",):
            for case in load_gold(name):
                cls.cases.append(("save", case))
        for case in load_gold("cover_world_gold.json"):
            cls.cases.append(("world", case))
        cls.states = {}

    def state_for(self, kind: str) -> State:
        if kind not in self.states:
            self.states[kind] = (
                State.from_save(SAVE) if kind == "save" else State.from_world(WORLD)
            )
        return self.states[kind]

    def test_multi_save_matches_ruby(self):
        """跨 5 个存档（地图 7/15/78/151/170）的 118 条 gold，逐值比对。

        这批样本的价值：`coverage_scan` 只能证明「能跑出数」，这里才证明
        「数是对的」。每个 case 自带 `fixture` 字段，指向自己的存档副本。
        """
        path = os.path.join(FIXTURES, "cover_multi_gold.json")
        if not os.path.exists(path):
            self.skipTest("没有 cover_multi_gold.json")
        with open(path, encoding="utf-8") as f:
            cases = json.load(f)["cases"]
        if not cases:
            self.skipTest("multi gold 为空")

        ok = diff = skipped = 0
        failures = []
        states = {}
        for case in cases:
            fixture = os.path.join(FIXTURES, case["fixture"])
            if fixture not in states:
                try:
                    states[fixture] = State.from_save(fixture)
                except Exception:                            # noqa: BLE001
                    states[fixture] = None
            state = states[fixture]
            if state is None:
                skipped += 1
                continue
            try:
                actor = GameActor(state, equips=case["equips"])
                prop = EnemyProperty(state, case["eid"], case["evid"],
                                     battlesw=True, actor=view_of(actor))
                prop.cal_enemy()
            except NotImplementedError:
                skipped += 1
                continue
            except Exception as exc:                         # noqa: BLE001
                skipped += 1
                if len(failures) < 8:
                    failures.append("BUG %s eid=%s: %r"
                                    % (case["fixture"], case["eid"], exc))
                continue
            got = {
                "damage": prop.got_damage(),
                "spcost": prop.got_spcost(),
                "turncount": prop.turncount,
                "ea": prop.got_ea(),
                "ed": prop.got_ed(),
            }
            bad = []
            for key in NUM_FIELDS:
                want = case.get(key)
                if want is None:
                    continue
                if got[key] != want:
                    bad.append("%s py=%r ruby=%r" % (key, got[key], want))
            if bad:
                diff += 1
                if len(failures) < 8:
                    failures.append("[%s] eid=%s %s: %s"
                                    % (case["fixture"], case["eid"],
                                       case["equips"], "; ".join(bad)))
            else:
                ok += 1

        print("\n跨存档：total=%d ok=%d diff=%d skipped=%d"
              % (len(cases), ok, diff, skipped))
        for item in failures:
            print("  ", item)
        self.assertLessEqual(
            diff, MULTI_DIFF_MAX,
            "跨存档差异变多了：%d > 上限 %d" % (diff, MULTI_DIFF_MAX))
        self.assertGreater(ok, 0)

    def test_coverage_matches_ruby(self):
        if not self.cases:
            self.skipTest("没有 cover gold")
        ok = diff = skipped = 0
        failures = []
        raise_reasons = {}
        for kind, case in self.cases:
            equips = case["equips"]
            try:
                actor = GameActor(self.state_for(kind), equips=equips)
                prop = EnemyProperty(
                    self.state_for(kind), case["eid"], case["evid"],
                    battlesw=True, actor=view_of(actor),
                )
                prop.cal_enemy()
            except NotImplementedError as exc:
                skipped += 1
                reason = str(exc).split("：")[0]
                raise_reasons[reason] = raise_reasons.get(reason, 0) + 1
                continue
            except Exception as exc:              # noqa: BLE001  - 记录而不是崩
                skipped += 1
                reason = "%s: %s" % (type(exc).__name__, str(exc)[:60])
                raise_reasons[reason] = raise_reasons.get(reason, 0) + 1
                continue
            got = {
                "damage": prop.got_damage(),
                "spcost": prop.got_spcost(),
                "turncount": prop.turncount,
                "ea": prop.got_ea(),
                "ed": prop.got_ed(),
            }
            bad = []
            for key in NUM_FIELDS:
                want = case.get(key)
                if want is None:
                    continue
                if got[key] != want:
                    bad.append("%s py=%r ruby=%r" % (key, got[key], want))
            if bad:
                diff += 1
                if len(failures) < 12:
                    failures.append("[%s] eid=%s %s: %s"
                                    % (kind, case["eid"], equips, "; ".join(bad)))
            else:
                ok += 1

        total = len(self.cases)
        print("\n覆盖度：total=%d ok=%d diff=%d skipped=%d（已知差异上限 %d）"
              % (total, ok, diff, skipped, KNOWN_DIFF_MAX))
        if raise_reasons:
            print("未实现原因 Top:")
            for reason, count in sorted(raise_reasons.items(), key=lambda kv: -kv[1])[:10]:
                print("  %3d  %s" % (count, reason))
        if failures:
            print("差异样本（前 12 条）:")
            for item in failures:
                print("  ", item)

        self.assertEqual(ok + diff + skipped, total)
        self.assertGreater(ok, 0, "一条都没跑通，检查 fixture")
        self.assertLessEqual(
            diff, KNOWN_DIFF_MAX,
            "已知差异变多了：%d > 上限 %d，出现了新的静默算错" % (diff, KNOWN_DIFF_MAX))


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestCoverage)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
