p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        if total <= 1500:"""
assert old in s
new = """        if os.environ.get('DSH_DEBUG'):
            print('DEBUG total=%d slots=%d items_nz=%d' % (total, slots, _nz2))
        if total <= 1500:"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('branch debug added')
