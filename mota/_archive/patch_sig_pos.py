p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        str(st.get("map")),
        str(st.get("equips")),"""
assert old in s, 'sig anchor'
new = """        str(st.get("map")),
        str(st.get("x")),
        str(st.get("y")),
        str(st.get("equips")),"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('position added to refresh signature')
