p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = "def _emit_current(st, events, cur, slots, timeout=8.0):\n"
new = ("def _emit_current(st, events, cur, slots, timeout=8.0):\n"
       "    # 正式计算持锁期间不要抢请求文件（会互相覆盖 RESP）\n"
       "    if os.path.exists(LOCK):\n"
       "        return\n")
assert old in s, 'emit def line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('emit lock guard inserted')
