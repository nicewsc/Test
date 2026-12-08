"""单怪最优配装（M4）的测试。

不重复验证底层数值——`EnemyProperty` 的数值正确性已经由 `test_scan`（79/79）
和 `test_damage` 守着。这里测的是**优化器本身的逻辑**：

1. 组合枚举：当前装备 + 单格替换 = 79 组（与 test_scan 的范围一致）
2. 双持白名单：只在「确实拥有 >=2 件」时放开
3. 无伤判定：绿色（damage<=0 且打进去过）和 青色（没打进去）都算
4. 排序：无伤优先 -> 净蓝耗最小 -> 承伤最小
5. 端到端：对 203 / 210 给出可复现的推荐

跑法：

    python mota/core/tests/test_optimizer.py
"""
from __future__ import annotations

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(CORE))
sys.path.insert(0, ROOT)

from mota.core.optimizer import (  # noqa: E402
    Candidate,
    best_loadout,
    best_loadout_iterative,
    enumerate_loadouts,
    evaluate,
    is_no_damage,
    sort_key,
)
from mota.core.state import State  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")
SAVE = os.path.join(FIXTURES, "autosave3_easy.rxdata")

# 第三章池（与 out/chapter_pools.json 的 "3" 一致）
POOL = [8, 12, 15, 18, 21, 22, 42, 57, 59, 139, 140, 145, 147, 150]
CUR = [150, 147, 140, 145, 8, 8]


class TestEnumeration(unittest.TestCase):
    # 当前装备 [150,147,140,145,8,8] 里 8 是白名单且穿了 2 件，
    # 其余装备最多 1 件 —— 所以「单格替换」不会靠替换凑出重复，
    # 组合数比 test_scan 的 79 少（test_scan 不检查白名单）。
    COMBO_COUNT = 55

    def test_single_slot_replace_count(self):
        combos = enumerate_loadouts(CUR, POOL, slots=6, dup_whitelist=[8, 84])
        self.assertEqual(len(combos), self.COMBO_COUNT)
        self.assertIn(tuple(CUR), combos)

    def test_every_combo_has_six_slots(self):
        for combo in enumerate_loadouts(CUR, POOL, slots=6, dup_whitelist=[8, 84]):
            self.assertEqual(len(combo), 6, combo)

    def test_no_dup_for_non_whitelisted(self):
        """非白名单装备不许靠单格替换凑出第二件。"""
        combos = enumerate_loadouts(CUR, POOL, slots=6, dup_whitelist=[8, 84])
        for combo in combos:
            self.assertLessEqual(combo.count(150), 1, combo)
            self.assertLessEqual(combo.count(42), 1, combo)

    def test_dup_allowed_for_whitelisted(self):
        """8 在白名单且当前穿了 2 件，允许保持两件。"""
        combos = enumerate_loadouts(CUR, POOL, slots=6, dup_whitelist=[8, 84])
        self.assertTrue([c for c in combos if c.count(8) >= 2])

    def test_dup_not_allowed_without_ownership(self):
        """白名单里的 8 但只穿了 1 件时，不该变成两件。"""
        cur = [150, 147, 140, 145, 8, 21]
        combos = enumerate_loadouts(cur, POOL, slots=6, dup_whitelist=[8])
        for combo in combos:
            # 单格替换可以把 21 换成 8（得到两件），但那是「换成了 8」，
            # 不是「凭空多一件」——按当前规则 max_allowed(8)=max(1,1)=1，应该被拦掉
            self.assertLessEqual(combo.count(8), 1, combo)

    def test_dup_allowed_when_owned(self):
        """明确说「拥有 2 件 8」时，允许从一件变两件。"""
        cur = [150, 147, 140, 145, 8, 21]
        combos = enumerate_loadouts(
            cur, POOL, slots=6, dup_whitelist=[8], allow_dup_counts={8: 2})
        self.assertTrue([c for c in combos if c.count(8) >= 2])


