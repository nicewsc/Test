p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

helper = '''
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

'''
anchor = 'def _hide_windows('
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

# ensure：优先透明化
old = """    if p:
        try:
            _hide_windows(p, tries=3)
        except Exception:
            pass"""
new = """    if p:
        try:
            if not _transparent(p):
                _hide_windows(p, tries=3)
        except Exception:
            pass"""
assert old in s, 'ensure hide block missing'
s = s.replace(old, new, 1)

# start：启动后透明化
old2 = """    try:
        _hide_windows(p.pid)
    except Exception:
        pass"""
new2 = """    try:
        if not _transparent(p.pid):
            _hide_windows(p.pid)
    except Exception:
        pass"""
assert old2 in s, 'start hide block missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('layered transparent window')
