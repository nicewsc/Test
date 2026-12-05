p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

helper = '''
SKILL_SP = {}
try:
    _db = json.load(open(os.path.join(HERE, 'out', 'database.json'), encoding='utf-8'))
    for _i, _row in enumerate(_db.get('Skills') or []):
        if _row and _row.get('sp_cost') is not None:
            try:
                SKILL_SP[_i] = int(_row.get('sp_cost') or 0)
            except (TypeError, ValueError):
                pass
except Exception:
    SKILL_SP = {}

'''
if 'SKILL_SP' not in s:
    anchor = 'def active_skills(st):'
    assert anchor in s
    s = s.replace(anchor, helper + '\n' + anchor, 1)

old = """def active_skills(st):
    out = []
    for sid in (st.get("skills") or []):
        try:
            sid = int(sid)
        except (TypeError, ValueError):
            continue
        if SKILL_TYPES.get(str(sid)) == "主动":
            out.append(sid)
    return out"""
new = """def active_skills(st):
    out = []
    try:
        maxsp = int(float(st.get('maxsp') or 0))
    except (TypeError, ValueError):
        maxsp = 0
    for sid in (st.get("skills") or []):
        try:
            sid = int(sid)
        except (TypeError, ValueError):
            continue
        if SKILL_TYPES.get(str(sid)) != "主动":
            continue
        cost = SKILL_SP.get(sid, 0)
        if maxsp > 0 and cost > maxsp:
            continue
        out.append(sid)
    return out"""
assert old in s, 'active_skills block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('filter skills by SP')
