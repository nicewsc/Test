"""助手托管：游戏运行时自动拉起 live.py / gear_watch.py，游戏退出后自动停止。

用法（无窗口）：
    pythonw helper_host.py
或前台调试：
    python helper_host.py
"""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
import paths
GAME_DIR = paths.game_dir()
PY = sys.executable
PYW = os.path.join(os.path.dirname(PY), 'pythonw.exe')
if not os.path.exists(PYW):
    PYW = PY

LOCK = os.path.join(HERE, 'helper_host.lock')
LOG = os.path.join(HERE, 'helper_host.log')

CHILDREN = [
    ['live.py', '--loop'],
    ['gear_watch.py'],
    ['overlay.py'],
]

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def log(msg):
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write('%s %s\n' % (time.strftime('%H:%M:%S'), msg))
    except OSError:
        pass


def game_running():
    """检查是否有路径在 GAME_DIR 下的 Game.exe 在运行。"""
    try:
        psapi = ctypes.windll.psapi
        kernel32 = ctypes.windll.kernel32
        arr = (wt.DWORD * 4096)()
        need = wt.DWORD()
        if not psapi.EnumProcesses(ctypes.byref(arr), ctypes.sizeof(arr), ctypes.byref(need)):
            return False
        n = need.value // ctypes.sizeof(wt.DWORD)
        target = os.path.normcase(os.path.join(GAME_DIR, 'Game.exe'))
        for i in range(n):
            pid = arr[i]
            if not pid:
                continue
            h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not h:
                continue
            try:
                buf = ctypes.create_unicode_buffer(1024)
                size = wt.DWORD(1024)
                if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                    if os.path.normcase(buf.value) == target:
                        return True
            finally:
                kernel32.CloseHandle(h)
    except Exception:
        return False
    return False



PID_FILE = os.path.join(HERE, 'helper_children.json')


def _kill_pid(pid):
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x0001, False, int(pid))
        if h:
            ctypes.windll.kernel32.TerminateProcess(h, 1)
            ctypes.windll.kernel32.CloseHandle(h)
    except Exception:
        pass


def kill_orphans():
    import json
    try:
        pids = json.load(open(PID_FILE, encoding='utf-8')) or []
    except Exception:
        return
    for pid in pids:
        _kill_pid(pid)
    try:
        os.remove(PID_FILE)
    except OSError:
        pass


def save_children(procs):
    import json
    try:
        json.dump([p.pid for p in procs], open(PID_FILE, 'w', encoding='utf-8'))
    except Exception:
        pass



def set_game_priority():
    """把玩家游戏进程设为高于正常（每次检测到游戏时调用）。"""
    try:
        _exe = os.path.join(GAME_DIR, 'Game.exe')
        ps = ("Get-Process Game -ErrorAction SilentlyContinue | "
              "Where-Object { $_.Path -eq '%s' } | "
              "ForEach-Object { $_.PriorityClass = 'AboveNormal' }" % _exe)
        subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=10, creationflags=0x08000000)
    except Exception:
        pass


def start_children():
    procs = []
    for args in CHILDREN:
        try:
            p = subprocess.Popen([PYW] + args, cwd=HERE,
                                 creationflags=0x08000000)  # CREATE_NO_WINDOW
            procs.append(p)
            save_children(procs)
            log('started %s pid=%d' % (args[0], p.pid))
        except Exception as exc:
            log('start failed %s: %s' % (args[0], exc))
    return procs


def stop_calc():
    try:
        subprocess.run([PY, 'calc_server.py', 'stop'], cwd=HERE, timeout=15,
                       creationflags=0x08000000)
        log('calc server stopped')
    except Exception as exc:
        log('calc stop failed: %s' % exc)


def stop_children(procs):
    for p in procs:
        try:
            if p.poll() is None:
                p.terminate()
                log('stopped pid=%d' % p.pid)
        except Exception:
            pass


