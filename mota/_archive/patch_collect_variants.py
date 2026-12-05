p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\collect.py'
s = open(p, encoding='utf-8').read()

old = """        slots, cur, combos = gear_calc.build_combos(st)"""
new = """        slots = int(st.get('slots') or 2)
        cur = [int(x) if x else 0 for x in (st.get('equips') or [])][:slots]
        while len(cur) < slots:
            cur.append(0)
        owned = list(st.get('weapons') or []) + list(st.get('armors') or []) + [g for g in cur if g]
        items = [0] + sorted(set(int(g) for g in owned))
        combos = [cur[:]]
        for slot in range(slots):
            for g in items:
                if g == cur[slot]:
                    continue
                c = cur[:]
                c[slot] = g
                if c not in combos:
                    combos.append(c)
        combos = combos[:60]"""
assert old in s, 'combos line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('collect generates single-slot variants')
