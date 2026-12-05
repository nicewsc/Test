p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    rec = rows.get(int(eid))
    if rec is None:
        return (0, "最优: 计算中...", "", "", 0, "")"""
new = """    rec = rows.get(int(eid))
    if rec is None:
        # 文件存在且新鲜却没有这一行 → 被偏差过滤跳过了，不是还在算
        return (0, "最优: 无法计算", "", "", 0, "")"""
assert old in s, 'missing row block not found'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('missing row shows 无法计算')
