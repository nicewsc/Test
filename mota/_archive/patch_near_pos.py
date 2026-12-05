p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            json.dump([e for _d, _p, e, _g in detail if e is not None], _f)"""
assert old in s, 'near write anchor'
new = """            json.dump({'pos': [int(st.get('x') or 0), int(st.get('y') or 0)],
                       'map': int(st.get('map') or 0),
                       'eids': [e for _d, _p, e, _g in detail if e is not None]}, _f)"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('near.json now carries position')
