p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

helper = '''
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
    HWND_BOTTOM = 1
    flags = 0x0001 | 0x0010  # NOSIZE | NOACTIVATE
    for hwnd, pid2, x, y, w, h in _rgss_windows():
        if pid2 != calc_pid:
            continue
        user32.SetWindowPos(hwnd, HWND_BOTTOM, g[2], g[3], g[4], g[5], flags)
        user32.SetWindowPos(hwnd, g[0], 0, 0, 0, 0, 0x0002 | 0x0010)  # place BEHIND game

'''
anchor = 'def _hide_windows('
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """def ensure():
    p = pid()
    if p:
        try:
            _hide_windows(p, tries=60)
        except Exception:
            pass"""
new = """def ensure():
    p = pid()
    if p:
        try:
            _hide_windows(p, tries=3)
            _park_behind(p)
        except Exception:
            pass"""
assert old in s, 'ensure block missing'
s = s.replace(old, new, 1)

open(p, 'w', encoding='utf-8').write(s)
print('park behind game window')
