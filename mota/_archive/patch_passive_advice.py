p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = """        _atomic_write(os.path.join(IO, 'dsh_charge.txt'), '\\n'.join(_adv))"""
assert anchor in s, 'charge write anchor'

block = anchor + """
    # 被动建议：R 键切换的两套被动，试另一套是否更优
    try:
        _sw = ',' + str(st.get('switches') or '').strip(',') + ','
        _p0 = 1 if ',69,' in _sw else 0
        _flip = 1 - _p0
        _lines = []
        _meta = []
        for _r in rows:
            _e = _r[0]
            _ev = _evd.get(_e, 0)
            _tg = _r[4] or ''
            for _arr in (_r[2], cur):
                _lines.append('%d|%s|%d|%d|%s|%d|%d|' % (
                    _e, ','.join(str(x) for x in _arr), slots, _ev, _tg, 0, _flip))
                _meta.append((_e, _flip))
        _padv = []
        if _lines:
            _pres = ask(_lines, 25.0, 'I')
            _pbest = {}
            for _i, (_e, _tag, _ids, _dmg) in enumerate(_pres):
                if _dmg == -1 or _i >= len(_meta):
                    continue
                if _e not in _pbest or _dmg < _pbest[_e][0]:
                    _pbest[_e] = (_dmg, list(_ids))
            for _r in rows:
                _b = _pbest.get(_r[0])
                if not _b:
                    continue
                if _b[0] < _r[3]:
                    _padv.append('%d|%d|%d|%d|%s' % (_r[0], _evd.get(_r[0], 0), _flip, _b[0],
                                                    ','.join(str(x) for x in _b[1])))
        _atomic_write(os.path.join(IO, 'dsh_passive.txt'), '\\n'.join(_padv))
    except Exception:
        pass"""

s = s.replace(anchor, block, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('passive advice phase added')
