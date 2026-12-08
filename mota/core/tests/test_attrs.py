"""`EnemyProperty` 静态属性与 Ruby 参考的差分测试。

gold 来自 `battle_ref.rb --attrs`（Ruby 侧 `Enemy_property#battle_init`，
`battlesw=false` 只初始化不跑回合循环）。输入是仓库内的快照副本
`fixtures/world_148.bin`，所以整套测试离线可复现，不需要游戏、不需要 Game.exe。

跑法：

    python mota/core/tests/test_attrs.py

以后每补一段 `battle_init` 的特判，就在这里加一条 case。
"""
from __future__ import annotations

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))          # mota/core/tests
CORE = os.path.dirname(HERE)                               # mota/core
ROOT = os.path.dirname(os.path.dirname(CORE))              # 仓库根（mota 的上一级）
sys.path.insert(0, ROOT)

from mota.core.enemy_property import ActorView, EnemyProperty  # noqa: E402
from mota.core.state import State  # noqa: E402

FIXTURE = os.path.join(HERE, "fixtures", "world_148.bin")
GOLD = os.path.join(HERE, "fixtures", "attrs_gold.json")

# 浮点比较容差：Ruby 用 IEEE double，Python 也是，理论上可以精确相等，
# 但 JSON 往返 + 不同平台的 sqrt 末位可能差 1 ulp。
EPS = 1e-9


def close(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(b, float) or isinstance(a, float):
        return abs(float(a) - float(b)) <= EPS * max(1.0, abs(float(b)))
    return a == b


class TestStaticAttrs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(GOLD, encoding="utf-8") as f:
            cls.gold = json.load(f)
        cls.state = State.from_world(FIXTURE)
        cls.actor = ActorView(cls.gold["actor"])

    def test_fixture_loads(self):
        self.assertTrue(self.state.overrides_applied, "enemy_overrides.json 没应用")
        self.assertEqual(self.state.map_id, 148)
        self.assertGreater(len(self.state.enemy_skills), 1200)

    def test_base_attrs_match_ruby(self):
        cases = self.gold["cases"]
        self.assertTrue(cases, "gold 里没有 case")
        failed = []
        for case in cases:
            eid, evid = case["eid"], case["evid"]
            prop = EnemyProperty(self.state, eid, evid, actor=self.actor)
            prop.battle_init()
            got = prop.attrs()
            for key, want in case["expect"].items():
                have = got.get(key)
                if not close(have, want):
                    failed.append("%s(eid %d): python=%r ruby=%r"
                                  % (key, eid, have, want))
        self.assertEqual(failed, [], "静态属性不一致：\n  " + "\n  ".join(failed))

    def test_ecombo_is_sqrt_of_agi(self):
        """ecombo = sqrt(agi)/10 —— 原脚本 376/951 行。"""
        prop = EnemyProperty(self.state, 225, 57, actor=self.actor)
        prop.battle_init()
        self.assertAlmostEqual(prop.ecombo[0], 1.224744871391589, places=12)
        self.assertEqual(prop.oldecombo[0], 150)

    def test_eshield_uses_armorbreak(self):
        """eshield = rshield(eva - armorbreak) —— 原脚本 236-237 行。"""
        from mota.core.enemy_property import rshield

        prop = EnemyProperty(self.state, 225, 57, actor=self.actor)
        prop.battle_init()
        self.assertEqual(prop.oldeshield[0], 18 - 7)
        self.assertAlmostEqual(prop.eshield[0], rshield(11), places=12)

    def test_enemy_overrides_applied(self):
        """Data 里的原始值必须被 Monster.Load 的 set() 覆盖掉。"""
        e = self.state.enemy_data(225)
        self.assertEqual(e.attrs["atk"], 6200)      # 原始值 0
        self.assertEqual(e.attrs["maxhp"], 38000)   # 原始值 500
        self.assertTrue(str(e.attrs.get("name", "")).startswith("狱炎魔导师"))


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestStaticAttrs)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
