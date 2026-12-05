p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()
old = "        if total <= 400:"
new = "        if total <= 900:"
assert old in s, 'threshold missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('full enumeration threshold 400 -> 900')
