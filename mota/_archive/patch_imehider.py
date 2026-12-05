import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
s = open(p, encoding='utf-8').read()

helper = '''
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

'''
anchor = 'def main():'
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """    log('host started')
    procs = []"""
new = """    log('host started')
    import threading
    threading.Thread(target=ime_thread, daemon=True).start()
    procs = []"""
assert old in s, 'main start missing'
s = s.replace(old, new, 1)

open(p, 'w', encoding='utf-8').write(s)
print('IME hider added')
