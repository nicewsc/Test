import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """def ensure_skill_costs(st, events, cur, slots):
    costs = _load_costs()
    changed = False"""
new = """def ensure_skill_costs(st, events, cur, slots):
    costs = _load_costs()
    try:
        ctx = '%s|%s' % (int(float(st.get('level') or 0)), int(float(st.get('maxsp') or 0)))
    except (TypeError, ValueError):
        ctx = ''
    if costs.get('__ctx__') != ctx:
        for k in list(costs):
            if k != '__ctx__':
                del costs[k]
        costs['__ctx__'] = ctx
    changed = False"""
assert old in s, 'ensure_skill_costs head missing'
s = s.replace(old, new, 1)

old2 = """    for sid in (st.get('skills') or []):
        sid = int(sid)
        if str(sid) not in costs:"""
new2 = """    for sid in (st.get('skills') or []):
        sid = int(sid)
        if str(sid) not in costs or str(sid) == '__ctx__':"""
assert old2 in s, 'costs loop missing'
s = s.replace(old2, new2, 1)

old3 = """        if costs is not None:
            c = costs.get(str(sid))"""
new3 = """        if costs is not None:
            c = costs.get(str(sid)) if isinstance(costs, dict) else None"""
assert old3 in s, 'active costs lookup missing'
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('skill cost context invalidation')
