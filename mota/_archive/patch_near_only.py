p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    lines = []
    for eid, evid in events:
        cand = equip_candidates(eid, evid) if eid in near else quick_candidates(eid, evid)"""
new = """    lines = []
    # 面板只显示最近两只怪，远处的怪不参与计算
    for eid, evid in [(e, v) for e, v in events if e in near]:
        cand = equip_candidates(eid, evid) if eid in near else quick_candidates(eid, evid)"""
assert old in s, 'phase A loop missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('phase A limited to nearest monsters')
