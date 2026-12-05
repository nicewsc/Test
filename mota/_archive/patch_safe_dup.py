p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        def _safe(c):
            nz = [x for x in c[1] if x]
            return len(nz) == len(set(nz))"""
new = """        def _safe(c):
            # 游戏允许同一件装备装多格，不再去重
            return True"""
assert old in s, 'safe filter missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('duplicate equipment allowed in output')
