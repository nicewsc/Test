p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """    if ratio < 1.0:
        return ("危险", str(dmg), 3)
    return ("无法战胜", str(dmg), 4)"""
assert old in s, 'verdict anchor'
new = """    if ratio < 1.0:
        return ("危险", str(dmg), 3)
    # 临界：超出最大生命一点点（约 0.2% 或 30 点内），模拟误差可能翻转结论
    if dmg - hp <= max(30, int(hp * 0.002)):
        return ("临界", str(dmg), 3)
    return ("无法战胜", str(dmg), 4)"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('critical-band verdict added')
