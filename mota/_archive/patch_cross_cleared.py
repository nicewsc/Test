p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    if others:
        grouped = {}"""
new = """    _cleared_cross = load_cleared()
    others = [o for o in others if o[0] not in _cleared_cross]

    if others:
        grouped = {}"""
assert old in s, 'cross grouping anchor missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('cross skips cleared maps')
