import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

helper = '''
COST_FILE = os.path.join(HERE, 'out', 'skill_costs.json')


def _load_costs():
    try:
        with open(COST_FILE, encoding='utf-8') as f:
            return json.load(f) or {}
    except Exception:
        return {}


def _save_costs(d):
    try:
        _atomic_write(COST_FILE, json.dumps(d, ensure_ascii=False))
    except Exception:
        pass


def _read_exact_sp():
    try:
        with open(os.path.join(IO, 'dsh_mobexact.txt'), encoding='utf-8') as f:
            for line in f:
                p2 = line.strip().split('|')
                if len(p2) >= 4:
                    return int(p2[2])
    except Exception:
        pass
    return None


def _probe_skill_sp(st, events, cur, slots, sid, timeout=8.0):
    """实测某技能放在槽1时的耗蓝增量。"""
    if not events:
        return None
    eid, evid = events[0]
    payload = ','.join(str(x) for x in cur)

    import calc_server

    def ask(tag):
        if os.path.exists(RESP):
            os.remove(RESP)
        line = '%d|%s|%d|%d' % (eid, payload, slots, evid)
        if tag:
            line += '|' + tag
        with open(REQ, 'w', encoding='ascii') as f:
            f.write('SEQ %d\\n%s' % (time.time_ns(), line))
        calc_server.ensure()
        t0 = time.time()
        while time.time() - t0 < timeout:
            if os.path.exists(RESP):
                return _read_exact_sp()
            time.sleep(0.05)
        return None

    base = ask('')
    if base is None:
        return None
    sp = ask('k0_%d' % sid)
    if sp is None:
        return None
    return max(0, sp - base)


def ensure_skill_costs(st, events, cur, slots):
    costs = _load_costs()
    changed = False
    for sid in (st.get('skills') or []):
        sid = int(sid)
        if str(sid) not in costs:
            v = _probe_skill_sp(st, events, cur, slots, sid)
            if v is not None:
                costs[str(sid)] = v
                changed = True
    if changed:
        _save_costs(costs)
    return costs

'''
anchor = 'def active_skills(st):'
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

# active_skills 增加蓝量过滤
old = """def active_skills(st):
    out = []"""
new = """def active_skills(st, costs=None):
    out = []"""
assert old in s, 'active_skills def missing'
s = s.replace(old, new, 1)

old2 = """        out.append(sid)
    return out"""
new2 = """        if costs is not None:
            c = costs.get(str(sid))
            try:
                mp = int(float(st.get('sp') or 0))
            except (TypeError, ValueError):
                mp = 0
            if c is not None and c > mp:
                continue
        out.append(sid)
    return out"""
assert old2 in s, 'active_skills return missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('skill cost probing + mp filter added')
