p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """            import random
            import surrogate
            rnd = random.Random(20251123)
            _w = surrogate.item_weights()
            try:
                _g = surrogate.greedy_combo(slots, items, _w)
                if _g not in combos:
                    combos.append(_g)
            except Exception:
                pass
            for _ in range(160):
                try:
                    c = surrogate.weighted_combo(slots, items, rnd, _w)
                except Exception:
                    c = [rnd.choice(items) for _ in range(slots)]"""
new = """            import itertools
            import surrogate
            _w = surrogate.item_weights()
            # 按权重取前 K 件做全组合，再按分数截断（比随机抽样更稳）
            _pool = sorted([i for i in items if i], key=lambda i: -_w.get(i, 0.0))
            _k = min(len(_pool), max(slots + 6, 12))
            _pool = _pool[:_k]
            _cands = []
            for c in itertools.combinations(_pool, slots):
                sc = sum(_w.get(i, 0.0) for i in c)
                _cands.append((sc, list(c)))
            _cands.sort(key=lambda t: -t[0])
            for _sc, c in _cands[:200]:
                if c not in combos:
                    combos.append(c)
            # 当前装备里不在池子里的，补进来做单槽替换
            for g in cur:
                if g and g not in _pool:
                    _pool.append(g)
            for slot in range(slots):
                for g in _pool:
                    if g == cur[slot]:
                        continue
                    c = cur[:]
                    c[slot] = g
                    nz = [x for x in c if x]
                    if len(nz) != len(set(nz)):
                        continue
                    if c not in combos:
                        combos.append(c)"""
assert old in s, 'random sampling block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('large-search sampling replaced by weighted combos')
