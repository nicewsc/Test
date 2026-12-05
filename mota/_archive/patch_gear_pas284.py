p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """                _sw = ',' + str(st.get('switches') or '').strip(',') + ','
                _p0 = 1 if ',69,' in _sw else 0
                _flip = 1 - _p0"""
new = """                _vsel = st.get('vsel') or {}
                _cur284 = 0
                try:
                    _cur284 = int(_vsel.get('284') or 0)
                except (TypeError, ValueError):
                    _cur284 = 0
                if _cur284 not in (226, 227):
                    _cur284 = 227
                _flip = 226 if _cur284 == 227 else 227"""
assert old in s, 'flip anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('gear calc uses var284 for passive flip')
