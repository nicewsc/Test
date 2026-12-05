import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'

# 面板只显示最近 2 只
lp = os.path.join(P, 'live.py')
s = open(lp, encoding='utf-8').read()
assert 'detail = found[:3]' in s
s = s.replace('detail = found[:3]', 'detail = found[:2]', 1)
open(lp, 'w', encoding='utf-8').write(s)
print('live top2')

# 交叉/精修阶段只对最近 2 只
gp = os.path.join(P, 'gear_calc.py')
t = open(gp, encoding='utf-8').read()
old = 'near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:3])'
new = 'near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:2])'
assert old in t, 'near line missing'
t = t.replace(old, new, 1)
open(gp, 'w', encoding='utf-8').write(t)
print('gear near2')
