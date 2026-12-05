import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 恢复双技能组合全量
old = """                for i, a, j, b in pairs[:12]:"""
new = """                for i, a, j, b in pairs:"""
assert old in s, 'F cap line missing'
s = s.replace(old, new, 1)

# 恢复精修全部装备 + 两轮
old2 = """            for g in (items[:8] if len(items) > 8 else items):"""
new2 = """            for g in items:"""
assert old2 in s, 'G item cap missing'
s = s.replace(old2, new2, 1)

old3 = """            for _round in range(1):"""
new3 = """            for _round in range(2):"""
assert old3 in s, 'G round cap missing'
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('search breadth restored')
