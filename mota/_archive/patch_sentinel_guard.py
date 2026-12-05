p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        if _base2 is not None and _base2 > 0:
            cands = [c for c in cands
                     if not (c[2] and c[2][:1] in ('c', 'k', 's') and c[0] < _base2 * 0.3)]"""
new = """        if _base2 is not None and 0 < _base2 < 100000000:
            cands = [c for c in cands
                     if not (c[2] and c[2][:1] in ('c', 'k', 's') and c[0] < _base2 * 0.3)]"""
assert old in s, '70% guard anchor missing'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('70% guard now only applies to finite base damage')