def acquire():
    if os.path.exists(LOCK):
        try:
            old = int(open(LOCK).read().strip())
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, old)
            if h:
                ctypes.windll.kernel32.CloseHandle(h)
                return False
        except Exception:
            pass
    with open(LOCK, 'w') as f:
        f.write(str(os.getpid()))
    return True


def release():
    try:
        os.remove(LOCK)
    except OSError:
        pass



IME_CLASS_HINTS = ('QQPinyinStatusWndTSF', 'SogouPyStatusWnd', 'InputIndicatorWnd')


def hide_ime_status():
    """隐藏输入法状态提示窗（不影响输入法本身）。"""
    try:
        user32 = ctypes.windll.user32
        EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
        targets = []

        def cb(hwnd, _):
            if not user32.IsWindowVisible(hwnd):
                return True
            cls = ctypes.create_unicode_buffer(128)
            user32.GetClassNameW(hwnd, cls, 128)
            if cls.value in IME_CLASS_HINTS:
                targets.append(hwnd)
            return True

        user32.EnumWindows(EnumProc(cb), 0)
        for hwnd in targets:
            user32.ShowWindow(hwnd, 0)  # SW_HIDE
    except Exception:
        pass


def ime_thread():
    while True:
        hide_ime_status()
        time.sleep(0.15)



HOTKEY_IO = os.environ.get('DSH_IO_DIR') or r'C:\Users\wsc\Desktop\MagicTower\helper\io'
LOCK_FLAG = os.path.join(HOTKEY_IO, 'lock_first.flag')


def toggle_lock():
    try:
        if os.path.exists(LOCK_FLAG):
            os.remove(LOCK_FLAG)
            log('hotkey: lock first OFF')
        else:
            open(LOCK_FLAG, 'w').write('1')
            log('hotkey: lock first ON')
    except Exception as exc:
        log('hotkey toggle failed: %s' % exc)


def hotkey_thread():
    try:
        user32 = ctypes.windll.user32
        MOD_ALT = 0x0001
        MOD_CONTROL = 0x0002
        MOD_NOREPEAT = 0x4000
        VK_L = 0x78
        if not user32.RegisterHotKey(None, 1, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_L):
            log('hotkey register failed')
            return
        log('hotkey Ctrl+Alt+F9 registered')
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312:
                toggle_lock()
    except Exception as exc:
        log('hotkey thread failed: %s' % exc)


def main():
    if not acquire():
        log('another host running, exit')
        return 0
    log('host started')
    import threading
    threading.Thread(target=hotkey_thread, daemon=True).start()
    # 输入法状态窗隐藏已按用户要求移除
    kill_orphans()
    try:
        ps = ("Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
              "Where-Object { $_.CommandLine -match 'live\.py|gear_watch\.py|overlay\.py' } | "
              "Stop-Process -Force -ErrorAction SilentlyContinue")
        subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=20, creationflags=0x08000000)
        log('stale children cleaned')
    except Exception:
        pass
    procs = []
    last_seen = 0.0
    play_only = os.path.join(HOTKEY_IO, 'play_only.flag')
    try:
        while True:
            if os.path.exists(play_only):
                if procs:
                    stop_children(procs)
                    stop_calc()
                    procs = []
                    log('play_only: children stopped')
                time.sleep(3)
                continue
            if game_running():
                set_game_priority()
                last_seen = time.time()
                alive = sum(1 for p in procs if p.poll() is None)
                if alive < len(CHILDREN):
                    stop_children(procs)
                    procs = start_children()
            else:
                if procs and time.time() - last_seen > 30:
                    stop_children(procs)
                    stop_calc()
                    procs = []
                    log('game closed, children stopped')
            time.sleep(3)
    except KeyboardInterrupt:
        pass
    finally:
        stop_children(procs)
        # 计算器不归 procs 管，关掉 host 后必须单独停，否则 helper\calc\Game.exe 会残留后台
        try:
            stop_calc()
        except Exception:
            pass
        release()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
