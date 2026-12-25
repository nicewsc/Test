"""管理常驻计算服务（纯 Python：`mota.core.calc_service`）。

历史：2026-11 ~ 2026-12-10 用的是「第二个游戏实例 + CALC 脚本」
（`helper/calc/Game.exe`）；2026-12-10 面板切到 core 服务，2026-12-25 把那条路
整个删掉（窗口隐藏 / 优先级 / 挂起 / 进程恢复等 Ruby 专属代码一并移除）。
"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'
PIDFILE = os.path.join(IO, 'calc_server.pid')
BEAT = os.path.join(IO, 'calc_heartbeat.txt')
RESP = os.path.join(IO, 'calc_resp.txt')

MAX_IDLE = 120.0        # 心跳超过这个秒数没更新，视为卡死


def _alive(pid):
    try:
        out = subprocess.check_output(['tasklist', '/FI', 'PID eq %d' % pid],
                                      stderr=subprocess.DEVNULL,
                                      creationflags=0x08000000)
        return str(pid).encode() in out
    except Exception:
        return False


def pid():
    try:
        with open(PIDFILE, 'r', encoding='ascii') as f:
            return int(f.read().strip())
    except Exception:
        return None


def beat_age():
    try:
        return time.time() - os.path.getmtime(BEAT)
    except Exception:
        return 99999.0


def healthy():
    p = pid()
    if not p or not _alive(p):
        return False
    return beat_age() < MAX_IDLE


def ensure():
    p = pid()
    if healthy():
        return p
    return start()


def _log(msg):
    try:
        with open(os.path.join(IO, 'calc_log.txt'), 'a', encoding='utf-8') as f:
            f.write(str(msg) + '\n')
    except OSError:
        pass


CACHE_SCHEMA = 'V4'
CACHE_MAX_BYTES = 16 * 1024 * 1024
CACHE_KEEP_LINES = 60000


def _cache_guard():
    """缓存自愈：坏行过多 / schema 不符 / 过大时清理（先备份）。"""
    path = os.path.join(IO, 'calc_cache.txt')
    if not os.path.exists(path):
        return
    try:
        size = os.path.getsize(path)
        good, bad = [], 0
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.rstrip('\n')
                if not line:
                    continue
                parts = line.split('|')
                if len(parts) >= 8 and parts[0] == CACHE_SCHEMA and parts[-1].strip().lstrip('-').isdigit():
                    good.append(line)
                else:
                    bad += 1
        total = len(good) + bad
        need = (bad > max(50, total // 10)) or size > CACHE_MAX_BYTES
        if need:
            try:
                os.replace(path, path + '.bak')
            except OSError:
                pass
            with open(path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(good[-CACHE_KEEP_LINES:]))
            _log('cache guard: kept %d, dropped %d (size %.1fMB)'
                 % (len(good), bad, size / 1048576.0))
    except OSError:
        pass


def _repo_root():
    # mota/panel -> mota -> 仓库根（core 服务要用 -m mota.core.calc_service，cwd 必须是根）
    return os.path.dirname(os.path.dirname(HERE))


def start():
    stop()
    os.makedirs(IO, exist_ok=True)
    try:
        _cache_guard()
    except Exception:
        pass
    env = dict(os.environ)
    env['CALC_IO'] = IO
    p = subprocess.Popen(
        [sys.executable, '-m', 'mota.core.calc_service', '--io', IO],
        cwd=_repo_root(), env=env)
    try:
        with open(PIDFILE, 'w') as f:
            f.write(str(p.pid))
    except OSError:
        pass
    return p.pid


def stop():
    p = pid()
    if p and _alive(p):
        try:
            subprocess.run(['taskkill', '/PID', str(p), '/F'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=0x08000000)
        except Exception:
            pass
    for f in (PIDFILE, BEAT):
        try:
            os.remove(f)
        except OSError:
            pass


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stop':
        stop()
        print('stopped')
    elif len(sys.argv) > 1 and sys.argv[1] == 'status':
        print('healthy' if healthy() else 'unhealthy', 'beat_age=%.1f' % beat_age())
    else:
        print('pid', ensure())
