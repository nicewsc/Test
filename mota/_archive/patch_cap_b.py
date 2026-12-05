p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    hurt = [e for e in events if bestA.get(e[0], (None, 0))[1] > 0 and slot_tags]"""
new = """    hurt = [e for e in events
            if bestA.get(e[0], (None, 0))[1] > 0 and slot_tags and e[0] in near_pos]"""
assert old in s, 'hurt block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('B limited to nearest positive monsters')
