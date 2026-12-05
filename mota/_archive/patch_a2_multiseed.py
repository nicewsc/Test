p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            _arr = list(_b[0][:slots])
            for _slot in range(slots):
                if _lock and _slot == 0:
                    continue
                for _g in _pool + [0]:
                    if _g == _arr[_slot]:
                        continue
                    _c = _arr[:]
                    _c[_slot] = _g
                    _nz = [x for x in _c if x]
                    if len(_nz) != len(set(_nz)):
                        continue
                    _lines2.append('%d|%s|%d|%d' % (
                        _eid, ','.join(str(x) for x in _c), slots, _evid))"""
assert old in s, 'a2 seed anchor'
new = """            _seeds = [list(_b[0][:slots])]
            for _ids in (topA.get(_eid) or [])[:2]:
                _s2 = list(_ids[:slots])
                if _s2 not in _seeds:
                    _seeds.append(_s2)
            for _arr in _seeds:
                for _slot in range(slots):
                    if _lock and _slot == 0:
                        continue
                    for _g in _pool + [0]:
                        if _g == _arr[_slot]:
                            continue
                        _c = _arr[:]
                        _c[_slot] = _g
                        _nz = [x for x in _c if x]
                        if len(_nz) != len(set(_nz)):
                            continue
                        _lines2.append('%d|%s|%d|%d' % (
                            _eid, ','.join(str(x) for x in _c), slots, _evid))"""
s = s.replace(old, new, 1)

s = s.replace("        if _lines2:\n            for _eid, _tag, _ids, _dmg in ask(_lines2, 45.0, 'A2'):",
              "        if _lines2:\n            _lines2 = _lines2[:320]\n            for _eid, _tag, _ids, _dmg in ask(_lines2, 60.0, 'A2'):", 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('A2 multi-seed enabled')
