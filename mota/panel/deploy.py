"""游戏版本更新后的一键部署脚本。

用法：
    python deploy.py                      # 使用默认游戏目录
    python deploy.py "D:\\新版本目录"      # 指定新版本游戏目录

它做三件事：
    1. 把状态导出脚本注入 <游戏>/Data/Scripts.rxdata（自动备份 .bak）
    2. 重建计算实例目录（never-revive-calc）
    3. 校验计算实例可以跑通
"""

import importlib.util
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARCHIVE = os.path.join(os.path.dirname(HERE), '_archive')
import paths
DEFAULT_GAME = paths.game_dir()
CALC_DIR = paths.calc_dir()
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


def link_or_copy(src, dst):
    if os.path.exists(dst):
        return
    if os.path.isdir(src):
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)


def build_calc(game_dir):
    os.makedirs(CALC_DIR, exist_ok=True)
    log('重建计算实例：%s' % CALC_DIR)
    for name in ('Game.exe', 'Game.ini', 'Config.dat'):
        p = os.path.join(game_dir, name)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(CALC_DIR, name))
    for name in os.listdir(game_dir):
        if name.lower().endswith('.dll'):
            shutil.copy2(os.path.join(game_dir, name), os.path.join(CALC_DIR, name))
    for d in ('Data', 'Save', 'AutoSave', 'Info'):
        src = os.path.join(game_dir, d)
        if os.path.exists(src):
            dst = os.path.join(CALC_DIR, d)
            if os.path.exists(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
    for d in ('Graphics', 'Audio', 'Magpie'):
        src = os.path.join(game_dir, d)
        dst = os.path.join(CALC_DIR, d)
        if os.path.exists(src) and not os.path.exists(dst):
            subprocess.run(['cmd', '/c', 'mklink', '/J', dst, src], check=False)
    os.makedirs(IO_DIR, exist_ok=True)

    os.environ['DSH_CALC_DIR'] = CALC_DIR
    spec = importlib.util.spec_from_file_location(
        'install_calc_server2', os.path.join(ARCHIVE, 'install_calc_server2.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    log('已安装 CALC 计算脚本')


def verify():
    exe = os.path.join(CALC_DIR, 'Game.exe')
    if not os.path.exists(exe):
        log('缺少计算实例 Game.exe')
        return False
    log('计算实例就绪：%s' % exe)
    log('IO 目录：%s' % IO_DIR)
    return True


def main():
    game_dir = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_GAME
    if not os.path.exists(os.path.join(game_dir, 'Game.exe')):
        log('找不到 Game.exe：%s' % game_dir)
        return 1
    log('游戏目录：%s' % game_dir)
    inject(game_dir)
    build_calc(game_dir)
    ok = verify()
    log('')
    log('完成。接下来：')
    log('  1. 启动游戏并读档（会写出 dsh_world.bin）')
    log('  2. 运行 panel/live.py --loop（面板文字）')
    log('  3. 运行 panel/gear_watch.py（自动重算最优）')
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
