"""系统级窗口显示/隐藏事件记录（抓瞬时闪现）。"""
import ctypes
import ctypes.wintypes as wt
import os
import time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'win_event.log')
DURATION = 300

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
ole32 = ctypes.windll.ole32

EVENT_OBJECT_SHOW = 0x8002
EVENT_OBJECT_HIDE = 0x8003
WINEVENT_OUTOFCONTEXT = 0x0000
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

WinEventProc = ctypes.WINFUNCTYPE(
    None, wt.HANDLE, wt.DWORD, wt.HWND, wt.LONG, wt.LONG, wt.DWORD, wt.DWORD)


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
            return os.path.basename(buf.value)
    finally:
        kernel32.CloseHandle(h)
    return ''


def log_event(kind, hwnd):
    try:
        pid = pid_of(hwnd)
        if not pid:
            return
        exe = image_name(pid)
        if 'game' not in exe.lower():
            return
        rect = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if w < 100 or h < 100:
            return
        cls = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, cls, 128)
        title = ctypes.create_unicode_buffer(128)
        user32.GetWindowTextW(hwnd, title, 128)
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write('%s %s pid=%s exe=%s %sx%s cls=%s title=%s\n'
                    % (time.strftime('%H:%M:%S'), kind, pid, exe, w, h, cls.value, title.value))
    except Exception:
        pass


def cb(hook, event, hwnd, id_obj, id_child, thread, ms):
    if event == EVENT_OBJECT_SHOW:
        log_event('SHOW', hwnd)
    elif event == EVENT_OBJECT_HIDE:
        log_event('HIDE', hwnd)


def main():
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('=== win event watch %s ===\n' % time.strftime('%H:%M:%S'))
    proc = WinEventProc(cb)
    h1 = user32.SetWinEventHook(EVENT_OBJECT_SHOW, EVENT_OBJECT_SHOW, 0, proc, 0, 0,
                                WINEVENT_OUTOFCONTEXT)
    h2 = user32.SetWinEventHook(EVENT_OBJECT_HIDE, EVENT_OBJECT_HIDE, 0, proc, 0, 0,
                                WINEVENT_OUTOFCONTEXT)
    if not h1 or not h2:
        print('hook failed')
        return
    msg = wt.MSG()
    end = time.time() + DURATION
    while time.time() < end:
        while user32.PeekMessageW(ctypes.byref(msg), 0, 0, 0, 1):
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        time.sleep(0.02)
    user32.UnhookWinEvent(h1)
    user32.UnhookWinEvent(h2)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('=== end ===\n')


if __name__ == '__main__':
    main()
