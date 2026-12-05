p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = """            # 实测校准系数"""
assert anchor in s, 'writer anchor'
block = """            # 用游戏内求值给「当前 vs 模型最优」做最终裁决（带光环）
            try:
                import ingame as _ig4
                _cur4 = ','.join(str(x) for x in cur[:slots])
                _rows4 = []
                for _e4, _b4, _i4, _d4, _t4 in rows:
                    _cand4 = ','.join(str(x) for x in (_i4 or [])[:slots])
                    if _cand4 and _cand4 != _cur4:
                        _r4 = _ig4.eval_once(_e4, slots, [_cur4, _cand4], timeout=5.0)
                        if _r4:
                            _gd4 = dict(_r4)
                            _gcur = _gd4.get(_cur4)
                            _gbest = _gd4.get(_cand4)
                            if _gbest is not None and _gbest >= 0:
                                _d4 = _gbest
                            _b4 = _gcur if (_gcur is not None and _gcur >= 0) else _b4
                    _rows4.append((_e4, _b4, _i4, _d4, _t4))
                rows = _rows4
            except Exception:
                pass
""" + anchor
s = s.replace(anchor, block, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('game-side adjudication added for best combo')
