p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """            for g in items:"""
new = """            for g in (items[:8] if len(items) > 8 else items):"""
assert old in s, 'refinement item loop missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('refinement capped to 8 items')
