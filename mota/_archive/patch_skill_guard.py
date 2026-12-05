p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        cands = [c for c in cands if _safe(c)]
        # 技能类建议若算出负伤害（回血），视为模拟偏差，丢弃
        cands = [c for c in cands if not (c[2] and c[2][:1] in ('c', 'k', 's') and c[0] < 0)]
        if not cands:
            continue"""
new = """        cands = [c for c in cands if _safe(c)]
        # 技能类建议若伤害低于当前的 30%（含负数），视为模拟偏差，丢弃
        _base2 = base.get(eid)
        if _base2 is not None and _base2 > 0:
            cands = [c for c in cands
                     if not (c[2] and c[2][:1] in ('c', 'k', 's') and c[0] < _base2 * 0.3)]
        if not cands:
            continue"""
assert old in s, 'candidates filter block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('drop implausible skill suggestions')
