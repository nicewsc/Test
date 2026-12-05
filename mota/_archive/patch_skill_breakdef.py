p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    near_pos = set(e for e in near if bestA.get(e, (None, 0))[1] > 0)"""
new = """    # 普攻打不动的怪（伤害 ≤0）也参与技能搜索：技能可能是固定伤害/破防
    near_pos = set(e for e in near
                   if bestA.get(e, (None, 0))[1] > 0 or skills)"""
assert old in s, 'near_pos line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('skill search includes unbreakable-defense monsters')
