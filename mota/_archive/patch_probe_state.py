p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_tools\probe_eid93.py'
s = open(p, encoding='utf-8').read()
old = "st = live.read_state()"
new = """st = None
for _i in range(5):
    st = live.read_state()
    if st:
        break
    time.sleep(0.5)
if not st:
    raise SystemExit('state unreadable')"""
assert old in s
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('probe tolerant')
