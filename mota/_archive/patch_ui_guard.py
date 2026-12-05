p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    base, ids, d, tag = rec
    if d == -1 or d >= 9999999999999:
        return (0, "最优: 无法计算", "", "", 0, "")"""
new = """    base, ids, d, tag = rec
    if d == -1 or d >= 9999999999999:
        return (0, "最优: 无法计算", "", "", 0, "")
    # 技能类建议降幅超过 70%（含负数）视为不可信，直接判当前已最优
    try:
        if tag and str(tag)[:1] in ("c", "k", "s") and base > 0 and d < base * 0.3:
            return (0, "最优: 当前已最优", "", "", 0, "")
    except Exception:
        pass"""
assert old in s, 'gear rec block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('UI guard added')
