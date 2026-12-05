p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

anchor = """    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,"""
assert anchor in s, 'writer anchor'

block = """    # 让游戏裁决「模型最优 vs 当前」（含光环），结果才可信
    try:
        import ingame as _ig7
        _cur7 = ','.join(str(x) for x in cur[:slots])
        _rows7 = []
        for _e7, _b7, _i7, _d7, _t7 in rows:
            _cand7 = ','.join(str(x) for x in (_i7 or [])[:slots])
            if _cand7 and _cand7 != _cur7:
                _r7 = _ig7.eval_once(_e7, slots, [_cur7, _cand7], timeout=6.0)
                if _r7:
                    _gd7 = dict(_r7)
                    _gcur7 = _gd7.get(_cur7)
                    _gbest7 = _gd7.get(_cand7)
                    if _gcur7 is not None and _gcur7 >= 0:
                        _b7 = _gcur7
                    if _gbest7 is not None and _gbest7 >= 0:
                        _d7 = _gbest7
            _rows7.append((_e7, _b7, _i7, _d7, _t7))
        rows = _rows7
    except Exception:
        pass
""" + anchor
s = s.replace(anchor, block, 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('game adjudication for best combo added')
