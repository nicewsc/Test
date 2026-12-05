p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old1 = "if base is not None and 0 < base < 100000000 and d < base * 0.3:"
new1 = "if base is not None and 0 < base < 100000000 and d > 0 and d < base * 0.3:"
assert old1 in s, '70% guard missing'
s = s.replace(old1, new1, 1)

old2 = "if (base is None or base <= 0) and cur_dmg and cur_dmg > 0                 and d < cur_dmg * 0.3:"
new2 = "if (base is None or base <= 0) and cur_dmg and cur_dmg > 0                 and d > 0 and d < cur_dmg * 0.3:"
assert old2 in s, 'fallback guard missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('negative damage no longer treated as improvement')
