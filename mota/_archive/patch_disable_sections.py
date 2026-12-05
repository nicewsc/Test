import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

# 开关
if 'SHOW_CROSS' not in s:
    anchor = 'def _disp_width('
    s = s.replace(anchor, 'SHOW_CROSS = False\nSHOW_RES = False\n\n' + anchor, 1)

# 资源段：遍历 seen 改为空
old = """        for m2 in seen:
            if m2 in cleared and m2 != mid:
                continue"""
new = """        for m2 in (seen if SHOW_RES else ()):
            if m2 in cleared and m2 != mid:
                continue"""
assert old in s, 'resource loop missing'
s = s.replace(old, new, 1)

# 跨图段：分组前清空
old2 = """    _cleared_cross = load_cleared()
    others = [o for o in others if o[0] not in _cleared_cross]"""
new2 = """    _cleared_cross = load_cleared()
    others = [o for o in others if o[0] not in _cleared_cross]
    if not SHOW_CROSS:
        others = []"""
assert old2 in s, 'cross anchor missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('cross & resources disabled')
