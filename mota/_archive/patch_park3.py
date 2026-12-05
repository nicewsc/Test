p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        user32.SetWindowPos(hwnd, g[0], g[2], g[3], g[4], g[5], flags)"""
new = """        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        user32.SetWindowPos(hwnd, g[0], -4000, -4000, g[4], g[5], flags)"""
assert old in s, 'park sizepos missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('park offscreen but visible')
