p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    slot_tags = []
    _max_slot = min(12, int(st.get('max_slot') or 12))"""
if old not in s:
    # 找不到就打印上下文，方便定位
    idx = s.find('slot_tags = [')
    print('anchor missing, context:')
    print(s[max(0, idx - 300):idx + 500])
    raise SystemExit(1)

new = """    slot_tags = []
    _max_slot = min(12, int(st.get('max_slot') or 12))
    _placed = set(int(x) for x in (st.get('combo') or []) if x)"""
s = s.replace(old, new, 1)

old2 = """        for slot in range(min(_max_slot, 12)):
            slot_tags.append('k%d_%d' % (slot, sid))"""
assert old2 in s, 'slot loop anchor'
new2 = """        if sid in _placed:
            continue
        for slot in range(min(_max_slot, 12)):
            slot_tags.append('k%d_%d' % (slot, sid))"""
s = s.replace(old2, new2, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('placed-skill exclusion restored')
