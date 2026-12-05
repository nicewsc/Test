p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

# 全局桌面句柄
if '_DESK' not in s:
    anchor = 'MAX_IDLE'
    idx = s.find(anchor)
    line_end = s.index('\n', idx)
    s = s[:line_end + 1] + "_DESK = [None]\n" + s[line_end + 1:]

# ensure 不再 park
old = """    if p:
        try:
            _park_behind(p)
        except Exception:
            pass"""
new = """    if p:
        pass"""
assert old in s, 'ensure park block missing'
s = s.replace(old, new, 1)

# start：创建/复用隐藏桌面
old2 = """    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env)"""
new2 = """    si = subprocess.STARTUPINFO()
    try:
        import ctypes
        u32 = ctypes.windll.user32
        u32.CreateDesktopW.restype = ctypes.c_void_p
        if _DESK[0] is None:
            h = u32.CreateDesktopW('DSHCalcDesk', None, None, 0, 0x10000000, None)
            _DESK[0] = h or 0
        if _DESK[0]:
            si.lpDesktop = 'DSHCalcDesk'
    except Exception:
        pass
    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env,
                         startupinfo=si)"""
assert old2 in s, 'popen line missing'
s = s.replace(old2, new2, 1)

# 去掉 park/hide 调用（窗口在隐藏桌面）
old3 = """    try:
        time.sleep(1.2)
        _park_behind(p.pid)"""
new3 = """    try:
        time.sleep(0.5)"""
assert old3 in s, 'start park block missing'
s = s.replace(old3, new3, 1)

# stop：关闭桌面
old4 = """    for f in (PIDFILE, BEAT):
        try:
            os.remove(f)
        except OSError:
            pass"""
new4 = """    for f in (PIDFILE, BEAT):
        try:
            os.remove(f)
        except OSError:
            pass
    try:
        if _DESK[0]:
            import ctypes
            ctypes.windll.user32.CloseDesktop(_DESK[0])
            _DESK[0] = None
    except Exception:
        pass"""
assert old4 in s, 'stop block missing'
s = s.replace(old4, new4, 1)

open(p, 'w', encoding='utf-8').write(s)
print('calc runs on hidden desktop')
