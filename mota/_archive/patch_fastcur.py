p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

fn = '''
def _emit_current(st, events, cur, slots, timeout=8.0):
    """只算当前组合，让面板的「当前伤害」尽快刷新（计算器会顺手写 dsh_mobexact.txt）。"""
    if not events:
        return
    lines = []
    payload = ','.join(str(x) for x in cur)
    for eid, evid in events:
        lines.append('%d|%s|%d|%d' % (eid, payload, slots, evid))
    try:
        import calc_server
        seq = 'SEQ %d' % time.time_ns()
        with open(REQ, 'w', encoding='ascii') as f:
            f.write(seq + '\\n' + '\\n'.join(lines))
        calc_server.ensure()
        t0 = time.time()
        while time.time() - t0 < timeout:
            if os.path.exists(RESP):
                return
            time.sleep(0.05)
    except Exception:
        pass

'''
anchor = 'def _three_phase('
assert anchor in s
s = s.replace(anchor, fn + '\n' + anchor, 1)

old = """    st = live.read_state()
    if not st:
        return []
    _wait_world()"""
new = """    st = live.read_state()
    if not st:
        return []
    _wait_world()
    try:
        _ev = monster_events(st)
        _cur = [int(x) for x in (st.get('equips') or [])]
        _slots = int(st.get('slots') or 2)
        _emit_current(st, _ev, _cur, _slots)
    except Exception:
        pass"""
assert old in s, 'refresh head missing'
s = s.replace(old, new, 1)

open(p, 'w', encoding='utf-8').write(s)
print('fast current-damage pass added')
