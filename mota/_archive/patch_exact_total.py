p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        total = math.comb(len(items) + slots - 1, slots)"""
assert old in s, 'total anchor'
new = """        _nz2 = len([g for g in items if g])
        total = sum(math.comb(_nz2, k) for k in range(slots + 1))"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('exact combination count restored')
