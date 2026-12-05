import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    else:
        combos.append(cur[:])
        if slots >= 4:"""
new = """    else:
        import math
        total = math.comb(len(items) + slots - 1, slots)
        if total <= 400:
            # 组合数可控：直接全枚举（允许重复装备）
            import itertools
            for c in itertools.combinations_with_replacement(items, slots):
                combos.append(list(c))
        else:
            combos.append(cur[:])
        if total > 400 and slots >= 4:"""
assert old in s, 'multi-slot branch missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('full enumeration when feasible')
