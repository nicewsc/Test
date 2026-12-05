p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

anchor = """        rows.append((eid, base.get(eid, dmg), ids, dmg, tag))
"""
assert anchor in s, 'rows append anchor'

insert = anchor + """
    # 被动对比：换另一套被动，用少量候选复算
    try:
        _sw = str(st.get('switches') or '').strip(',')
        _p0 = 1 if (',' + _sw + ',').find(',69,') >= 0 else 0
        _flip = 1 - _p0
        _evd = dict(events)
        _plines = []
        for _r in rows:
            _e = _r[0]
            _evid = _evd.get(_e, 0)
            for _arr in (_r[2], cur):
                _plines.append('%d|%s|%d|%d||%d' % (
                    _e, ','.join(str(x) for x in _arr), slots, _evid, _flip))
        if _plines:
            _pgot = ask(_plines, 20.0, 'P')
            _pbest = {}
            for _e2, _t2, _ids2, _d2 in _pgot:
                if _d2 == -1:
                    continue
                if _e2 not in _pbest or _d2 < _pbest[_e2][1]:
                    _pbest[_e2] = (_ids2, _d2)
            for _i, _r in enumerate(rows):
                _pb = _pbest.get(_r[0])
                if _pb and _pb[1] < _r[3]:
                    rows[_i] = (_r[0], _r[1], _pb[0], _pb[1], _r[4], None, _flip)
    except Exception:
        pass
"""
s = s.replace(anchor, insert, 1)
open(p, 'w', encoding='utf-8').write(s)
print('passive comparison phase inserted')
