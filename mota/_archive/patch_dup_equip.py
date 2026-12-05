p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        else:
            for a in items:
                for b in items:
                    if a == b and a != 0:
                        continue
                    if a > b:
                        continue
                    combos.append([a, b])"""
new = """        else:
            # 允许同一件装备装两格（游戏允许），用组合而非排列
            for i, a in enumerate(items):
                for b in items[i:]:
                    combos.append([a, b])"""
assert old in s, 'two-slot combos missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('allow duplicate equipment')
