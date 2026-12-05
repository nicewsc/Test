p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old1 = "        near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:2])"
assert old1 in s
s = s.replace(old1, "        near = set(sorted([e[0] for e in events], key=lambda x: _dist.get(x, 9999))[:3])", 1)

old2 = "            near = sorted([e[0] for e in events], key=lambda x: dist.get(x, 9999))[:2]"
assert old2 in s
s = s.replace(old2, "            near = sorted([e[0] for e in events], key=lambda x: dist.get(x, 9999))[:3]", 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('near limit raised to 3')
