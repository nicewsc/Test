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
    # 装备阶段的结果（含游戏内校准）优先级最高
    try:
        for _eid, _base in gear_bases().items():
            if _base is not None and _base != -1:
                _cur = exact.get(_eid) or (0, 0, -1)
                exact[_eid] = (int(_base), _cur[1] if len(_cur) > 1 else 0,
                               _cur[2] if len(_cur) > 2 else -1)
    except Exception:
        pass"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('gear rows now override in-game mobcur')
