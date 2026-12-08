"""CLI（M5）的测试。

只测「入口能跑通 + 输出格式对」——数值正确性由 test_scan / test_damage /
test_optimizer 守着，这里不重复。

跑法：

    python mota/core/tests/test_cli.py
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(CORE))
sys.path.insert(0, ROOT)

from mota.core.cli import load_pool, main  # noqa: E402

FIXTURES = os.path.join(HERE, "fixtures")
SAVE = os.path.join(FIXTURES, "autosave3_easy.rxdata")
WORLD = os.path.join(FIXTURES, "world_148.bin")


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestLoadPool(unittest.TestCase):
    def test_chapter_3(self):
        ids, slots = load_pool(150, chapter=3)
        self.assertEqual(slots, 6)
        self.assertIn(150, ids)
        self.assertNotIn(47, ids)     # 精灵布带是材料，已剔除

    def test_map_in_chapter_range(self):
        ids, slots = load_pool(150)   # 第三章 125~163
        self.assertEqual(slots, 6)
        self.assertIn(150, ids)

    def test_map_outside_any_pool(self):
        ids, slots = load_pool(169)   # 第四章，暂不设池
        self.assertEqual(ids, [])
        self.assertEqual(slots, 0)


class TestCli(unittest.TestCase):
    def test_single_enemy(self):
        code, out, _err = run_cli([
            "--save", SAVE, "--chapter", "3",
            "--eid", "203", "--evid", "38",
        ])
        self.assertEqual(code, 0)
        self.assertIn("地图 169", out)
        self.assertIn("装备 150,147,140,145,8,8", out)
        self.assertIn("推荐配装", out)
        # 203 的推荐应该换掉一件（42 勇气勋章）
        self.assertIn("42", out)

    def test_verbose_lists_candidates(self):
        code, out, _err = run_cli([
            "--save", SAVE, "--chapter", "3",
            "--eid", "203", "--evid", "38", "--verbose", "--top", "3",
        ])
        self.assertEqual(code, 0)
        self.assertIn("无伤=是", out)
        self.assertIn("-> dmg=", out)

    def test_no_pool_falls_back_to_current_only(self):
        """第四章没章节池时，只能算当前装备，应该显示「当前已最优」。"""
        code, out, _err = run_cli(["--save", SAVE, "--limit", "3"])
        self.assertEqual(code, 0)
        self.assertIn("无章节池", out)
        self.assertIn("当前已最优", out)

    def test_world_mode(self):
        code, out, _err = run_cli(["--world", WORLD, "--chapter", "3", "--limit", "3"])
        self.assertEqual(code, 0)
        self.assertIn("地图 148", out)

    def test_missing_world_reports_error(self):
        code, out, err = run_cli(["--world", os.path.join(FIXTURES, "no_such.bin")])
        self.assertEqual(code, 2)
        self.assertIn("找不到世界快照", err)

    def test_equips_override(self):
        code, out, _err = run_cli([
            "--save", SAVE, "--chapter", "3",
            "--equips", "150,147,140,145,8,8",
            "--eid", "203", "--evid", "38",
        ])
        self.assertEqual(code, 0)
        self.assertIn("装备 150,147,140,145,8,8", out)


def main_test() -> int:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestLoadPool)
    suite.addTests(loader.loadTestsFromTestCase(TestCli))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main_test())
