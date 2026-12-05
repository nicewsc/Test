p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    for sid in skills:
        for slot in range(min(_max_slot, 12)):
            slot_tags.append('k%d_%d' % (slot, sid))"""
assert old in s, 'slot loop anchor'
new = """    _placed = set(int(x) for x in (st.get('combo') or []) if x)
    for sid in skills:
        if sid in _placed:
            continue
        for slot in range(min(_max_slot, 12)):
            slot_tags.append('k%d_%d' % (slot, sid))"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('placed-skill exclusion restored')
