p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

block = """    # 装备阶段的结果（含游戏内校准）优先级最高
    try:
        for _eid, _base in gear_bases().items():
            if _base is not None and _base != -1:
                _cur = exact.get(_eid) or (0, 0, -1)
                exact[_eid] = (int(_base), _cur[1] if len(_cur) > 1 else 0,
                               _cur[2] if len(_cur) > 2 else -1)
    except Exception:
        pass
"""
assert block in s, 'priority block'
s = s.replace(block, '', 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('gear priority removed (mobcur wins)')
