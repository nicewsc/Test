p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = "                       'eids': [e for _d, _p, e, _g in detail if e is not None]}, _f)"
assert old in s, 'eids anchor'
new = "                       'eids': sorted(set(e for _d, _p, e, _g in detail if e is not None))}, _f)"
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('near eids deduped')
