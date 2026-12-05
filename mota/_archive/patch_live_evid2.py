p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old1 = """    mons = {}
    for m in (st.get("allmobs") or []):
        nm = str(m.get("n", ""))
        if nm.startswith("怪物"):
            mons[(int(m["x"]), int(m["y"]))] = monster_id(nm)"""
new1 = """    mons = {}
    ev_pos = {}
    for m in (st.get("allmobs") or []):
        nm = str(m.get("n", ""))
        if nm.startswith("怪物"):
            mons[(int(m["x"]), int(m["y"]))] = monster_id(nm)
            try:
                ev_pos[(int(m["x"]), int(m["y"]))] = int(m.get("ev") or 0)
            except (TypeError, ValueError):
                ev_pos[(int(m["x"]), int(m["y"]))] = 0"""
assert old1 in s, 'mons block'
s = s.replace(old1, new1, 1)

old2 = """        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg) or bestgear_line(st, eid, dmg))"""
new2 = """        _ev = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None
        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg, _ev) or bestgear_line(st, eid, dmg))"""
assert old2 in s, 'call'
s = s.replace(old2, new2, 1)

old3 = """def gear_file_line(st, eid, cur_dmg):"""
new3 = """def gear_file_line(st, eid, cur_dmg, evid=None):"""
assert old3 in s, 'def'
s = s.replace(old3, new3, 1)

old4 = """                    rows[int(parts[0])] = (int(parts[1]), [int(x) for x in parts[2].split(",") if x != ""], int(parts[3]), parts[4] if len(parts) > 4 else "")"""
new4 = """                    _rev = int(parts[5]) if len(parts) > 5 and parts[5].strip().isdigit() else 0
                    rows[int(parts[0])] = (int(parts[1]), [int(x) for x in parts[2].split(",") if x != ""], int(parts[3]), parts[4] if len(parts) > 4 else "", _rev)"""
assert old4 in s, 'parse'
s = s.replace(old4, new4, 1)

old5 = """    rec = rows.get(int(eid))
    if rec is None:"""
new5 = """    rec = rows.get(int(eid))
    if rec is not None and evid and len(rec) > 4 and rec[4] and int(rec[4]) != int(evid):
        rec = None
    if rec is None:"""
assert old5 in s, 'lookup'
s = s.replace(old5, new5, 1)

old6 = """    base, ids, d, tag = rec"""
new6 = """    base, ids, d, tag = rec[:4]"""
assert old6 in s, 'unpack'
s = s.replace(old6, new6, 1)

open(p, 'w', encoding='utf-8').write(s)
print('ok: evid matching wired')
