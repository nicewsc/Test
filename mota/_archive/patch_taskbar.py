p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

helper = '''
def _toolwindow_hide(pid):
    """把计算实例窗口设成工具窗口（不进任务栏）并隐藏。"""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    GWL_EXSTYLE = -20
    WS_EX_TOOLWINDOW = 0x00000080
    WS_EX_NOACTIVATE = 0x08000000
    Proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _):
        p2 = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p2))
        if p2.value != pid:
            return True
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                              style | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        user32.ShowWindow(hwnd, 0)
        return True

    user32.EnumWindows(Proc(cb), 0)

'''
anchor = 'def start():'
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """    try:
        time.sleep(0.5)"""
new = """    try:
        time.sleep(0.5)
        _toolwindow_hide(p.pid)"""
assert old in s, 'start sleep block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('taskbar icon removed')
