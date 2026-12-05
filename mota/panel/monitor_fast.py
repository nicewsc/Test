"""5ms 轮询所有 Game.exe 窗口，记录可见性变化。"""
import ctypes
import ctypes.wintypes as wt
import os
import time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fast_win.log')
DURATION = 300

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def image_name(pid):
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ''
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(1024)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value)
    finally:
        kernel32.CloseHandle(h)
    return ''


def scan():
    out = {}

    def cb(hwnd, _):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return True
        exe = image_name(pid.value)
        if 'game' not in exe.lower():
            return True
        rect = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if w < 100 or h < 100:
            return True
        vis = bool(user32.IsWindowVisible(hwnd))
        cls = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, cls, 128)
        out[hwnd] = (pid.value, exe, vis, w, h, cls.value)
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return out


def main():
    prev = scan()
    start = time.time()
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('=== fast watch %s init=%s ===\n' % (time.strftime('%H:%M:%S'), len(prev)))
        for hwnd, info in prev.items():
            f.write('%s INIT hwnd=%s pid=%s vis=%s %sx%s cls=%s\n'
                    % (time.strftime('%H:%M:%S'), hwnd, info[0], info[2], info[3], info[4], info[5]))
    while time.time() - start < DURATION:
        cur = scan()
        changed = False
        lines = []
        for hwnd, info in cur.items():
            old = prev.get(hwnd)
            if old is None or old[2] != info[2]:
                changed = True
                lines.append('%s %s hwnd=%s pid=%s vis=%s %sx%s cls=%s'
                             % (time.strftime('%H:%M:%S'), 'NEW' if old is None else 'TOG',
                                hwnd, info[0], info[2], info[3], info[4], info[5]))
        if changed:
            with open(LOG, 'a', encoding='utf-8') as f:
                for ln in lines:
                    f.write(ln + '\n')
        prev = cur
        time.sleep(0.005)


if __name__ == '__main__':
    main()
