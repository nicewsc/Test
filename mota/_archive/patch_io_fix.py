p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
s = open(p, encoding='utf-8').read()
old = "os.path.join(IO, 'calc.lock')"
new = "os.path.join(live.IO, 'calc.lock')"
assert old in s, 'IO reference not found'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('fixed IO reference')
