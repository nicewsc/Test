p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

# 1) 隐藏后把窗口挪出屏幕
old = """            if user32.IsWindowVisible(hwnd):
                user32.ShowWindow(hwnd, SW_HIDE)
            found.append(hwnd)"""
new = """            if user32.IsWindowVisible(hwnd):
                user32.ShowWindow(hwnd, SW_HIDE)
            user32.SetWindowPos(hwnd, 0, -32000, -32000, 0, 0, 0x0001 | 0x0004 | 0x0010)
            found.append(hwnd)"""
assert old in s, 'hide callback missing'
s = s.replace(old, new, 1)

# 2) 启动时用 STARTUPINFO 隐藏窗口
old2 = """    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env)"""
new2 = """    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env,
                         startupinfo=si)"""
assert old2 in s, 'popen line missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('calc window hidden at launch + moved offscreen')
