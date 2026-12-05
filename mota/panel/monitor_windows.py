"""监视 Game.exe 窗口的显示/隐藏，记录窗口类名，抓「一闪而过」的框。"""
import ctypes
import ctypes.wintypes as wt
import os
import time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'window_watch.log')
DURATION = 300

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)


def pid_of(hwnd):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def image_name(pid):
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ''
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return buf.value
    finally:
        kernel32.CloseHandle(h)
    return ''


def snapshot():
    out = {}

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = pid_of(hwnd)
        if not pid:
            return True
        exe = image_name(pid)
        if exe.lower().endswith('explorer.exe'):
            return True
        rect = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if w < 50 or h < 50:
            return True
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, title, 256)
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, 256)
        out[hwnd] = (pid, exe, title.value, w, h, cls.value)
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return out


def fmt(tag, hwnd, info):
    if info is None:
        return '%s %s hwnd=%s\n' % (time.strftime('%H:%M:%S'), tag, hwnd)
    pid, exe, title, w, h, cls = info
    return ('%s %s pid=%s w=%s h=%s cls=%s title=%s\n'
            % (time.strftime('%H:%M:%S'), tag, pid, w, h, cls, title))


def main():
    start = time.time()
    seen = snapshot()
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('=== monitor start %s ===\n' % time.strftime('%H:%M:%S'))
        for hwnd, info in seen.items():
            f.write(fmt('PRE', hwnd, info))
    while time.time() - start < DURATION:
        cur = snapshot()
        with open(LOG, 'a', encoding='utf-8') as f:
            for hwnd, info in cur.items():
                if hwnd not in seen:
                    f.write(fmt('APPEAR', hwnd, info))
            for hwnd, info in seen.items():
                if hwnd not in cur:
                    f.write(fmt('GONE', hwnd, info))
        seen = cur
        time.sleep(0.12)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('=== monitor end ===\n')


if __name__ == '__main__':
    main()
