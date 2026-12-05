"""新设备一键部署：写配置 → 注入 → 重建计算实例 → 生成启动脚本。

用法（在新设备上，Python 3 已安装、游戏已拷好）：
    python setup_device.py "D:\\Games\\MagicTower"

它做的事：
    1. 在 panel/config.json 写入游戏/IO/计算目录
    2. 把状态导出脚本注入 <游戏>/Data/Scripts.rxdata
    3. 重建 <游戏>/helper/calc（含 CALC 脚本的第二个游戏实例）
    4. 生成 <游戏>/启动面板.bat（设置环境变量并后台启动 helper_host）
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    game = os.path.abspath(sys.argv[1].strip('"'))
    if not os.path.exists(os.path.join(game, 'Game.exe')):
        print('找不到 Game.exe：%s' % game)
        return 1

    io_dir = os.path.join(game, 'helper', 'io')
    calc_dir = os.path.join(game, 'helper', 'calc')
    os.makedirs(io_dir, exist_ok=True)

    cfg = {
        'game_dir': game,
        'io_dir': io_dir,
        'calc_dir': calc_dir,
        'data_dir': io_dir,
    }
    with open(os.path.join(HERE, 'config.json'), 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    print('已写配置：', cfg)

    os.environ['DSH_GAME_DIR'] = game
    os.environ['DSH_IO_DIR'] = io_dir
    os.environ['DSH_CALC_DIR'] = calc_dir
    os.environ['DSH_CALC_EXE'] = os.path.join(calc_dir, 'Game.exe')
    sys.path.insert(0, HERE)
    import deploy
    deploy.CALC_DIR = calc_dir
    deploy.IO_DIR = io_dir

    print('注入脚本…')
    deploy.inject(game)
    print('重建计算实例…')
    deploy.build_calc(game)

    pyw = sys.executable.replace('python.exe', 'pythonw.exe')
    bat = os.path.join(game, '启动面板.bat')
    with open(bat, 'w', encoding='gbk', errors='replace') as f:
        f.write('@echo off\r\n')
        f.write('set DSH_GAME_DIR=%s\r\n' % game)
        f.write('set DSH_IO_DIR=%s\r\n' % io_dir)
        f.write('set DSH_CALC_DIR=%s\r\n' % calc_dir)
        f.write('cd /d "%s"\r\n' % HERE)
        f.write('start "" "%s" "%s"\r\n' % (pyw, os.path.join(HERE, 'helper_host.py')))
    print('已生成启动脚本：', bat)

    bat2 = os.path.join(game, '导出数据.bat')
    with open(bat2, 'w', encoding='gbk', errors='replace') as f:
        f.write('@echo off\r\n')
        f.write('cd /d "%s"\r\n' % HERE)
        f.write('"%s" export_data.py --to "%%~dp0mota-export"\r\n' % sys.executable)
        f.write('pause\r\n')
    print('已生成导出脚本：', bat2)

    print('')
    print('完成。接下来：')
    print('  1. 双击「启动面板.bat」')
    print('  2. 打开游戏读档')
    print('  3. 面板会随游戏自动出现')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
