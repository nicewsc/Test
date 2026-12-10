"""管理常驻计算实例（启动、健康检查、看门狗重启）。"""

import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'
CALC_EXE = os.environ.get('DSH_CALC_EXE') or r'C:\Users\wsc\Desktop\MagicTower\helper\calc\Game.exe'
PIDFILE = os.path.join(IO, 'calc_server.pid')
BEAT = os.path.join(IO, 'calc_heartbeat.txt')
RESP = os.path.join(IO, 'calc_resp.txt')

MAX_IDLE = 120.0        # 心跳超过这个秒数没更新，视为卡死（原来 1800 太久）
                        # Ruby CALC 每轮都写心跳（idle/busy），120 秒足够判定；
                        # 若以后切到 core 服务，需先让它在空闲时也写心跳，否则会被误判重启
_DESK = [None]


def _alive(pid):
    try:
        out = subprocess.check_output(['tasklist', '/FI', 'PID eq %d' % pid],
                                      stderr=subprocess.DEVNULL,
                                      creationflags=0x08000000)
        return str(pid).encode() in out
    except Exception:
        return False





def _rgss_windows(exe_filter=None, exclude_pid=None):
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    out = []
    Proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _):
        p2 = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p2))
        if exclude_pid and p2.value == exclude_pid:
            return True
        cls = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, cls, 64)
        if cls.value != 'RGSS Player':
            return True
        r = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        out.append((hwnd, p2.value, r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True

    user32.EnumWindows(Proc(cb), 0)
    return out


def _park_behind(calc_pid):
    """把计算实例窗口压到游戏窗口下面（同位置、同尺寸），不隐藏也不激活。"""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    games = [w for w in _rgss_windows(exclude_pid=calc_pid) if w[4] > 400]
    if not games:
        return
    g = games[0]
    SW_SHOWNOACTIVATE = 4
    flags = 0x0001 | 0x0010  # NOSIZE | NOACTIVATE
    for hwnd, pid2, x, y, w, h in _rgss_windows():
        if pid2 != calc_pid:
            continue
        GWL_EXSTYLE = -20
        WS_EX_NOACTIVATE = 0x08000000
        WS_EX_TOOLWINDOW = 0x00000080
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                              style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        user32.SetWindowPos(hwnd, g[0], -4000, -4000, g[4], g[5], flags)



def _transparent(pid):
    """把窗口设为分层透明（alpha=0）：窗口正常存在/渲染，但完全看不见。"""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x00080000
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_NOACTIVATE = 0x08000000
    LWA_ALPHA = 0x2
    Proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    found = []

    def cb(hwnd, _):
        p2 = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p2))
        if p2.value != pid:
            return True
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                              style | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        user32.SetLayeredWindowAttributes(hwnd, 0, 0, LWA_ALPHA)
        found.append(hwnd)
        return True

    for _ in range(40):
        found.clear()
        user32.EnumWindows(Proc(cb), 0)
        if found:
            time.sleep(0.1)
            user32.EnumWindows(Proc(cb), 0)
            return True
        time.sleep(0.1)
    return False


def _hide_windows(pid, tries=100):
    """把指定进程的所有顶层窗口隐藏。"""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    SW_HIDE = 0
    found = []

    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, lparam):
        p = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid:
            if user32.IsWindowVisible(hwnd):
                user32.ShowWindow(hwnd, SW_HIDE)
            found.append(hwnd)
        return True

    for _ in range(tries):
        found.clear()
        user32.EnumWindows(EnumWindowsProc(cb), 0)
        if found:
            time.sleep(0.2)
            user32.EnumWindows(EnumWindowsProc(cb), 0)
            return True
        time.sleep(0.1)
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


def _kill_stray():
    """杀掉 helper\\calc 下没有被记录的 Game.exe（测试残留 / 双开）。"""
    try:
        ps = ('Get-Process Game -ErrorAction SilentlyContinue | '
              'Where-Object { $_.Path -like \'*helper\\calc*\' } | '
              'Stop-Process -Force -ErrorAction SilentlyContinue')
        subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
                       creationflags=0x08000000)
    except Exception:
        pass



def _toolwindow_hide(pid):
    """把计算实例窗口设成工具窗口（不进任务栏）并隐藏。"""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    GWL_EXSTYLE = -20
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_NOACTIVATE = 0x08000000
    Proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _):
        p2 = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p2))
        if p2.value != pid:
            return True
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                              style | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        user32.ShowWindow(hwnd, 0)
        return True

    user32.EnumWindows(Proc(cb), 0)



