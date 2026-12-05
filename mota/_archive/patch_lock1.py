p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

start = s.find('        else:\n            # 组合爆炸：当前 + 全部单格替换 + 双格随机采样')
end = s.find('    if cur not in combos:', start)
assert start > 0 and end > start, (start, end)

block = """        else:
            # 组合爆炸：锁定首格（武器位），枚举其余格 + 单格替换 + 权重排序截断
            import itertools
            import surrogate
            _w = surrogate.item_weights()
            combos.append(cur[:])
            for slot in range(slots):
                for g in items:
                    if g == cur[slot]:
                        continue
                    c = cur[:]
                    c[slot] = g
                    nz = [x for x in c if x]
                    if len(nz) != len(set(nz)):
                        continue
                    if c not in combos:
                        combos.append(c)
            lock = 1 if slots >= 5 else 0
            fixed = cur[:lock]
            rest = slots - lock
            _cands = []
            for c in itertools.combinations_with_replacement(items, rest):
                cand = list(fixed) + list(c)
                nz = [x for x in cand if x]
                if len(nz) != len(set(nz)):
                    continue
                if cand in combos:
                    continue
                _cands.append((sum(_w.get(i, 0.0) for i in cand), cand))
            _cands.sort(key=lambda t: t[0])
            for _sc, cand in _cands[:120]:
                combos.append(cand)
            # 新装备保护：权重未知的装备逐槽强制试
            _unk = [i for i in items if i and i not in _w]
            for _g in _unk:
                for _slot in range(slots):
                    _c = cur[:]
                    _c[_slot] = _g
                    _nz = [x for x in _c if x]
                    if len(_nz) != len(set(_nz)):
                        continue
                    if _c not in combos:
                        combos.append(_c)
            combos = combos[:160]
"""
s = s[:start] + block + s[end:]
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('lock-first + capped enumeration installed')
