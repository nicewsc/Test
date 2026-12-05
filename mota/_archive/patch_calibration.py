p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = "    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,"
assert anchor in s, 'write anchor'

new_block = """    # 实测校准系数（临时，按怪物）
    try:
        import json as _json2
        _cal_path = os.path.join(HERE, 'out', 'dmg_calibration.json')
        with open(_cal_path, encoding='utf-8') as _cf:
            _cal = _json2.load(_cf).get('factors') or {}
        if _cal:
            _rows2 = []
            for _e, _b, _i2, _d2, _t2 in rows:
                _f = float(_cal.get(str(_e)) or 1.0)
                if _f != 1.0:
                    if isinstance(_b, int) and 0 < _b < 100000000:
                        _b = int(_b * _f)
                    if isinstance(_d2, int) and 0 < _d2 < 100000000:
                        _d2 = int(_d2 * _f)
                _rows2.append((_e, _b, _i2, _d2, _t2))
            rows = _rows2
    except Exception:
        pass
"""
s = s.replace(anchor, new_block + anchor, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('damage calibration applied before writing rows')
