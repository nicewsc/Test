p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

s = s.replace('_phase_deadline = time.time() + 45.0', '_phase_deadline = time.time() + 180.0', 1)
s = s.replace("resA = ask(lines, 15.0, 'A')", "resA = ask(lines, 90.0, 'A')", 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('A timeout raised to 90s, deadline 180s')
