"""游戏版本更新后的一键部署脚本。

用法：
    python deploy.py                      # 使用默认游戏目录
    python deploy.py "D:\\新版本目录"      # 指定新版本游戏目录

它只做一件事：把状态导出脚本注入 <游戏>/Data/Scripts.rxdata（自动备份 .bak）。
计算早已是纯 Python 的 mota.core.calc_service（2026-12-10 切换），
不再需要「重建计算副本（第二个 Game.exe）」那一步（2026-12-25 删）。
"""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.join(os.path.dirname(HERE), '_archive')
import paths
DEFAULT_GAME = paths.game_dir()
IO_DIR = paths.io_dir()
PY = sys.executable


def log(msg):
    print(msg, flush=True)


def inject(game_dir):
    os.environ['DSH_GAME_DIR'] = game_dir
    spec = importlib.util.spec_from_file_location(
        'inject_state5', os.path.join(ARCHIVE, 'inject_state5.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    log('注入目标：%s' % mod.SCRIPTS)
    mod.main()


def verify():
    log('IO 目录：%s' % IO_DIR)
    return True


def main():
    game_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_GAME
    if not os.path.exists(os.path.join(game_dir, 'Game.exe')):
        log('找不到 Game.exe：%s' % game_dir)
        return 1
    log('游戏目录：%s' % game_dir)
    inject(game_dir)
    ok = verify()
    log('')
    log('完成。接下来：')
    log('  1. 启动游戏并读档（会写出 dsh_world.bin）')
    log('  2. 运行 panel/live.py --loop（面板文字）')
    log('  3. 运行 panel/gear_watch.py（自动重算最优）')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
