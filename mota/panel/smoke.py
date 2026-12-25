"""改动后的一键冒烟检查：源码 → 注入产物 → 计算服务 → 实跑一轮。

用法：
    python smoke.py            # 全套
    python smoke.py --quick    # 只查源码 BOM 与产物，不启动计算、不刷新

退出码 0 = 全过；1 = 有 FAIL。
（2026-12-25 起计算服务是纯 Python 的 mota.core.calc_service，不再有「计算副本」。）
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FAIL = []
WARN = []


def ok(msg):
    print('  OK    ' + msg)


def bad(msg):
    print('  FAIL  ' + msg)
    FAIL.append(msg)


def warn(msg, record=True):
    print('  WARN  ' + msg)
    if record:
        WARN.append(msg)


def find_ruby():
    local = os.path.normpath(os.path.join(
        HERE, '..', '_tools', 'ruby', 'rubyinstaller-3.3.6-1-x64', 'bin', 'ruby.exe'))
    if os.path.exists(local):
        return local
    return 'ruby'


def check_bom():
    print('== 1. 源码 BOM ==')
    files = [
        os.path.join(HERE, '..', '_archive', 'inject_state5.py'),
        os.path.join(HERE, 'gear_calc.py'),
        os.path.join(HERE, 'live.py'),
        os.path.join(HERE, 'calc_server.py'),
        os.path.join(HERE, 'ingame.py'),
    ]
    for p in files:
        p = os.path.normpath(p)
        name = os.path.basename(p)
        try:
            with open(p, 'rb') as f:
                head = f.read(3)
        except OSError:
            warn('读不到 ' + p)
            continue
        if head == b'\xef\xbb\xbf':
            bad('%s 带 UTF-8 BOM（Ruby 1.8 会直接语法错误）' % name)
        else:
            ok(name)


def check_build():
    print('== 2. 注入产物 ==')
    try:
        import paths
        game = paths.game_dir()
    except Exception as exc:
        warn('拿不到游戏目录（%s），跳过产物检查' % exc)
        return
    gs = os.path.join(game, 'Data', 'Scripts.rxdata')
    if not os.path.exists(gs):
        bad('缺少 ' + gs)
        return
    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
        from mota.core.adapters.rxdata import read_rxdata
        data = read_rxdata(gs)
        ids = [str(e[0]) for e in data if e and e[0]]
    except Exception as exc:
        warn('读取 Scripts.rxdata 失败（%s），跳过产物检查' % exc)
        return
    if '99990001' in ids:
        ok('游戏脚本含状态导出')
    else:
        bad('游戏脚本里没有状态导出（99990001）')
    ok('条目数 game=%d' % len(ids))


def check_calc():
    print('== 3. 计算服务（mota.core.calc_service） ==')
    try:
        import calc_server
    except Exception as exc:
        bad('导入 calc_server 失败：%s' % exc)
        return None
    try:
        calc_server.stop()
    except Exception:
        pass
    try:
        pid = calc_server.start()
    except Exception as exc:
        bad('启动计算服务失败：%s' % exc)
        return None
    beat = os.path.join(calc_server.IO, 'calc_heartbeat.txt')
    t0 = time.time()
    alive = False
    while time.time() - t0 < 25:
        time.sleep(1)
        try:
            fresh = (time.time() - os.path.getmtime(beat)) < 15
        except OSError:
            fresh = False
        if fresh and calc_server.healthy():
            alive = True
            break
        try:
            if not calc_server._alive(pid):
                break
        except Exception:
            pass
    if alive:
        ok('pid=%s 心跳正常' % pid)
        return calc_server
    bad('计算服务没有起来（心跳缺失或进程已退出）—— 先看 core_calc_log.txt 末尾')
    return None


def check_refresh():
    print('== 4. 实跑一轮刷新 ==')
    try:
        import gear_calc
        import live
    except Exception as exc:
        bad('导入 gear_calc/live 失败：%s' % exc)
        return
    # 游戏没开时求值请求送不到游戏，每只怪都要等到超时，耗时偏高是正常的
    state = os.path.join(gear_calc.IO, '..', '..', 'dsh_state.json')
    try:
        game_live = (time.time() - os.path.getmtime(state)) < 60
    except OSError:
        game_live = False
    if not game_live:
        warn('游戏未运行：求值会超时，刷新耗时会明显偏高（属正常）')
    last_full = os.path.join(gear_calc.IO, 'last_full.json')
    try:
        os.remove(last_full)
    except OSError:
        pass
    t0 = time.time()
    rows = []
    # 后台 gear_watch 也在定时刷新，抢锁时 refresh 会返回空 —— 重试几次再判定
    for _try in range(4):
        try:
            rows = gear_calc.refresh(quiet=True) or []
        except Exception as exc:
            bad('refresh 抛异常：%s' % exc)
            return
        if rows:
            break
        time.sleep(6)
    dt = time.time() - t0
    n = len(rows or [])
    gear = os.path.join(gear_calc.IO, 'dsh_gear.txt')
    try:
        gear_lines = [x for x in open(gear, encoding='utf-8', errors='replace').read().splitlines() if x.strip()]
    except OSError:
        gear_lines = []
    mobcur = os.path.join(gear_calc.IO, 'dsh_mobcur.txt')
    try:
        mob_lines = [x for x in open(mobcur, encoding='utf-8', errors='replace').read().splitlines() if x.strip()]
    except OSError:
        mob_lines = []
    if n > 0 and gear_lines:
        ok('rows=%d 用时 %.1fs' % (n, dt))
    elif not mob_lines:
        warn('rows=0，但这张图没有红字怪（可能真的没有可达怪）')
    else:
        bad('rows=0 但图上有 %d 只红字怪 —— 计算链路有问题' % len(mob_lines))
    # 计算日志里不该有数据加载错误
    log = os.path.join(gear_calc.IO, 'calc_log.txt')
    try:
        tail = open(log, encoding='utf-8', errors='replace').read()[-4000:]
    except OSError:
        tail = ''
    if 'DATA ' in tail:
        bad('calc_log 里有数据加载错误（DATA ...）')
    for line in gear_lines[:3]:
        print('        ' + line)


def main():
    quick = '--quick' in sys.argv
    print('冒烟检查  ' + time.strftime('%Y-%m-%d %H:%M:%S'))
    check_bom()
    check_build()
    if not quick:
        svc = check_calc()
        if svc is not None:
            check_refresh()
            try:
                svc.stop()
            except Exception:
                pass
    print('')
    print('== 结果 ==')
    if FAIL:
        for m in FAIL:
            print('  FAIL  ' + m)
        print('未通过：%d 项' % len(FAIL))
        return 1
    print('全过' + ('（有 %d 条提示）' % len(WARN) if WARN else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
