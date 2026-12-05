p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """            for eid, evid in events:
                if eid not in near_pos:
                    continue
                eq = (bestE.get(eid) or bestA.get(eid) or (cur, 0))[0]"""
new = """            # 双技能组合成本高：每只怪最多试 80 种组合
            pairs = pairs[:80]
            for eid, evid in events:
                if eid not in near_pos:
                    continue
                eq = (bestE.get(eid) or bestA.get(eid) or (cur, 0))[0]"""
assert old in s, 'F pairs loop missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('F pairs capped at 80')
