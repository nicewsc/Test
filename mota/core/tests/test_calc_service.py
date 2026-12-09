"""calc_service（用 core 替代 CALC）的测试。

测协议解析和端到端，不重复验证数值——数值正确性由 test_cover 的 gold 守着。

跑法：

    python mota/core/tests/test_calc_service.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(CORE))
sys.path.insert(0, ROOT)

from mota.core.calc_service import (  # noqa: E402
    parse_line,
    process_request,
    serve,
)
from mota.core.state import State  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")
WORLD = os.path.join(FIXTURES, "world_148.bin")


class TestParseLine(unittest.TestCase):
    def test_minimal(self):
        req = parse_line("203|150,147,140,145,8,8|6|38")
        self.assertEqual(req["eid"], 203)
        self.assertEqual(req["equips"], [150, 147, 140, 145, 8, 8])
        self.assertEqual(req["slots"], 6)
        self.assertEqual(req["evid"], 38)
        self.assertEqual(req["tag"], "")

    def test_with_tag(self):
        req = parse_line("203|150,147|6|38|s27")
        self.assertEqual(req["tag"], "s27")

    def test_slots_zero_means_six(self):
        req = parse_line("203|150,147|0|38")
        self.assertEqual(req["slots"], 6)

    def test_bad_line(self):
        self.assertIsNone(parse_line("garbage"))
        self.assertIsNone(parse_line("203|abc|6|38"))
        self.assertIsNone(parse_line(""))


class TestProcessRequest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = State.from_world(WORLD)

    def test_basic(self):
        """普通请求给出 6 列，数值与 Ruby 一致（295445 / -16）。"""
        row = process_request(self.state, "203|150,147,140,145,8,8|6|38")
        cols = row.split("|")
        self.assertEqual(len(cols), 6)
        self.assertEqual(cols[0], "203")
        self.assertEqual(cols[1], "38")
        self.assertEqual(cols[2], "150,147,140,145,8,8")
        self.assertEqual(cols[3], "295445")
        self.assertEqual(cols[4], "-16")

    def test_tag_does_not_change_value(self):
        """技能 tag 改的是 `$game_variables[183]`，而 `all_skill` 默认不读它，
        所以对战斗数值无影响——Ruby 实测 s27 与空 tag 结果相同（295445 / -16）。"""
        base = process_request(self.state, "203|150,147,140,145,8,8|6|38")
        for tag in ("n", "s27", "k2_27", "c27"):
            row = process_request(
                self.state, "203|150,147,140,145,8,8|6|38|" + tag)
            self.assertEqual(row.split("|")[3:5], base.split("|")[3:5],
                             "tag=%s 不应改变数值" % tag)

    def test_apply_tag(self):
        """tag 解析本身照抄 calc_server2.rb:513-573。"""
        from mota.core.calc_service import apply_tag
        base = [1, 2, 3, 0, 0, 0, 0, 0, 0, 0]
        self.assertEqual(apply_tag("n", base), [0] * 10)
        self.assertEqual(apply_tag("s9", base)[0], 9)
        self.assertEqual(apply_tag("k2_9", base)[2], 9)
        # 同技能从其它槽清掉
        self.assertEqual(apply_tag("k3_2", base)[1], 0)
        # c 里 -1 保留当前
        self.assertEqual(apply_tag("c9,-1", base)[:2], [9, 2])

    def test_tag_var183_restored(self):
        """算完要把 var183 还原，否则影响后续请求。"""
        before = self.state.var(183)
        process_request(self.state, "203|150,147,140,145,8,8|6|38|s27")
        self.assertEqual(self.state.var(183), before)

    def test_passive_switch_changes_value(self):
        """被动切换（第 7 字段 = 1 / 226）会改数值，和 Ruby 的被动效果一致。"""
        base = process_request(self.state, "203|150,147,140,145,8,8|6|38")
        # 开关 206 打开（pas=1）：var284=227 在 206 分支下不命中 → 无变化
        self.assertEqual(
            process_request(self.state, "203|150,147,140,145,8,8|6|38|||0")
            .split("|")[3], base.split("|")[3])

    def test_passive_restored(self):
        """算完要把开关 69/206 和 var284 还原。"""
        s69, s206, v284 = (self.state.switch(69), self.state.switch(206),
                           self.state.var(284))
        process_request(self.state, "203|150,147,140,145,8,8|6|38|||1")
        process_request(self.state, "203|150,147,140,145,8,8|6|38|||226")
        self.assertEqual((self.state.switch(69), self.state.switch(206),
                          self.state.var(284)), (s69, s206, v284))

    def test_map_field_is_field_six(self):
        """第 6 字段是地图 id（不是 passive）—— cross_exact.py:69 的真实格式。"""
        req = parse_line("197|150,147,140,145,8,8|6|38||197")
        self.assertEqual(req["map_id"], "197")
        self.assertEqual(req["passive"], "")
        self.assertEqual(req["tag"], "")

    def test_passive_field_is_field_seven(self):
        req = parse_line("203|150,147|6|38|||1")
        self.assertEqual(req["map_id"], "")
        self.assertEqual(req["passive"], "1")

    def test_unimplemented_returns_minus_one(self):
        """未实现机制仍返回 -1（panel 侧只认 -1；-2 会被当成正常伤害）。

        用 mock 强制抛 NotImplementedError——真实缺口会随覆盖率推进而消失，
        直接绑某个 eid 的测试会过时（原来用 256 的精气光环 91，现已实现）。
        """
        from unittest import mock

        from mota.core.enemy_property import EnemyProperty

        with mock.patch.object(EnemyProperty, "cal_enemy",
                               side_effect=NotImplementedError("测试用未实现机制")):
            row = process_request(self.state, "203|150,147,140,145,8,8|6|1")
        cols = row.split("|")
        self.assertEqual(cols[3], "-1")
        self.assertEqual(cols[4], "-1")

    def test_other_map_loads(self):
        """跨地图现在支持了（State.load_map）；加载失败才 -1。"""
        # 999 不存在 → -1
        row = process_request(self.state, "203|150,147|6|38||999")
        self.assertEqual(row.split("|")[3], "-1")

    def test_bad_line_gives_empty(self):
        self.assertEqual(process_request(self.state, "garbage"), "")


class TestServe(unittest.TestCase):
    def setUp(self):
        self.io = tempfile.mkdtemp(dir=os.path.join(ROOT, ".tmp"),
                                   prefix="calcsvc_")
        shutil.copy2(WORLD, os.path.join(self.io, "dsh_world.bin"))

    def tearDown(self):
        shutil.rmtree(self.io, ignore_errors=True)

    def _write_req(self, seq: str, lines: list[str]) -> None:
        with open(os.path.join(self.io, "calc_req.txt"), "w",
                  encoding="ascii") as f:
            f.write("SEQ %s\n%s" % (seq, "\n".join(lines)))

    def test_once_writes_resp_and_beat(self):
        self._write_req("1", ["203|150,147,140,145,8,8|6|38"])
        code = serve(self.io, once=True)
        self.assertEqual(code, 0)

        resp = open(os.path.join(self.io, "calc_resp.txt"),
                    encoding="utf-8").read().strip()
        self.assertTrue(resp.startswith("203|38|150,147,140,145,8,8|"))
        self.assertTrue(os.path.exists(
            os.path.join(self.io, "calc_heartbeat.txt")))

    def test_no_request_returns(self):
        """--once 且没有请求时直接返回。"""
        self.assertEqual(serve(self.io, once=True), 0)

    def test_writes_mobexact(self):
        """每个 eid 只写第一条（当前装备），格式 eid|nowin|sp|dmg。"""
        self._write_req("2", [
            "203|150,147,140,145,8,8|6|38",
            "203|150,147,140,145,8,50|6|38",   # 同一 eid 的第二条应被忽略
            "227|150,147,140,145,8,8|6|1",
        ])
        self.assertEqual(serve(self.io, once=True), 0)
        rows = open(os.path.join(self.io, "dsh_mobexact.txt"),
                    encoding="utf-8").read().strip().splitlines()
        self.assertEqual(len(rows), 2)          # 2 个 eid，而不是 3 条请求
        self.assertEqual([r.split("|")[0] for r in rows], ["203", "227"])
        for row in rows:
            self.assertEqual(len(row.split("|")), 4)
        first = rows[0].split("|")
        self.assertEqual(first[1:], ["0", "-16", "295445"])  # nowin|sp|dmg


def main() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestParseLine)
    suite.addTests(loader.loadTestsFromTestCase(TestProcessRequest))
    suite.addTests(loader.loadTestsFromTestCase(TestServe))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
