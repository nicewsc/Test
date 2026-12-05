p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    black = load_blacklist()
    skills = active_skills(st)"""
new = """    black = load_blacklist()
    try:
        _costs = ensure_skill_costs(st, events, cur, slots)
    except Exception:
        _costs = {}
    skills = active_skills(st, _costs)"""
assert old in s, 'three_phase skills line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('three-phase uses mp costs')
