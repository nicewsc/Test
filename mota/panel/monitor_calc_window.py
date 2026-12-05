"""监视计算实例的窗口可见性变化（包括隐藏的窗口）。"""
import ctypes
import ctypes.wintypes as wt
import os
import time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calc_window_watch.log')
DURATION = 300

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)


def windows_of(pid):
    out = {}

    def cb(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value != pid:
            return True
        rect = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        title = ctypes.create_unicode_buffer(128)
        user32.GetWindowTextW(hwnd, title, 128)
        cls = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, cls, 128)
        out[hwnd] = (bool(user32.IsWindowVisible(hwnd)),
                     rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top,
                     cls.value, title.value)
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return out


def pid():
    try:
        import paths
        return int(open(os.path.join(paths.io_dir(), 'calc_server.pid')).read().strip())
    except Exception:
        return 0


def main():
    p = pid()
    start = time.time()
    prev = windows_of(p)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('=== calc window watch pid=%s %s ===\n' % (p, time.strftime('%H:%M:%S')))
        for hwnd, info in prev.items():
            f.write('%s INIT hwnd=%s vis=%s pos=%s,%s size=%sx%s cls=%s\n'
                    % (time.strftime('%H:%M:%S'), hwnd, info[0], info[1], info[2], info[3], info[4], info[5]))
    while time.time() - start < DURATION:
        cur = windows_of(p)
        with open(LOG, 'a', encoding='utf-8') as f:
            for hwnd, info in cur.items():
                old = prev.get(hwnd)
                if old is None:
                    f.write('%s NEW  hwnd=%s vis=%s pos=%s,%s size=%sx%s cls=%s\n'
                            % (time.strftime('%H:%M:%S'), hwnd, info[0], info[1], info[2], info[3], info[4], info[5]))
                elif old[:5] != info[:5]:
                    f.write('%s CHG  hwnd=%s vis=%s pos=%s,%s size=%sx%s (was vis=%s pos=%s,%s size=%sx%s)\n'
                            % (time.strftime('%H:%M:%S'), hwnd, info[0], info[1], info[2], info[3], info[4],
                               old[0], old[1], old[2], old[3], old[4]))
            for hwnd, info in prev.items():
                if hwnd not in cur:
                    f.write('%s DEL  hwnd=%s\n' % (time.strftime('%H:%M:%S'), hwnd))
        prev = cur
        time.sleep(0.1)


if __name__ == '__main__':
    main()
