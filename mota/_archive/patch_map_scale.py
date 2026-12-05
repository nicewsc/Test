p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = """            # 实测校准系数"""
assert anchor in s, 'anchor'
block = """            # 用地图红字 / 模型值 的比例校正推荐显示（光环等外部加成）
            try:
                _mapv = {}
                _mp = os.path.join(IO, 'dsh_mobcur.txt')
                with open(_mp, encoding='utf-8', errors='replace') as _mf:
                    for _ln in _mf:
                        _pp = _ln.strip().split('|')
                        if len(_pp) >= 4:
                            try:
                                _mapv[int(_pp[0])] = int(_pp[3])
                            except ValueError:
                                continue
                if _mapv:
                    _rows5 = []
                    for _e5, _b5, _i5, _d5, _t5 in rows:
                        _g5 = _mapv.get(_e5)
                        if (_g5 is not None and _g5 > 0
                                and isinstance(_b5, int) and 0 < _b5 < 100000000):
                            _f5 = float(_g5) / float(_b5)
                            if 0.2 <= _f5 <= 5.0:
                                _b5 = int(_b5 * _f5)
                                if isinstance(_d5, int) and 0 < _d5 < 100000000:
                                    _d5 = int(_d5 * _f5)
                        _rows5.append((_e5, _b5, _i5, _d5, _t5))
                    rows = _rows5
            except Exception:
                pass
""" + anchor
s = s.replace(anchor, block, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('map-based scaling added for recommendations')
