p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        _adv = []
        if _charge_ids and rows:"""
new = """        try:
            with open(os.path.join(IO, 'dsh_charge_err.txt'), 'w', encoding='utf-8') as _df:
                _df.write('cur=%r\\ncharge_ids=%r\\nrows=%r\\n' % (cur, _charge_ids, rows))
        except Exception:
            pass
        _adv = []
        if _charge_ids and rows:"""
assert old in s, 'debug anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('charge debug dump added')