class TestNoDamage(unittest.TestCase):
    def test_green(self):
        """绿色：打进去过但回血盖过，damage <= 0。"""
        self.assertTrue(is_no_damage(Candidate(equips=(1,), damage=-60, havedamage=True)))
        self.assertTrue(is_no_damage(Candidate(equips=(1,), damage=0, havedamage=True)))

    def test_cyan(self):
        """青色：全程没打进去（havedamage False），哪怕 damage 是正数也算无伤。"""
        self.assertTrue(is_no_damage(Candidate(equips=(1,), damage=0, havedamage=False)))
        self.assertTrue(is_no_damage(Candidate(equips=(1,), damage=50, havedamage=False)))

    def test_not_no_damage(self):
        self.assertFalse(is_no_damage(Candidate(equips=(1,), damage=1574, havedamage=True)))

    def test_error_is_not_no_damage(self):
        self.assertFalse(is_no_damage(Candidate(equips=(1,), error="未实现")))


class TestSortOrder(unittest.TestCase):
    def test_no_damage_first(self):
        """无伤的组合永远排在非无伤前面，哪怕蓝耗更高。"""
        hurt = Candidate(equips=(1,), damage=100, spcost=-50, havedamage=True)
        safe = Candidate(equips=(2,), damage=-1, spcost=10, havedamage=True)
        self.assertLess(sort_key(safe), sort_key(hurt))

    def test_spcost_before_damage(self):
        """都是无伤时，净蓝耗小的优先（蓝量是第一目标）。"""
        low_sp = Candidate(equips=(1,), damage=-10, spcost=-2, havedamage=True)
        low_dmg = Candidate(equips=(2,), damage=-500, spcost=-1, havedamage=True)
        self.assertLess(sort_key(low_sp), sort_key(low_dmg))

    def test_error_last(self):
        err = Candidate(equips=(1,), error="未实现")
        ok = Candidate(equips=(2,), damage=999, spcost=999, havedamage=True)
        self.assertLess(sort_key(ok), sort_key(err))


class TestIterative(unittest.TestCase):
    """迭代式多格搜索：在单格最优的基础上再换，直到不再变好。"""

    @classmethod
    def setUpClass(cls):
        cls.state = State.from_save(SAVE)

    def test_improves_or_equals_single(self):
        """迭代结果不会比单格最优差。"""
        single = best_loadout(self.state, 203, 38, pool=POOL, slots=6,
                              current=CUR, dup_whitelist=[8, 84], max_hp=100000)
        it = best_loadout_iterative(self.state, 203, 38, pool=POOL, slots=6,
                                    current=CUR, dup_whitelist=[8, 84],
                                    max_hp=100000)
        final = evaluate(self.state, 203, 38, it.final)
        self.assertTrue(final.ok)
        # 排序键不差于单格最优
        self.assertLessEqual(sort_key(final), sort_key(single.best))

    def test_converges(self):
        """轮数不超过 max_rounds，且终点和最后一轮一致。"""
        it = best_loadout_iterative(self.state, 203, 38, pool=POOL, slots=6,
                                    current=CUR, dup_whitelist=[8, 84],
                                    max_hp=100000, max_rounds=3)
        self.assertLessEqual(it.rounds, 3)
        if it.steps:
            self.assertEqual(it.final, it.steps[-1].equips)

    def test_no_improvement_stops_early(self):
        """已经最优时轮数为 0。"""
        it = best_loadout_iterative(self.state, 203, 38, pool=POOL, slots=6,
                                    current=[150, 147, 140, 42, 22, 59],
                                    dup_whitelist=[8, 84], max_hp=100000,
                                    max_rounds=3)
        self.assertEqual(it.rounds, 0)
        self.assertFalse(it.improved)

    def test_max_rounds_one_equals_single(self):
        """max_rounds=1 时就是一格搜索。"""
        single = best_loadout(self.state, 210, 11, pool=POOL, slots=6,
                              current=CUR, dup_whitelist=[8, 84], max_hp=100000)
        it = best_loadout_iterative(self.state, 210, 11, pool=POOL, slots=6,
                                    current=CUR, dup_whitelist=[8, 84],
                                    max_hp=100000, max_rounds=1)
        self.assertEqual(it.final, single.best.equips)


