p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        if not cands:
            continue
        dmg, ids, tag = min(cands, key=lambda x: x[0])"""
new = """        if not cands:
            continue
        # 普攻判负（哨兵）时，优先展示带技能的方案
        if _base2 is not None and _base2 >= 100000000:
            _tagged = [c for c in cands if c[2]]
            if _tagged:
                cands = _tagged
        dmg, ids, tag = min(cands, key=lambda x: x[0])"""
assert old in s, 'row selection block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('sentinel rows prefer tagged candidates')
