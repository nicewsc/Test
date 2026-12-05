p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        import math
        total = math.comb(len(items) + slots - 1, slots)
        if total <= 1500:"""
new = """        import math
        _nz = len([i for i in items if i])
        total = sum(math.comb(_nz, k) for k in range(slots + 1))
        if total <= 2000:"""
assert old in s, 'threshold anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('threshold raised to exact-count 2000')
