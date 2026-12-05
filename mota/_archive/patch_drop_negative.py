p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        cands = [c for c in cands if _safe(c)]
        if not cands:
            continue"""
new = """        cands = [c for c in cands if _safe(c)]
        # 技能类建议若算出负伤害（回血），视为模拟偏差，丢弃
        cands = [c for c in cands if not (c[2] and c[2][:1] in ('c', 'k', 's') and c[0] < 0)]
        if not cands:
            continue"""
assert old in s, 'candidates block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('drop negative skill suggestions')
