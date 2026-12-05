p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            _padv = []
            if _lines:"""
new = """            _padv = []
            if os.environ.get('DSH_PASSIVE_ADV') == '1' and _lines:"""
assert old in s, 'passive gate anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('passive advice disabled by default')
