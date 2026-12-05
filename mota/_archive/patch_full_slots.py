p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    combos = [c for c in combos if conflict_ok(c)]"""
assert old in s, 'filter anchor'
new = """    combos = [c for c in combos if conflict_ok(c)]
    # 格子已开满且装备够用时，不允许「空着格子」的推荐
    try:
        _nz_items = len([g for g in items if g])
        if slots >= 3 and _nz_items >= slots:
            _full = [c for c in combos if len([g for g in c if g]) >= slots]
            if _full:
                combos = _full
    except Exception:
        pass"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('full-slot requirement added')
