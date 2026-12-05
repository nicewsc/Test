p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    _evm = dict(monster_events(st))
    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s|%d' % (r[0], r[1], ','.join(str(x) for x in r[2]), r[3],
                                                    ('|' + r[4]) if r[4] else '',
                                                    int(_evm.get(r[0]) or 0))
                                  for r in rows))"""
assert old in s, 'rows write anchor'

new = """    _evm = dict(monster_events(st))
    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s|%d' % (r[0], r[1], ','.join(str(x) for x in r[2]), r[3],
                                                    ('|' + r[4]) if r[4] else '',
                                                    int(_evm.get(r[0]) or 0))
                                  for r in rows))
    # 充能建议：带「充能」的装备，试开/关两种状态
    try:
        _v181 = st.get('v181') or {}
        _charge_ids = []
        for _g in cur:
            if not _g:
                continue
            try:
                _row = (live.DB.get('Weapons') or [])[_g]
                _desc = str((_row or {}).get('description') or '')
            except Exception:
                _desc = ''
            if _desc.startswith('充能'):
                _charge_ids.append(int(_g))
        _adv = []
        if _charge_ids and rows:
            _lines = []
            for _r in rows:
                _e = _r[0]
                _ev = _evm.get(_e, 0)
                for _arr in (_r[2], cur):
                    for _state in (-1, 0):
                        _spec = ';'.join('%d:%d' % (i, _state) for i in _charge_ids)
                        _lines.append('%d|%s|%d|%d|W%d|%d||%s' % (
                            _e, ','.join(str(x) for x in _arr), slots, _ev, _state, 0, _spec))
            _res = ask(_lines, 25.0, 'H')
            _best = {}
            for _e, _tag, _ids, _dmg in _res:
                if _dmg == -1:
                    continue
                _stv = 0
                if _tag and _tag[0:1] == 'W':
                    try:
                        _stv = int(_tag[1..-1])
                    except Exception:
                        _stv = 0
                if _e not in _best or _dmg < _best[_e][0]:
                    _best[_e] = (_dmg, _stv, list(_ids))
            _cur_on = all(int(_v181.get(str(i), 0) or 0) == -1 for i in _charge_ids)
            _cur_stv = -1 if _cur_on else 0
            for _r in rows:
                _b = _best.get(_r[0])
                if not _b:
                    continue
                _dmg2, _stv2, _ids2 = _b
                if _dmg2 < _r[3] and _stv2 != _cur_stv:
                    _adv.append('%d|%d|%d|%d|%s' % (_r[0], _evm.get(_r[0], 0), _stv2, _dmg2,
                                                    ','.join(str(x) for x in _ids2)))
        _atomic_write(os.path.join(IO, 'dsh_charge.txt'), '\\n'.join(_adv))
    except Exception:
        pass"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('charge advice phase added (tag carries state)')
