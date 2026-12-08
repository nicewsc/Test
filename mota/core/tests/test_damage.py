"""`EnemyProperty` 回合循环与 Ruby 参考计算器的差分测试。

gold 来自 `battle_ref.rb --extra`（Ruby 侧 `Enemy_property#cal_enemy`）：

    203|150,147,140,145,8,8|6|38   → damage=1574,   turncount=2
    227|150,147,140,145,22,21|6|24 → damage=3208360, spcost=-24, turncount=481

两个输入都是仓库内的快照副本，所以测试离线可复现：

* `fixtures/autosave3_easy.rxdata`：`Save/AutoSave3-Easy.rxdata` 的副本；
* `fixtures/world_148.bin`：`dsh_world.bin` 的副本（与 test_attrs 共用）。

`ActorView` 的字段是 `battle_ref.rb --actor-attrs` 的真实输出（M2 阶段主角面板
属性由外部传入），连同 gold 一起放在 `fixtures/damage_gold.json`。

技能表用真实 `element_ranks`：203 → `[72]`（剑舞），227 → `[6,75]`
（闪避 + 反击）。`rgss_shim.rb` 修掉 Table 20 字节头的问题之后，Ruby 与
Python 的技能 id 完全一致；旧的 `[74]` / `[8,77]` 是错误参考，不再使用。

跑法：

    python mota/core/tests/test_damage.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))          # mota/core/tests
CORE = os.path.dirname(HERE)                               # mota/core
ROOT = os.path.dirname(os.path.dirname(CORE))              # 仓库根
sys.path.insert(0, ROOT)

from mota.core.enemy_property import ActorView, EnemyProperty  # noqa: E402
from mota.core.state import State  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")
GOLD = os.path.join(FIXTURES, "damage_gold.json")
EPS = 1e-9


def close(have, want) -> bool:
    if isinstance(have, float) or isinstance(want, float):
        return math.isclose(float(have), float(want), rel_tol=EPS, abs_tol=EPS)
    return have == want


class TestTurnLoop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(GOLD, encoding="utf-8") as f:
            cls.gold = json.load(f)
        cls.states = {}

    def state_for(self, case):
        path = os.path.join(FIXTURES, case["fixture"])
        self.assertTrue(os.path.exists(path), "缺少 fixture：%s" % path)
        if path not in self.states:
            if case["input"] == "save":
                self.states[path] = State.from_save(path)
            else:
                self.states[path] = State.from_world(path)
        return self.states[path]

    def make(self, case):
        return EnemyProperty(
            self.state_for(case),
            case["eid"],
            case["evid"],
            battlesw=True,
            actor=ActorView(case["actor"]),
        )

    # ---------------------------------------------------------------- 结算值

    def test_cal_enemy_matches_ruby(self):
        failed = []
        for case in self.gold["cases"]:
            prop = self.make(case)
            prop.cal_enemy()
            got = {
                "damage": prop.got_damage(),
                "spcost": prop.got_spcost(),
                "nowin": prop.got_nowin(),
                "havedamage": prop.have_damage(),
                "turncount": prop.turncount,
                "ea": prop.got_ea(),
                "ed": prop.got_ed(),
            }
            for key, want in case["expect"].items():
                if not close(got[key], want):
                    failed.append("%s %s: python=%r ruby=%r"
                                  % (case["tag"], key, got[key], want))
        self.assertEqual(failed, [], "回合循环结果不一致：\n  " + "\n  ".join(failed))

    # ------------------------------------------------------- battle_init 状态

    def test_battle_init_state_matches_ruby(self):
        failed = []
        for case in self.gold["cases"]:
            prop = self.make(case)
            prop.battle_init()
            attrs = prop.attrs()
            want = case["init_expect"]
            for key in ("ea", "ed", "emaxhp", "ehp", "kind"):
                have = attrs[key]
                if not close(have, want[key]):
                    failed.append("%s %s: python=%r ruby=%r"
                                  % (case["tag"], key, have, want[key]))
            for key in ("mcombo", "mshield", "mhpre", "mmanare", "emiss"):
                if key not in want:
                    continue
                have = getattr(prop, key)
                if isinstance(have, list):
                    have = have[0]
                if not close(have, want[key]):
                    failed.append("%s %s: python=%r ruby=%r"
                                  % (case["tag"], key, have, want[key]))
            if prop.efight != want["efight"]:
                failed.append("%s efight: python=%r ruby=%r"
                              % (case["tag"], prop.efight, want["efight"]))
            if prop.efightvalue != want["efightvalue"]:
                failed.append("%s efightvalue: python=%r ruby=%r"
                              % (case["tag"], prop.efightvalue, want["efightvalue"]))
            if prop._enemy_skill_ids(0) != want["skills"]:
                failed.append("%s skills: python=%r ruby=%r"
                              % (case["tag"], prop._enemy_skill_ids(0),
                                 want["skills"]))
            for sid, value in want["eskill"]:
                have = prop.eskill[0].get(sid)
                if not close(have, value):
                    failed.append("%s eskill[%d]: python=%r ruby=%r"
                                  % (case["tag"], sid, have, value))
            if "ejianwu" in want:
                have = prop.ejianwu[0]
                if not close(have, want["ejianwu"]):
                    failed.append("%s ejianwu: python=%r ruby=%r"
                                  % (case["tag"], have, want["ejianwu"]))
        self.assertEqual(failed, [], "battle_init 状态不一致：\n  " + "\n  ".join(failed))

    # ------------------------------------------------------------ 关键细节

    def test_203_skill_72_sword_dance(self):
        """203 的剑舞：`@ea` 4100 → 5015.4，`@ejianwu` 1 → 10。

        `79368735_怪物非永久被动.rb:140-150`；`@eskill[0][72]="10-3"` 来自
        `Monster.Load` 对 `Info/Skill/剑舞.txt` 的描述覆盖。
        """
        case = self.gold["cases"][0]
        prop = self.make(case)
        prop.battle_init()
        self.assertAlmostEqual(prop.ea[0], 5015.4, places=9)
        self.assertAlmostEqual(prop.ejianwu[0], 10.0, places=9)
        self.assertEqual(prop.eskill[0][72], "10-3")
        self.assertEqual(prop.efight, [[0]])
        self.assertEqual(prop.kind, [1])

    def test_227_real_skills_and_post_loop(self):
        """227 真实技能是 [6,75]：6 是闪避（emiss *= 0.6），75 是反击。

        主循环 4 回合后 522/1 的 buff 到期退出，剩余血量在 `while ealive?`
        的对 A 阶段一次结算（476 次攻击），所以 turncount = 4 + 1 + 476 = 481。
        """
        case = self.gold["cases"][1]
        prop = self.make(case)
        prop.battle_init()
        self.assertEqual(prop._enemy_skill_ids(0), [6, 75])
        self.assertAlmostEqual(prop.emiss[0], 0.6, places=12)
        self.assertEqual(prop.efight, [[0]])

        prop = self.make(case)
        prop.cal_enemy()
        self.assertEqual(prop.turncount, 481)
        self.assertTrue(prop.have_damage())
        self.assertEqual(prop.eatimes[0], 476)
        self.assertEqual(prop.afterevent, [])


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestTurnLoop)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
