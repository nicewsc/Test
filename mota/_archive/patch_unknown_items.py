p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            _cands = []
            for c in itertools.combinations(_pool, slots):
                _cands.append((sum(_w.get(i, 0.0) for i in c), list(c)))
            _cands.sort(key=lambda t: t[0])
            for _sc, c in _cands[:200]:
                if c not in combos:
                    combos.append(c)"""
new = """            _cands = []
            for c in itertools.combinations(_pool, slots):
                _cands.append((sum(_w.get(i, 0.0) for i in c), list(c)))
            _cands.sort(key=lambda t: t[0])
            for _sc, c in _cands[:200]:
                if c not in combos:
                    combos.append(c)
            # 新装备保护：权重未知（从没模拟过）的装备，逐槽位强制试一遍
            _unk = [i for i in items if i and i not in _w]
            for _g in _unk:
                for _slot in range(slots):
                    _c = cur[:]
                    _c[_slot] = _g
                    _nz = [x for x in _c if x]
                    if len(_nz) != len(set(_nz)):
                        continue
                    if _c not in combos:
                        combos.append(_c)"""
assert old in s, 'weighted pool anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('unknown-item protection added')
