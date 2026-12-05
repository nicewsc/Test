p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = "    def ask(lines, timeout=25.0, label=''):\n        if time.time() > _phase_deadline:\n            return []"
new = "    def ask(lines, timeout=25.0, label=''):\n        import calc_server\n        if time.time() > _phase_deadline:\n            return []"
assert old in s, 'ask head missing'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('ok: local import added')