_TRANSPARENT_PID = None
SUSP_FLAG = os.path.join(IO, 'calc_suspended.flag')


def _nt(handle, name):
    try:
        import ctypes
        fn = getattr(ctypes.windll.ntdll, name)
        fn.argtypes = [ctypes.c_void_p]
        fn.restype = ctypes.c_long
        return fn(ctypes.c_void_p(handle)) == 0
    except Exception:
        return False


def suspend():
    p = pid()
    if not p or os.path.exists(SUSP_FLAG):
        return False
    try:
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x0800, False, p)  # PROCESS_SUSPEND_RESUME
        if not h:
            return False
        ok = _nt(h, 'NtSuspendProcess')
        ctypes.windll.kernel32.CloseHandle(h)
        if ok:
            open(SUSP_FLAG, 'w').write('1')
        return ok
    except Exception:
        return False


def resume():
    p = pid()
    try:
        import ctypes
        if p:
            h = ctypes.windll.kernel32.OpenProcess(0x0800, False, p)
            if h:
                _nt(h, 'NtResumeProcess')
                ctypes.windll.kernel32.CloseHandle(h)
        if os.path.exists(SUSP_FLAG):
            os.remove(SUSP_FLAG)
    except Exception:
        pass


LOG_MAX = 512 * 1024


def _trim_log():
    """计算日志超过 512KB 时只保留后半段。"""
    path = os.path.join(IO, 'calc_log.txt')
    try:
        if os.path.getsize(path) <= LOG_MAX:
            return
        with open(path, 'rb') as f:
            f.seek(-LOG_MAX // 2, os.SEEK_END)
            data = f.read()
        idx = data.find(b'\n')
        if idx >= 0:
            data = data[idx + 1:]
        with open(path, 'wb') as f:
            f.write(data)
    except OSError:
        pass


def ensure():
    # core 引擎（纯 Python calc_service）不需要：
    #   · _trim_log：core 写的是 core_calc_log.txt，不碰 calc_log.txt
    #   · resume：那是 Ruby Game.exe 的暂停/恢复
    #   · _transparent / _hide_windows：core 没有窗口
    # 只保留 pid / healthy / start 三步。
    _engine = _calc_engine()
    if _engine != 'core':
        _trim_log()
        resume()
    p = pid()
    if p and _engine != 'core':
        global _TRANSPARENT_PID
        if _TRANSPARENT_PID != p:
            try:
                if _transparent(p):
                    _TRANSPARENT_PID = p
                else:
                    _hide_windows(p, tries=3)
                    _TRANSPARENT_PID = p
            except Exception:
                pass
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
# 阈值与计算端自己的裁剪线（16MB / 60000 行，见 calc_server2.rb.txt）保持一致，否则会白丢历史命中率。
# 2026-12-07：从 4MB 提到 16MB（原来一过 4MB 就砍到 2 万行，直接从 7.5 万掉到 2 万）。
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


def _calc_engine():
    """计算引擎：ruby（默认，第二个 Game.exe）或 core（mota.core.calc_service）。"""
    return (os.environ.get('DSH_CALC_ENGINE') or 'ruby').strip().lower()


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
    _engine = _calc_engine()
    if _engine == 'core':
        # 纯 Python 服务：没有窗口，不需要隐藏/优先级/亲和
        p = subprocess.Popen(
            [sys.executable, '-m', 'mota.core.calc_service', '--io', IO],
            cwd=_repo_root(), env=env)
        try:
            with open(PIDFILE, 'w') as f:
                f.write(str(p.pid))
        except OSError:
            pass
        return p.pid
    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env)
    try:
        if not _transparent(p.pid):
            _hide_windows(p.pid)
    except Exception:
        pass
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x0200 | 0x0100, False, p.pid)
        if h:
            k32.SetPriorityClass(h, 0x40)  # IDLE（让游戏优先占 CPU）
            try:
                n = k32.GetActiveProcessorCount(0) or 1
                if n > 1:
                    k32.SetProcessAffinityMask(h, 1 << (n - 1))
            except Exception:
                pass
            k32.CloseHandle(h)
    except Exception:
        pass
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
    try:
        if _DESK[0]:
            import ctypes
            ctypes.windll.user32.CloseDesktop(_DESK[0])
            _DESK[0] = None
    except Exception:
        pass


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stop':
        stop()
        print('stopped')
    elif len(sys.argv) > 1 and sys.argv[1] == 'status':
        print('healthy' if healthy() else 'unhealthy', 'beat_age=%.1f' % beat_age())
    else:
        print('pid', ensure())
