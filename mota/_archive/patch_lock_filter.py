p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    if cur not in combos:
        combos.append(cur[:])"""
assert old in s, 'tail anchor'
new = """    # 首格锁定开关：用户开着时，只保留首格不变的组合
    try:
        if first_locked() and slots >= 2:
            _fl = [c for c in combos if c and c[0] == cur[0]]
            if _fl:
                combos = _fl
    except Exception:
        pass
    if cur not in combos:
        combos.append(cur[:])"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('lock flag now filters all branches')
