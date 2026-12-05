p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        cost = SKILL_SP.get(sid, 0)
        if maxsp > 0 and cost > maxsp:
            continue
        out.append(sid)"""
new = """        out.append(sid)"""
assert old in s, 'sp filter block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('SP filter reverted')
