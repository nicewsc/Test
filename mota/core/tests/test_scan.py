"""换装扫描的端到端差分测试。

这是 M2 的「总验收」：拿第三章池的 14 件装备，对当前装备做单格替换，
共 79 个组合，每个组合都走完整链路

    State.from_save  →  GameActor（角色派生属性）  →  EnemyProperty（怪物 + 回合循环）

再与 Ruby 参考计算器（`battle_ref.rb --save --req`）的结果逐值比对。

gold 在 `fixtures/scan_gold.json`，对应 `fixtures/autosave3_easy.rxdata`，
所以整套测试离线可复现。

未实现的分支会抛 `NotImplementedError`（带 Ruby 文件:行号，这是设计——
宁可报错也不静默算错）。测试把它们计入 skipped 而不是 failed，这样：

* 已实现的组合**必须**与 Ruby 完全一致（diff 必须为 0）；
* 随着实现覆盖，skipped 会自然减少。

跑法：

    python mota/core/tests/test_scan.py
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
GOLD = os.path.join(FIXTURES, "scan_gold.json")
SAVE = os.path.join(FIXTURES, "autosave3_easy.rxdata")

# 这些字段参与比对（havedamage 是 bool，单独比）
NUM_FIELDS = ("damage", "spcost", "turncount", "ea", "ed")

# 已知差异清单：2026-12-08 已清空——最后一条 `[139,...]`（魔童之爪）的根因是
# mdebuff 521 的 `mhitrate -= 0.6` 只在「到期」那一回合生效（i[0]==0），
# 而不是每回合生效。用 DSH_LOOP_TRACE=1 跑 Ruby 实测确认（前 3 回合 mhitrate
# 一直是 1.6，第 4 回合才变 1.0），修正后 79/79 全对。
#
# 以后若再出现「能跑完但与 Ruby 不一致」，把组合加进这里，测试会单独计数并
# 断言数量不超过清单——出现新的不匹配仍然会红，不会静默放过。
KNOWN_DIFF = set()


def view_of(ga: GameActor) -> ActorView:
    """把 GameActor 的字段喂给 EnemyProperty 认识的 ActorView。"""
    data = {}
    for key in ActorView.FIELDS:
        value = getattr(ga, key, None)
        if value is not None:
            data[key] = value
    return ActorView(data, src=ga)


class TestEquipScan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(GOLD, encoding="utf-8") as f:
            cls.gold = json.load(f)["cases"]
        cls.state = State.from_save(SAVE)

    def test_scan_matches_ruby(self):
        ok = diff = skipped = known = 0
        failures = []
        skip_reasons = {}
        for case in self.gold:
            equips = case["equips"]
            try:
                actor = GameActor(self.state, equips=equips)
                prop = EnemyProperty(
                    self.state, case["eid"], case["evid"],
                    battlesw=True, actor=view_of(actor),
                )
                prop.cal_enemy()
            except NotImplementedError as exc:
                skipped += 1
                key = str(exc).split("：")[0]
                skip_reasons[key] = skip_reasons.get(key, 0) + 1
                continue
            got = {
                "damage": prop.got_damage(),
                "spcost": prop.got_spcost(),
                "turncount": prop.turncount,
                "ea": prop.got_ea(),
                "ed": prop.got_ed(),
                "havedamage": prop.have_damage(),
            }
            bad = []
            for key in NUM_FIELDS:
                if got[key] != case[key]:
                    bad.append("%s py=%r ruby=%r" % (key, got[key], case[key]))
            if got["havedamage"] != case["havedamage"]:
                bad.append("havedamage py=%r ruby=%r" % (got["havedamage"], case["havedamage"]))
            if bad:
                if tuple(equips) in KNOWN_DIFF:
                    known += 1
                    continue
                diff += 1
                if len(failures) < 10:
                    failures.append("%s %s" % (equips, "; ".join(bad)))
            else:
                ok += 1

        print("扫描：total=%d ok=%d diff=%d known=%d skipped=%d"
              % (len(self.gold), ok, diff, known, skipped))
        if skip_reasons:
            print("未实现的分支：")
            for reason, count in sorted(skip_reasons.items(), key=lambda kv: -kv[1]):
                print("  %3d  %s" % (count, reason))
        self.assertEqual(diff, 0, "已实现的组合与 Ruby 不一致：\n  " + "\n  ".join(failures))
        self.assertGreater(ok, 0, "一个组合都没跑通，检查 fixture 和依赖")
        # 已知差异只能减少不能增加：出现新的不匹配会走 diff 分支而不是这里
        self.assertLessEqual(known, len(KNOWN_DIFF),
                             "已知差异数量超过清单：%d > %d" % (known, len(KNOWN_DIFF)))

    def test_no_combos_regressed(self):
        """覆盖率不该倒退：已实现的组合数不得少于已知基线。"""
        # 2026-12-08 基线：79 组全部能跑完（其中 1 组是 KNOWN_DIFF，数值待查）
        BASELINE = 79
        ok = 0
        for case in self.gold:
            try:
                actor = GameActor(self.state, equips=case["equips"])
                prop = EnemyProperty(
                    self.state, case["eid"], case["evid"],
                    battlesw=True, actor=view_of(actor),
                )
                prop.cal_enemy()
                ok += 1
            except NotImplementedError:
                pass
        print("覆盖率：%d / %d（基线 %d）" % (ok, len(self.gold), BASELINE))
        self.assertGreaterEqual(ok, BASELINE,
                                "覆盖率倒退了：%d < 基线 %d" % (ok, BASELINE))


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestEquipScan)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
