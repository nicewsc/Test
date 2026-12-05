p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        # 普攻判负（哨兵）时，优先展示带技能的方案
        if _base2 is not None and _base2 >= 100000000:
            _tagged = [c for c in cands if c[2]]
            if _tagged:
                cands = _tagged"""
new = """        # 普攻判负（哨兵）时，优先展示「有限的」技能方案
        # 若技能方案也溢出，则保留装备方案（如加速手套解除攻速负）
        if _base2 is not None and _base2 >= 100000000:
            _tagged = [c for c in cands if c[2] and 0 <= c[0] < 100000000]
            if _tagged:
                cands = _tagged"""
assert old in s, 'prefer-tag block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('prefer-tag only for finite tagged candidates')
