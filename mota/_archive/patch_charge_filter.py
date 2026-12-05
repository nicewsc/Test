p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            if _desc.startswith('充能'):
                _charge_ids.append(int(_g))"""
new = """            if _desc.startswith('充能'):
                _cur_v = int(_v181.get(str(_g), 0) or 0)
                if _cur_v in (-1, 0):
                    _charge_ids.append(int(_g))"""
assert old in s, 'charge filter anchor'
s = s.replace(old, new, 1)

old2 = """            _res = ask(_lines, 25.0, 'H')"""
new2 = """            _res = ask(_lines, 25.0, 'H')
            try:
                with open(os.path.join(IO, 'dsh_charge_dbg.txt'), 'a', encoding='utf-8') as _af:
                    _af.write('ask lines=%d res=%d ids=%r\\n' % (len(_lines), len(_res), _charge_ids))
            except Exception:
                pass"""
assert old2 in s, 'ask anchor'
s = s.replace(old2, new2, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('charge filter + debug added')
