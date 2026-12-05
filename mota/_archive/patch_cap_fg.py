import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# F：双技能组合限制每个怪最多 12 组
old = """                for i, a, j, b in pairs:"""
new = """                for i, a, j, b in pairs[:12]:"""
assert old in s, 'F pair loop missing'
s = s.replace(old, new, 1)

# G：两轮改一轮
old2 = """            for _round in range(2):"""
new2 = """            for _round in range(1):"""
assert old2 in s, 'G rounds missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('F capped 12, G one round')
