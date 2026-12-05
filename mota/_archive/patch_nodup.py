import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 1) 2 格：全枚举但排除非零重复
old = """        else:
            # 允许同一件装备装两格（游戏允许），用组合而非排列
            for i, a in enumerate(items):
                for b in items[i:]:
                    combos.append([a, b])"""
new = """        else:
            import itertools as _it
            for c in _it.combinations_with_replacement(items, 2):
                nz = [x for x in c if x]
                if len(nz) != len(set(nz)):
                    continue
                combos.append(list(c))"""
assert old in s, 'two-slot combos missing'
s = s.replace(old, new, 1)

# 2) 3 格以上全枚举：同样过滤非零重复
old2 = """            import itertools
            for c in itertools.combinations_with_replacement(items, slots):
                combos.append(list(c))"""
new2 = """            import itertools
            for c in itertools.combinations_with_replacement(items, slots):
                nz = [x for x in c if x]
                if len(nz) != len(set(nz)):
                    continue
                combos.append(list(c))"""
assert old2 in s, 'full enum block missing'
s = s.replace(old2, new2, 1)

# 3) 输出过滤：恢复非零唯一
old3 = """        def _safe(c):
            # 游戏允许同一件装备装多格，不再去重
            return True"""
new3 = """        def _safe(c):
            nz = [x for x in c[1] if x]
            return len(nz) == len(set(nz))"""
assert old3 in s, 'safe filter missing'
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('duplicate equipment disallowed (except zero)')
