p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    try:
        for _eid, _nw, _sp, _d in mob_exact():
            _cur = exact.get(_eid)
            _dmg = _d if _d != -1 else (_cur[0] if _cur else -1)
            exact[_eid] = (_dmg, _nw, _sp)
    except Exception:
        pass"""
assert old in s, 'mob_exact anchor'
new = old + """
    # dsh_mobcur（游戏内带光环求值）最终优先
    try:
        for _eid, _nw, _sp, _d in mob_cur():
            if _d is not None and _d != -1:
                exact[_eid] = (_d, _nw, _sp)
    except Exception:
        pass"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mobcur given final priority')
