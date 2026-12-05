import re

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 1) 行格式化助手
anchor = "def _atomic_write("
helper = '''def _row_line(r):
    """行格式：eid|base|arr|dmg|tag|evid|pas"""
    e, b, ids, d, tag = r[0], r[1], r[2], r[3], r[4]
    evid = r[5] if len(r) > 5 else 0
    pas = r[6] if len(r) > 6 and r[6] is not None else -1
    return '%d|%d|%s|%d%s|%d|%d' % (e, b, ','.join(str(x) for x in ids), d,
                                    ('|' + tag) if tag else '', evid, pas)


'''
assert anchor in s
s = s.replace(anchor, helper + anchor, 1)

# 2) 全量写入路径
old_w = """    _evm = dict(monster_events(st))
    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s|%d' % (e, b, ','.join(str(x) for x in i2), d2,
                                                    ('|' + t2) if t2 else '',
                                                    int(_evm.get(e) or 0))
                                  for e, b, i2, d2, t2 in rows))"""
new_w = """    _evm = dict(monster_events(st))
    _rows2 = []
    for _r in rows:
        _e = _r[0]
        _ids = _r[2]
        _d = _r[3]
        _t = _r[4]
        _pas = _r[6] if len(_r) > 6 else None
        _rows2.append((_e, _r[1], _ids, _d, _t, int(_evm.get(_e) or 0), _pas))
    _atomic_write(OUT, '\\n'.join(_row_line(_r) for _r in _rows2))"""
assert old_w in s, 'full write'
s = s.replace(old_w, new_w, 1)

# 3) 快速写入路径
old_w2 = """            _evm2 = dict(monster_events(st))
            _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s|%d' % (e, b, ','.join(str(x) for x in i2), d2,
                                                            ('|' + t2) if t2 else '',
                                                            int(_evm2.get(e) or 0))
                                          for e, b, i2, d2, t2 in rows))"""
new_w2 = """            _evm2 = dict(monster_events(st))
            _rows3 = []
            for _r in rows:
                _e = _r[0]
                _pas = _r[5] if len(_r) > 5 else None
                _rows3.append((_e, _r[1], _r[2], _r[3], _r[4], int(_evm2.get(_e) or 0), _pas))
            _atomic_write(OUT, '\\n'.join(_row_line(_r) for _r in _rows3))"""
assert old_w2 in s, 'quick write'
s = s.replace(old_w2, new_w2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('row format helpers installed')
