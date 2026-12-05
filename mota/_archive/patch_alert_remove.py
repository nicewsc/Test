p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        _ev0 = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None
        if _ev0 in _alert_evs:
            nm = "⚠" + nm
"""
assert old in s, 'alert marker anchor'
new = """        _ev0 = ev_pos.get(tuple(mpos)) if isinstance(mpos, (tuple, list)) else None
"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('glyph marker removed')
