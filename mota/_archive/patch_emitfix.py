p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 1) 阶段 E 不再把 'n' 当 tag
s = s.replace("        all_tags = ['n'] + slot_tags", "        all_tags = list(slot_tags)", 1)

# 2) _emit_current 先删 RESP，避免读到旧响应
old = """        seq = 'SEQ %d' % time.time_ns()
        with open(REQ, 'w', encoding='ascii') as f:
            f.write(seq + '\\n' + '\\n'.join(lines))"""
new = """        seq = 'SEQ %d' % time.time_ns()
        if os.path.exists(RESP):
            os.remove(RESP)
        with open(REQ, 'w', encoding='ascii') as f:
            f.write(seq + '\\n' + '\\n'.join(lines))"""
assert old in s, 'emit request block missing'
s = s.replace(old, new, 1)

open(p, 'w', encoding='utf-8').write(s)
print('emit waits for fresh response; phase E tag fixed')
