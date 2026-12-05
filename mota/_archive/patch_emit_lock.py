p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """def _emit_current(st, events, cur, slots, timeout=8.0):
    \"\"\"只算当前组合，给面板的「当前伤害」用\"\"\"
    if not events:
        return"""
new = """def _emit_current(st, events, cur, slots, timeout=8.0):
    \"\"\"只算当前组合，给面板的「当前伤害」用\"\"\"
    if not events:
        return
    # 正式计算持锁期间不要抢请求文件（会互相覆盖 RESP）
    if os.path.exists(LOCK):
        return"""
assert old in s, '_emit_current head missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('emit skips while lock held')
