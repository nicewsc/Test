p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = """    combos = []
    if slots == 2:"""
assert anchor in s, 'anchor'

block = """    # 5 格以上：组合数超阈值时，把池子收敛到「在穿 + 4 件备选」，保证可全枚举
    try:
        if slots >= 5:
            import math as _m
            _nz = len([g for g in items if g])
            _tot = sum(_m.comb(_nz, k) for k in range(slots + 1))
            if _tot > 1500:
                import surrogate as _sg
                _w = _sg.item_weights()
                _worn = [g for g in cur if g]
                _unk = [g for g in items if g and g not in _w]
                _rest = sorted([g for g in items if g and g not in _worn and g not in _unk],
                               key=lambda i: _w.get(i, 0.0))
                _budget = max(0, (slots + 4) - len(_worn) - len(_unk))
                _keep = _worn + _unk + _rest[:_budget]
                items = [0] + sorted(set(_keep))
    except Exception:
        pass
    combos = []
    if slots == 2:"""
s = s.replace(anchor, block, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('dynamic pool trimming installed')
