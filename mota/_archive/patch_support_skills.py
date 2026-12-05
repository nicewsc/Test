p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        if SKILL_TYPES.get(str(sid)) != "主动":
            continue"""
new = """        if SKILL_TYPES.get(str(sid)) not in ("主动", "支援"):
            continue"""
assert old in s, 'active skill type filter missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('support skills included')
