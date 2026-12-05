p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """            rows = []
            for _eid, (_qd, _qb) in quick.items():
                _ids = cur
                _dmg = _qd
                _tag = ''
                _a = adv.get(_eid)
                if _a:
                    _tag = _a[0]
                    if _a[1] < _dmg:
                        _ids, _dmg = cur, _a[1]
                rows.append((_eid, _qd, _ids, _dmg, _tag))"""
new = """            # 读现有结果，只有更优才覆盖
            _old = {}
            try:
                with open(OUT, encoding='utf-8', errors='replace') as of:
                    for ln in of:
                        p3 = ln.strip().split('|')
                        if len(p3) < 4:
                            continue
                        try:
                            _old[int(p3[0])] = (int(p3[1]),
                                                [int(x) for x in p3[2].split(',') if x != ''],
                                                int(p3[3]),
                                                p3[4] if len(p3) > 4 else '')
                        except ValueError:
                            continue
            except OSError:
                _old = {}

            rows = []
            for _eid, (_qd, _qb) in quick.items():
                _ids = cur
                _dmg = _qd
                _tag = ''
                _a = adv.get(_eid)
                if _a:
                    _tag = _a[0]
                    if _a[1] < _dmg:
                        _ids, _dmg = cur, _a[1]
                _prev = _old.get(_eid)
                if _prev and _prev[2] <= _dmg:
                    rows.append((_eid, _prev[0], _prev[1], _prev[2], _prev[3]))
                else:
                    rows.append((_eid, _qd, _ids, _dmg, _tag))"""
assert old in s, 'quick rows block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('quick path no longer overwrites better results')
