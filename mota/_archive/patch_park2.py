p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """    HWND_BOTTOM = 1
    flags = 0x0001 | 0x0010  # NOSIZE | NOACTIVATE
    for hwnd, pid2, x, y, w, h in _rgss_windows():
        if pid2 != calc_pid:
            continue
        user32.SetWindowPos(hwnd, HWND_BOTTOM, g[2], g[3], g[4], g[5], flags)
        user32.SetWindowPos(hwnd, g[0], 0, 0, 0, 0, 0x0002 | 0x0010)  # place BEHIND game"""
new = """    SW_SHOWNOACTIVATE = 4
    flags = 0x0001 | 0x0010  # NOSIZE | NOACTIVATE
    for hwnd, pid2, x, y, w, h in _rgss_windows():
        if pid2 != calc_pid:
            continue
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        user32.SetWindowPos(hwnd, g[0], g[2], g[3], g[4], g[5], flags)"""
assert old in s, 'park block missing'
s = s.replace(old, new, 1)

old2 = """    if p:
        try:
            _hide_windows(p, tries=3)
            _park_behind(p)
        except Exception:
            pass"""
new2 = """    if p:
        try:
            _park_behind(p)
        except Exception:
            pass"""
assert old2 in s, 'ensure park block missing'
s = s.replace(old2, new2, 1)

old3 = """    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env)
    try:
        _hide_windows(p.pid)"""
new3 = """    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env)
    try:
        time.sleep(1.2)
        _park_behind(p.pid)"""
assert old3 in s, 'start hide block missing'
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('park instead of hide')
