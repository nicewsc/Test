p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\collect.py'
s = open(p, encoding='utf-8').read()

old = """        combos = combos[:60]"""
new = """        combos = combos[:60]
        # 追加随机组合（覆盖两格以上同时变化的情况）
        import random
        rnd = random.Random(20251122)
        for _ in range(160):
            c = []
            for slot in range(slots):
                c.append(rnd.choice(items))
            if c not in combos:
                combos.append(c)"""
assert old in s, 'combos cap line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('random combos added')
