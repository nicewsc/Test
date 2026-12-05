p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            _cur_on = all(int(_v181.get(str(i), 0) or 0) == -1 for i in _charge_ids)
            _cur_stv = -1 if _cur_on else 0"""
new = """            _cur_on = all(int(_v181.get(str(i), 0) or 0) == -1 for i in _charge_ids)
            _cur_stv = -1 if _cur_on else 0
            try:
                with open(os.path.join(IO, 'dsh_charge_dbg.txt'), 'a', encoding='utf-8') as _af:
                    _af.write('best=%r cur_stv=%r charge_ids=%r v181=%r rows=%r\\n' % (
                        _best, _cur_stv, _charge_ids, _v181, [(r[0], r[3], r[4]) for r in rows]))
            except Exception:
                pass"""
assert old in s, 'cur_on anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('best/cur state dumped')
