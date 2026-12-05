p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            _res = ask(_lines, 25.0, 'H')"""
new = """            try:
                with open(os.path.join(IO, 'dsh_charge_err.txt'), 'a', encoding='utf-8') as _af:
                    _af.write('before ask lines=%d\\n' % len(_lines))
            except Exception:
                pass
            _res = ask(_lines, 25.0, 'H')
            try:
                with open(os.path.join(IO, 'dsh_charge_err.txt'), 'a', encoding='utf-8') as _af:
                    _af.write('after ask res=%d %r\\n' % (len(_res), _res[:2]))
            except Exception:
                pass"""
assert old in s, 'ask anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('ask instrumentation added')
