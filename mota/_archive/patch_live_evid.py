p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

# 1) 记录坐标 -> 事件 id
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
assert old1 in s, 'mons block missing'
s = s.replace(old1, new1, 1)

# 2) 调用时带上事件 id
old2 = """        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg) or bestgear_line(st, eid, dmg))"""
new2 = """        _ev = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None
        bg = None if not SHOW_BEST else (gear_file_line(st, eid, dmg, _ev) or bestgear_line(st, eid, dmg))"""
assert old2 in s, 'gear_file_line call missing'
s = s.replace(old2, new2, 1)

# 3) gear_file_line 增加 evid 参数与校验
old3 = """def gear_file_line(st, eid, cur_dmg):"""
new3 = """def gear_file_line(st, eid, cur_dmg, evid=None):"""
assert old3 in s
s = s.replace(old3, new3, 1)

old4 = """                try:
                    rows[int(parts[0])] = (int(parts[1]), [int(x) for x in parts[2].split(",") if x != ""], int(parts[3]))"""
new4 = """                try:
                    _rev = int(parts[5]) if len(parts) > 5 and parts[5].strip().isdigit() else 0
                    rows[int(parts[0])] = (int(parts[1]), [int(x) for x in parts[2].split(",") if x != ""], int(parts[3]), _rev)"""
assert old4 in s, 'row parse missing'
s = s.replace(old4, new4, 1)

old5 = """    rec = rows.get(int(eid))
    if rec is None:"""
new5 = """    rec = rows.get(int(eid))
    if rec is not None and evid and len(rec) > 3 and rec[3] and int(rec[3]) != int(evid):
        rec = None
    if rec is None:"""
assert old5 in s, 'rec lookup missing'
s = s.replace(old5, new5, 1)

old6 = """    base, ids, d, tag = rec"""
new6 = """    base, ids, d, tag = rec[:4]"""
assert old6 in s, 'rec unpack missing'
s = s.replace(old6, new6, 1)

open(p, 'w', encoding='utf-8').write(s)
print('panel matches rows by event id')
