p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    if rec is None:
        # 文件存在且新鲜却没有这一行 → 被偏差过滤跳过了，不是还在算
        return (0, "最优: 计算中…", "", "", 0, "")"""
assert old in s, 'rec none anchor'
new = """    if rec is None:
        # 只有最近的几只怪会预算最优，远处的没有行是正常的
        return (0, "最优: 仅近处计算", "", "", 0, "")"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('missing-row label changed')
