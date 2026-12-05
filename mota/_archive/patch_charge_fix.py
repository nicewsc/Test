p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

start = s.find('    # 充能建议')
end_marker = "        _atomic_write(os.path.join(IO, 'dsh_charge.txt'), '\\n'.join(_adv))"
end = s.find(end_marker)
assert start >= 0 and end > start, 'block bounds'
end += len(end_marker)

block = """    # 充能建议：带「充能」的装备，保留技能标签，分别试开/关
    try:
        _evd = dict(monster_events(st))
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
            _meta = []
            for _r in rows:
                _e = _r[0]
                _ev = _evd.get(_e, 0)
                _tg = _r[4] or ''
                for _arr in (_r[2], cur):
                    for _state in (-1, 0):
                        _spec = ';'.join('%d:%d' % (i, _state) for i in _charge_ids)
                        _lines.append('%d|%s|%d|%d|%s|%d||%s' % (
                            _e, ','.join(str(x) for x in _arr), slots, _ev, _tg, 0, _spec))
                        _meta.append((_e, _state))
            _res = ask(_lines, 25.0, 'H')
            _best = {}
            for _i, (_e, _tag, _ids, _dmg) in enumerate(_res):
                if _dmg == -1 or _i >= len(_meta):
                    continue
                _state = _meta[_i][1]
                if _e not in _best or _dmg < _best[_e][0]:
                    _best[_e] = (_dmg, _state, list(_ids))
            _cur_on = all(int(_v181.get(str(i), 0) or 0) == -1 for i in _charge_ids)
            _cur_stv = -1 if _cur_on else 0
            for _r in rows:
                _b = _best.get(_r[0])
                if not _b:
                    continue
                _dmg2, _stv2, _ids2 = _b
                if _dmg2 < _r[3] and _stv2 != _cur_stv:
                    _adv.append('%d|%d|%d|%d|%s' % (_r[0], _evd.get(_r[0], 0), _stv2, _dmg2,
                                                    ','.join(str(x) for x in _ids2)))
        _atomic_write(os.path.join(IO, 'dsh_charge.txt'), '\\n'.join(_adv))"""

s = s[:start] + block + s[end:]
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('charge block rewritten (tag preserved, order-aligned)')
