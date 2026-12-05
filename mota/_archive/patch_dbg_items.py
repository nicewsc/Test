p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = "    combos = []\n    if slots == 2:"
assert old in s
new = """    if os.environ.get('DSH_DEBUG'):
        print('DEBUG items=%r slots=%d cur=%r' % (items, slots, cur))
    combos = []
    if slots == 2:"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('debug print added')
