p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """                    for a in skills:
                        for b in skills:
                            # 游戏允许部分技能重复摆放，不再排除相同技能
                            pairs.append((i, a, j, b))"""
new = """                    for a in skills:
                        for b in skills:
                            # 技能默认不可重复摆放（部分技能可重复，但无法从数据判断）
                            if a == b:
                                continue
                            pairs.append((i, a, j, b))"""
assert old in s, 'F pairs skill loop missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('duplicate skills disallowed again')
