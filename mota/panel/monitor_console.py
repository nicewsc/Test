"""监视控制台窗口的出现（抓黑框）。"""
import ctypes
import ctypes.wintypes as wt
import os
import time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'console_watch.log')
DURATION = 300
user32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def exe_of(pid):
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ''
    try:
        b = ctypes.create_unicode_buffer(1024)
        n = wt.DWORD(1024)
        if k32.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(n)):
            return os.path.basename(b.value)
    finally:
        k32.CloseHandle(h)
    return ''


def scan():
    out = {}

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        cls = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, cls, 128)
        c = cls.value
        if 'Console' not in c and 'CASCADIA' not in c and 'PseudoConsole' not in c:
            return True
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        r = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        out[hwnd] = (pid.value, exe_of(pid.value), r.right - r.left, r.bottom - r.top, c)
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return out


def main():
    prev = scan()
    end = time.time() + DURATION
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('=== console watch %s ===\n' % time.strftime('%H:%M:%S'))
    while time.time() < end:
        cur = scan()
        with open(LOG, 'a', encoding='utf-8') as f:
            for hwnd, info in cur.items():
                if hwnd not in prev:
                    f.write('%s APPEAR pid=%s exe=%s %sx%s cls=%s\n'
                            % (time.strftime('%H:%M:%S'), info[0], info[1], info[2], info[3], info[4]))
            for hwnd in prev:
                if hwnd not in cur:
                    f.write('%s GONE hwnd=%s\n' % (time.strftime('%H:%M:%S'), hwnd))
        prev = cur
        time.sleep(0.02)


if __name__ == '__main__':
    main()
