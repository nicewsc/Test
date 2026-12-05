p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    else:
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
new = """    else:
        combos.append(cur[:])
        if slots >= 4:
            # 4 格以上：当前 + 单格替换（限量 40 组，避免爆炸）
            for slot in range(slots):
                for g in items:
                    if g == cur[slot]:
                        continue
                    c = cur[:]
                    c[slot] = g
                    if c not in combos:
                        combos.append(c)
                    if len(combos) >= 40:
                        break
                if len(combos) >= 40:
                    break"""
assert old in s, 'multi-slot block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('multi-slot only for 4+ with cap 40')
