"""`GameActor` 派生属性与 Ruby 参考的差分测试。

gold 来自 `battle_ref.rb --save fixtures/autosave3_easy.rxdata
--equips <组合> --actor-attrs`（22 个装备组合，Ruby 侧跑的是
`★主角面板属性.rb` 里 Game_Actor 的原方法）。整套测试离线可复现：
不需要游戏、不需要 Game.exe，只要仓库内的快照副本和 gold JSON。

跑法：

    python mota/core/tests/test_actor.py

公式来源：`mota/core/game_actor.py`（逐行对应
`mota/_archive/out/scripts/93706232_★主角面板属性.rb`，方法 docstring
里标了 Ruby 行号）。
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

from mota.core.game_actor import GameActor  # noqa: E402
from mota.core.state import State  # noqa: E402

SAVE = os.path.join(HERE, "fixtures", "autosave3_easy.rxdata")
GOLD = os.path.join(HERE, "fixtures", "actor_gold.json")

# 浮点比较容差：Ruby/Python 都是 IEEE double，JSON 往返可能有末位差。
EPS = 1e-9

# 数值型派生属性（float 用容差比，list 逐元素比，其余精确比）
NUMERIC_ATTRS = (
    "maxhp", "maxsp", "str", "dex", "agi", "int", "armorbreak", "atkspeed",
    "hprecover", "sprecover", "vampire", "magicvp", "shield", "hitrate",
    "miss", "defence", "magicdef", "skilldam", "eva", "hit", "sprecover2",
    "magicpower",
)
# 直接来自快照的标量/列表字段（精确比）
PLAIN_ATTRS = (
    "name", "level", "hp", "sp", "equip_id", "skills", "states",
    "states_turn", "actor_id", "class_id",
)


def close(a, b) -> bool:
    if isinstance(b, float) or isinstance(a, float):
        return abs(float(a) - float(b)) <= EPS * max(1.0, abs(float(b)))
    if isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(close(x, y) for x, y in zip(a, b))
    return a == b


class TestGameActor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(GOLD, encoding="utf-8") as f:
            cls.gold = json.load(f)
        cls.state = State.from_save(SAVE)

    # ------------------------------------------------------------ 主对比

    def test_all_cases_match_ruby(self):
        """22 个装备组合 × gold 全字段，逐项对比。"""
        cases = self.gold["cases"]
        self.assertEqual(len(cases), 22, "gold 里应有 22 个 case")
        failed = []
        for case in cases:
            actor = GameActor(self.state, equips=case["equips"])
            for key, want in case["attrs"].items():
                have = getattr(actor, key)
                if want is None:
                    continue
                if not close(have, want):
                    failed.append("%s %s: python=%r ruby=%r"
                                  % (case["equips"], key, have, want))
        self.assertEqual(failed, [], "与 Ruby gold 不一致：\n  " + "\n  ".join(failed))

    def test_numeric_attrs_present_everywhere(self):
        """每个 case 的数值属性都拿到了（不会因为 None 混进来糊过去）。"""
        for case in self.gold["cases"]:
            actor = GameActor(self.state, equips=case["equips"])
            for key in NUMERIC_ATTRS:
                want = case["attrs"][key]
                self.assertIsNotNone(want, "gold 缺 %s" % key)
                self.assertIsNotNone(getattr(actor, key),
                                     "%s.%s 返回 None" % (case["equips"], key))

    # ------------------------------------------------------------ 关键公式

    def test_base_case_known_values(self):
        """handoff 里实测推演过的组合 [150,147,140,145,8,8]。"""
        actor = GameActor(self.state, equips=[150, 147, 140, 145, 8, 8])
        self.assertEqual(actor.power1, 50)     # var151(10) + 147.atk(40)
        self.assertEqual(actor.power2, 90)     # var152(10) + 150.pdef(80)
        self.assertEqual(actor.power3, 10)
        self.assertEqual(actor.base_str, 295)  # str_plus(205) + hprecover*1.5(90)
        self.assertEqual(actor.str, 5409)      # 295 + 4692*1.09
        self.assertEqual(actor.dex, 4206)
        self.assertEqual(actor.maxhp, 110000)
        self.assertEqual(actor.maxsp, 330)
        self.assertEqual(actor.armorbreak, 12)  # power1//10(5) + BA7
        self.assertEqual(actor.atkspeed, 470)
        self.assertAlmostEqual(actor.shield, 27.0)
        self.assertAlmostEqual(actor.miss, 0.15, places=12)
        self.assertAlmostEqual(actor.hprecover, 60.0)
        self.assertAlmostEqual(actor.sprecover, 0.165, places=12)
        md = actor.magicdef
        self.assertAlmostEqual(md[0], 300.0, places=12)
        self.assertAlmostEqual(md[1], 0.7425, places=12)

    def test_equips_none_uses_snapshot_equip_id(self):
        """equips=None 时用角色快照的 @equip_id。"""
        actor = GameActor(self.state)
        self.assertEqual(list(actor.equip_id), [150, 147, 140, 145, 8, 8])
        other = GameActor(self.state, equips=[150, 147, 140, 145, 8, 8])
        self.assertEqual(actor.str, other.str)
        self.assertEqual(actor.maxhp, other.maxhp)

    def test_v226_is_integer_bit_access(self):
        """快照 var226=nil → Ruby 里 $game_variables[226]==0，裸访问走 Integer#[]。

        `0[26] == 0`（位运算），所以 hprecover 的傲慢之心2 分支不触发、
        maxhp 的 aoman=0.0，且 vampire 保持 Integer 0（外层 `!=0` 直接跳过）。
        """
        actor = GameActor(self.state, equips=[150, 147, 140, 145, 8, 8])
        self.assertEqual(self.state.var(226), None)     # 快照里确实是 nil
        self.assertEqual(actor._v226(26), 0)            # 0[26] → 0
        self.assertIsInstance(actor.vampire, int)

    def test_rshield_prshield_interface(self):
        """rshield/prshield（★主角面板属性.rb:1897-1922）。"""
        actor = GameActor(self.state, equips=[150, 147, 140, 145, 8, 8])
        self.assertAlmostEqual(actor.rshield(11),
                               1 - (11 * 0.06) / (1 + 0.06 * 11), places=12)
        # 负护甲：1 + (-a)*0.06 → 承伤放大到 1.3
        self.assertAlmostEqual(actor.rshield(-5), 1 + (-(-5)) * 0.06, places=12)
        # 默认参数用 shield：27 → 与 enemy_property.rshield 的样例一致
        self.assertAlmostEqual(actor.prshield(27), 1 - (27 * 0.06) / (1 + 0.06 * 27),
                               places=12)
        self.assertAlmostEqual(actor.rshield(), actor.rshield(actor.shield), places=12)

    def test_buff_helpers_empty_table(self):
        """快照 var232=[]：check_buff 全 False、get_buff_time 全 0。"""
        actor = GameActor(self.state, equips=[150, 147, 140, 145, 8, 8])
        self.assertEqual(self.state.var(232), [])
        for buff in (1, 9, 11, 14, 16, 25, 26, 30, 31, 37, 48):
            self.assertFalse(actor.check_buff(buff))
            self.assertEqual(actor.get_buff_time(buff), 0)

    def test_all_skill_includes_soul_burn(self):
        """all_skill = @skills + 装备 SK + 同伴/开关技能。

        本档 sw220（灵魂燃烧）= True → 追加 163；party 里只有 actor1，
        不触发任何同伴 case。
        """
        actor = GameActor(self.state, equips=[150, 147, 140, 145, 8, 8])
        self.assertEqual(actor.all_skill, [242, 226, 227, 163])

    def test_empty_equips_sane(self):
        """全空装备（0 槽）也能算，不炸、且和 Ruby 语义一致（手工推演值）。"""
        actor = GameActor(self.state, equips=[0, 0, 0, 0, 0, 0])
        self.assertEqual(actor.armorbreak, 1)            # power1(10)//10
        self.assertEqual(actor.shield, 9)                # var158(8) + power2//10(1)
        self.assertEqual(actor.miss, 0)                  # 1 - 1（无 MI 后缀 → int 0）
        self.assertEqual(actor.maxhp, 110000)            # 只剩快照的 maxhp_plus
        self.assertEqual(actor.maxsp, 330)

    def test_base_flag_variants(self):
        """base=True 变体：buff 分支被跳过，本档 var232 为空所以数值相同。"""
        actor = GameActor(self.state, equips=[150, 147, 140, 145, 8, 8])
        self.assertEqual(actor.miss_base(), actor.miss)
        self.assertEqual(actor.atkspeed_base(), actor.atkspeed)
        self.assertEqual(actor.skilldam_base(), actor.skilldam)
        self.assertEqual(actor.hitrate_base(), actor.hitrate)
        self.assertEqual(actor.vampire_base(), actor.vampire)


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestGameActor)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    total = result.testsRun
    print("\n统计: %d 个测试, 通过 %d, 失败 %d, 错误 %d"
          % (total, total - len(result.failures) - len(result.errors),
             len(result.failures), len(result.errors)))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
