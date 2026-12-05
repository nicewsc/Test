"""高频记录前台窗口变化，抓「闪一下」的元凶。"""
import ctypes
import ctypes.wintypes as wt
import os
import time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'foreground_watch.log')
DURATION = 240

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32


def info(hwnd):
    if not hwnd:
        return None
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    rect = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    title = ctypes.create_unicode_buffer(128)
    user32.GetWindowTextW(hwnd, title, 128)
    cls = ctypes.create_unicode_buffer(128)
    user32.GetClassNameW(hwnd, cls, 128)
    return (hwnd, pid.value, rect.left, rect.top,
            rect.right - rect.left, rect.bottom - rect.top, cls.value, title.value)


def main():
    start = time.time()
    last = info(user32.GetForegroundWindow())
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('=== foreground watch %s ===\n' % time.strftime('%H:%M:%S'))
        if last:
            f.write('%s INIT hwnd=%s pid=%s pos=%s,%s size=%sx%s cls=%s title=%s\n'
                    % (time.strftime('%H:%M:%S'), last[0], last[1], last[2], last[3], last[4], last[5], last[6], last[7]))
    while time.time() - start < DURATION:
        cur = info(user32.GetForegroundWindow())
        if cur and (last is None or cur[0] != last[0]):
            with open(LOG, 'a', encoding='utf-8') as f:
                f.write('%s FG hwnd=%s pid=%s pos=%s,%s size=%sx%s cls=%s title=%s\n'
                        % (time.strftime('%H:%M:%S'), cur[0], cur[1], cur[2], cur[3], cur[4], cur[5], cur[6], cur[7]))
        last = cur
        time.sleep(0.01)


if __name__ == '__main__':
    main()
