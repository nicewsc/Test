p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

assert 'if total <= 400:' in s, 'threshold'
s = s.replace('if total <= 400:', 'if total <= 1500:', 1)

old = """            import random
            rnd = random.Random(20251123)
            for _ in range(160):
                c = []
                for slot in range(slots):
                    c.append(rnd.choice(items))
                nz = [x for x in c if x]
                if len(nz) != len(set(nz)):
                    continue
                if c not in combos:
                    combos.append(c)"""
new = """            import itertools
            import surrogate
            _w = surrogate.item_weights()
            _pool = sorted([i for i in items if i], key=lambda i: _w.get(i, 0.0))
            _k = min(len(_pool), max(slots + 6, 12))
            _pool = _pool[:_k]
            _cands = []
            for c in itertools.combinations(_pool, slots):
                _cands.append((sum(_w.get(i, 0.0) for i in c), list(c)))
            _cands.sort(key=lambda t: t[0])
            for _sc, c in _cands[:200]:
                if c not in combos:
                    combos.append(c)"""
assert old in s, 'random block'
s = s.replace(old, new, 1)

anchor = """        if not cands:
            continue"""
ins = """        _cur_skills = set(int(x) for x in (st.get('combo') or []) if x)

        def _is_permute(c):
            tg = c[2] or ''
            if not tg.startswith('c'):
                return False
            try:
                arrp = [int(x) for x in tg[1:].split(',') if x not in ('', '-1')]
            except ValueError:
                return False
            return set(x for x in arrp if x > 0) == _cur_skills

        cands = [c for c in cands if not _is_permute(c)]
        if not cands:
            continue"""
assert anchor in s, 'cands anchor'
s = s.replace(anchor, ins, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('consolidated patch applied (normalized newlines)')
