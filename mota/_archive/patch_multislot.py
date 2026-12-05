p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    else:
        combos.append(cur[:])"""
new = """    else:
        # 3 格以上：当前 + 全部单格替换（坐标下降的候选集）
        combos.append(cur[:])
        for slot in range(slots):
            for g in items:
                if g == cur[slot]:
                    continue
                c = cur[:]
                c[slot] = g
                if c not in combos:
                    combos.append(c)"""
assert old in s, 'build_combos else branch missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('multi-slot coordinate candidates')
