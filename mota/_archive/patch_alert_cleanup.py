p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    try:
        _alert_evs = set(int(x) for x in ((st.get('vsel') or {}).get('142') or []))
    except (TypeError, ValueError):
        _alert_evs = set()
"""
assert old in s, 'dead alert block'
s = s.replace(old, '', 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('dead alert code removed')
