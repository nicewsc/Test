p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        _adv = []
        if _charge_ids and rows:"""
new = """        try:
            with open(os.path.join(IO, 'dsh_charge_dbg.txt'), 'w', encoding='utf-8') as _df:
                _df.write('cur=%r\\nids=%r\\nrows=%d\\nhave_live_db=%r\\n' % (
                    cur, _charge_ids, len(rows), (live.DB is not None)))
        except Exception:
            pass
        _adv = []
        if _charge_ids and rows:"""
assert old in s, 'dbg anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('charge dbg dump added')
