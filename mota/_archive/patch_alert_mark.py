p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    _cmap = {}
    _pmap = {}
    detail = found[:2]"""
assert old in s, 'detail anchor'
new = """    _cmap = {}
    _pmap = {}
    try:
        _alert_evs = set(int(x) for x in ((st.get('vsel') or {}).get('142') or []))
    except (TypeError, ValueError):
        _alert_evs = set()
    detail = found[:2]"""
s = s.replace(old, new, 1)

old2 = """        nm = str(DB["Enemies"][eid].get("name") or eid).split(":")[0]
        if isinstance(dmg, int) and dmg >= 100000000 and eid in _skill_eids:"""
assert old2 in s, 'name anchor'
new2 = """        nm = str(DB["Enemies"][eid].get("name") or eid).split(":")[0]
        _ev0 = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None
        if _ev0 in _alert_evs:
            nm = "⚠" + nm
        if isinstance(dmg, int) and dmg >= 100000000 and eid in _skill_eids:"""
s = s.replace(old2, new2, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('alert marker added to nearby monsters')
