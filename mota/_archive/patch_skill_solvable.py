p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    if d == -1 or d >= 9999999999999:
        return (0, "最优: 无法计算", "", "", 0, "")"""
new = """    if d >= 9999999999999 and tag:
        return (1, "最优: 技能可解", "—", "", 2, tag)
    if d == -1 or d >= 9999999999999:
        return (0, "最优: 无法计算", "", "", 0, "")"""
assert old in s, 'uncomputable branch missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('skill-solvable label added')
