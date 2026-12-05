p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    else:
        import math
        total = math.comb(len(items) + slots - 1, slots)
        if total <= 400:
            # 组合数可控：直接全枚举（允许重复装备）
            import itertools
            for c in itertools.combinations_with_replacement(items, slots):
                nz = [x for x in c if x]
                if len(nz) != len(set(nz)):
                    continue
                combos.append(list(c))
        else:
            combos.append(cur[:])
        if total > 400 and slots >= 4:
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
new = """    else:
        import math
        total = math.comb(len(items) + slots - 1, slots)
        if total <= 400:
            # 组合数可控：直接全枚举（允许重复装备）
            import itertools
            for c in itertools.combinations_with_replacement(items, slots):
                nz = [x for x in c if x]
                if len(nz) != len(set(nz)):
                    continue
                combos.append(list(c))
        else:
            # 组合爆炸：当前 + 全部单格替换 + 双格随机采样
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
            import random
            rnd = random.Random(20251123)
            for _ in range(160):
                c = []
                for slot in range(slots):
                    c.append(rnd.choice(items))
                nz = [x for x in c if x]
                if len(nz) != len(set(nz)):
                    continue
                if c not in combos:
                    combos.append(c)
            combos = combos[:200]"""
assert old in s, 'multi-slot branch missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('3-6 slot candidate strategy updated')
