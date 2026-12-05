p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """            if user32.IsWindowVisible(hwnd):
                user32.ShowWindow(hwnd, SW_HIDE)
            user32.SetWindowPos(hwnd, 0, -32000, -32000, 0, 0, 0x0001 | 0x0004 | 0x0010)
            found.append(hwnd)"""
new = """            if user32.IsWindowVisible(hwnd):
                user32.ShowWindow(hwnd, SW_HIDE)
            found.append(hwnd)"""
assert old in s, 'hide callback missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('offscreen move removed (D3D hang)')
