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
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _write_bat(path, lines):
    """按 GBK 写 bat；某行有 GBK 编不了的字符就报错中止，不静默写成 ?。"""
    data = []
    for no, line in enumerate(lines, 1):
        try:
            data.append(line.encode('gbk'))
        except UnicodeEncodeError as exc:
            bad = line[exc.start:exc.end]
            # 控制台本身也可能不是 UTF-8：报错信息只打 ASCII 转义，避免再抛一次
            safe = line.encode('gbk', 'backslashreplace').decode('gbk')
            print('ERROR: bat 第 %d 行含 GBK 无法编码的字符：%s' % (no, ascii(bad)))
            print('       %s' % safe.rstrip('\r\n'))
            print('请把路径改成纯中文/ASCII（避开 GBK 以外的字符）后重试。')
            return False
    with open(path, 'wb') as f:
        for row in data:
            f.write(row)
    return True


def preflight():
    """部署前自检：把「缺依赖」变成开工前的明确提示，而不是中途报错。"""
    ok = True
    print('== 环境自检 ==')
    print('python  :', sys.version.split()[0])

    # tkinter（外置面板窗口需要；很多精简版 Python 没带）
    try:
        import tkinter  # noqa: F401
        print('tkinter : OK')
    except Exception as exc:
        ok = False
        print('tkinter : 缺失（%s）' % exc)
        print('          装 Python 时勾选 tcl/tk，或改用带 tkinter 的官方安装包')

    # rubymarshal（注入脚本需要；没装就只能用 Ruby 构建器）
    try:
        import rubymarshal  # noqa: F401
        print('rubymarshal : OK')
    except Exception:
        ok = False
        print('rubymarshal : 缺失')
        print('          注入脚本依赖它，部署无法继续。两条路：')
        print('            a) pip install rubymarshal')
        print('            b) 用 mota/_backup/dsh_build.rb 手动注入（需要本机有 ruby）')

    # 便携 ruby（构建器用）
    ruby = os.path.join(HERE, '..', '_tools', 'ruby',
                        'rubyinstaller-3.3.6-1-x64', 'bin', 'ruby.exe')
    if os.path.exists(ruby):
        print('ruby    : OK（%s）' % os.path.normpath(ruby))
    else:
        print('ruby    : 未找到（可用系统 ruby，或忽略——只在用构建器时需要）')

    print('== 自检%s ==' % ('通过' if ok else '未通过（见上）'))
    return ok


def main():
    if len(sys.argv) >= 2 and sys.argv[1] in ('--check', '-c'):
        return 0 if preflight() else 1
    if not preflight():
        print('')
        print('依赖不齐，先按上面的提示处理，再运行部署。')
        return 1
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

    new_cfg = {
        'game_dir': game,
        'io_dir': io_dir,
        'calc_dir': calc_dir,
        'data_dir': io_dir,
    }
    cfg_path = os.path.join(HERE, 'config.json')
    if os.path.exists(cfg_path):
        # 已有配置只更新这四个键，其它手改的键原样保留；写之前先备份
        try:
            with open(cfg_path, encoding='utf-8') as f:
                cfg = json.load(f)
            if not isinstance(cfg, dict):
                raise ValueError('顶层不是 JSON 对象')
        except Exception as exc:
            print('读取已有 config.json 失败，未改动原文件：%s' % exc)
            return 1
        shutil.copy2(cfg_path, cfg_path + '.bak')
        cfg.update(new_cfg)
    else:
        cfg = new_cfg
    with open(cfg_path, 'w', encoding='utf-8') as f:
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

    pyw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    if not os.path.exists(pyw):
        pyw = sys.executable
    bat = os.path.join(game, '启动面板.bat')
    lines = ['@echo off\r\n']
    for name, val in (('DSH_GAME_DIR', game), ('DSH_IO_DIR', io_dir),
                      ('DSH_CALC_DIR', calc_dir)):
        # set "VAR=值" 的引号形式能挡住 & 等特殊字符；% 仍会被 cmd 展开，先写成 %%
        lines.append('set "%s=%s"\r\n' % (name, val.replace('%', '%%')))
    lines.append('cd /d "%s"\r\n' % HERE.replace('%', '%%'))
    lines.append('start "" "%s" "%s"\r\n'
                 % (pyw.replace('%', '%%'),
                    os.path.join(HERE, 'helper_host.py').replace('%', '%%')))
    if not _write_bat(bat, lines):
        return 1
    print('已生成启动脚本：', bat)

    bat2 = os.path.join(game, '导出数据.bat')
    lines2 = [
        '@echo off\r\n',
        'cd /d "%s"\r\n' % HERE.replace('%', '%%'),
        '"%s" export_data.py --to "%%~dp0mota-export"\r\n'
        % sys.executable.replace('%', '%%'),
        'pause\r\n',
    ]
    if not _write_bat(bat2, lines2):
        return 1
    print('已生成导出脚本：', bat2)

    print('')
    print('完成。接下来：')
    print('  1. 双击「启动面板.bat」')
    print('  2. 打开游戏读档')
    print('  3. 面板会随游戏自动出现')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
