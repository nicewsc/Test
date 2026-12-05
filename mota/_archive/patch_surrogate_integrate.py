p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """            import random
            rnd = random.Random(20251123)
            for _ in range(160):
                c = []
                for slot in range(slots):
                    c.append(rnd.choice(items))"""
new = """            import random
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
assert old in s, 'random sampling block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('build_combos uses surrogate weights')
