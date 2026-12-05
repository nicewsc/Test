import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

s = s.replace("    _phase_deadline = time.time() + 45.0",
              "    _phase_deadline = time.time() + 150.0")
s = s.replace("resA = ask(lines, 15.0, 'A')", "resA = ask(lines, 60.0, 'A')")
s = s.replace("res = ask(lines, 15.0, 'C')", "res = ask(lines, 30.0, 'C')")
s = s.replace("ask(lines, 18.0, 'C')", "ask(lines, 30.0, 'C')")

open(p, 'w', encoding='utf-8').write(s)
print('phase timeouts relaxed')