class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = State.from_save(SAVE)

    def test_203_recommends_no_damage(self):
        """203 当前会掉 1574 血，换一件就该无伤。"""
        res = best_loadout(self.state, 203, 38, pool=POOL, slots=6,
                           current=CUR, dup_whitelist=[8, 84], max_hp=100000)
        self.assertEqual(res.total, TestEnumeration.COMBO_COUNT)
        self.assertEqual(len(res.skipped), 0)
        self.assertIsNotNone(res.current)
        self.assertFalse(is_no_damage(res.current), "当前的 203 应该是会掉血的")
        self.assertIsNotNone(res.best)
        self.assertTrue(is_no_damage(res.best), "推荐应该无伤")
        # 推荐与当前不同
        self.assertNotEqual(res.best.equips, res.current.equips)

    def test_210_already_no_damage(self):
        """210 当前就无伤，推荐要么蓝耗更低、要么回血更多。"""
        res = best_loadout(self.state, 210, 11, pool=POOL, slots=6,
                           current=CUR, dup_whitelist=[8, 84], max_hp=100000)
        self.assertIsNotNone(res.current)
        self.assertTrue(is_no_damage(res.current))
        self.assertIsNotNone(res.best)
        self.assertTrue(is_no_damage(res.best))
        self.assertLessEqual(sort_key(res.best), sort_key(res.current))

    def test_ranked_is_sorted(self):
        res = best_loadout(self.state, 203, 38, pool=POOL, slots=6,
                           current=CUR, dup_whitelist=[8, 84], max_hp=100000)
        keys = [sort_key(c) for c in res.ranked]
        self.assertEqual(keys, sorted(keys))

    def test_max_hp_filters_deadly(self):
        """会被打死的组合进 skipped；回血/无伤的不受影响。

        注意：`max_hp=1` 时 `damage=-60`（回血）仍然安全，不该被过滤，
        所以只断言「活下来的都是 damage < 生命上限」，不假设一个都不剩。
        """
        res = best_loadout(self.state, 203, 38, pool=POOL, slots=6,
                           current=CUR, dup_whitelist=[8, 84], max_hp=1)
        self.assertTrue(all(c.damage < 1 for c in res.ranked))
        self.assertTrue(all((c.damage >= 1) or c.error for c in res.skipped))
        # 会掉血的组合必须进 skipped
        self.assertTrue(res.skipped, "应该有会被打死的组合")

    def test_max_hp_filters_hurting(self):
        """生命上限 100 时，掉 1574 血的组合必须被过滤掉。"""
        res = best_loadout(self.state, 203, 38, pool=POOL, slots=6,
                           current=CUR, dup_whitelist=[8, 84], max_hp=100)
        self.assertTrue(all(c.damage < 100 for c in res.ranked))
        self.assertFalse(
            [c for c in res.ranked if c.damage >= 100],
            "超过生命上限的组合漏进了 ranked")

    def test_custom_combos(self):
        """可以只传自己关心的组合。"""
        combos = [tuple(CUR), (150, 147, 140, 42, 8, 8)]
        res = best_loadout(self.state, 203, 38, combos=combos, max_hp=100000)
        self.assertEqual(res.total, 2)
        self.assertEqual(len(res.ranked), 2)


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestEnumeration)
    suite.addTests(loader.loadTestsFromTestCase(TestNoDamage))
    suite.addTests(loader.loadTestsFromTestCase(TestSortOrder))
    suite.addTests(loader.loadTestsFromTestCase(TestIterative))
    suite.addTests(loader.loadTestsFromTestCase(TestEndToEnd))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
