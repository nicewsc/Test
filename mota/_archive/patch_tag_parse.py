p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """                        tag = parts[4] if len(parts) > 4 else ''
                        out.append((eid, tag, ids, dmg))"""
new = """                        # 响应格式：eid|evid|arr|dmg|sp|tag
                        tag = parts[5] if len(parts) > 5 else ''
                        out.append((eid, tag, ids, dmg))"""
assert old in s, 'ask tag parse missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('tag parse fixed (index 5)')
