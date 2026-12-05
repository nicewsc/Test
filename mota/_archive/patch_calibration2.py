p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = """            _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,"""
assert anchor in s, 'second write anchor'

block = """            # 实测校准系数
            try:
                import json as _json3
                with open(os.path.join(HERE, 'out', 'dmg_calibration.json'), encoding='utf-8') as _cf3:
                    _cal3 = _json3.load(_cf3).get('factors') or {}
                if _cal3:
                    _rows3 = []
                    for _e3, _b3, _i3, _d3, _t3 in rows:
                        _f3 = float(_cal3.get(str(_e3)) or 1.0)
                        if _f3 != 1.0:
                            if isinstance(_b3, int) and 0 < _b3 < 100000000:
                                _b3 = int(_b3 * _f3)
                            if isinstance(_d3, int) and 0 < _d3 < 100000000:
                                _d3 = int(_d3 * _f3)
                        _rows3.append((_e3, _b3, _i3, _d3, _t3))
                    rows = _rows3
            except Exception:
                pass
"""
s = s.replace(anchor, block + anchor, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('calibration added to main row writer')
