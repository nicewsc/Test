p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """def ensure_skill_costs(st, events, cur, slots):
    costs = _load_costs()"""
new = """def ensure_skill_costs(st, events, cur, slots):
    costs = _load_costs()
    # 蓝量太低时技能会被游戏跳过，测不出真实耗蓝 → 不更新，沿用旧值
    try:
        _mp = float(st.get('sp') or 0)
        _maxmp = float(st.get('maxsp') or 0)
    except (TypeError, ValueError):
        _mp, _maxmp = 0.0, 0.0
    if _maxmp > 0 and _mp < _maxmp * 0.5:
        return costs"""
assert old in s, 'ensure_skill_costs head missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('cost probing only when mp >= 50%')
