p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    if cur_dmg is None:
        return (0, "预估: %s" % names, "", "", 0, "")
    est = int(round(cur_dmg + _sc(pool) - _sc(cur)))
    return (0, "预估: %s  ≈%d" % (names, est), "", "", 0, "")"""
new = """    if cur_dmg is None:
        return (0, "预估: %s" % names, "", "", 0, "")
    est = int(round(cur_dmg + _sc(pool) - _sc(cur)))
    # 线性外推容易飞出天际，超范围就不显示数字
    cap = max(10000, abs(int(cur_dmg)) * 3)
    if est < -cap or est > cap:
        return (0, "预估: %s" % names, "", "", 0, "")
    return (0, "预估: %s  ≈%d" % (names, est), "", "", 0, "")"""
assert old in s
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('preview clamp added')
