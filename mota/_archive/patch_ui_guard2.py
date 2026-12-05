p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    # 技能类建议降幅超过 70%（含负数）视为不可信，直接判当前已最优
    try:
        if tag and str(tag)[:1] in ("c", "k", "s") and base > 0 and d < base * 0.3:
            return (0, "最优: 当前已最优", "", "", 0, "")
    except Exception:
        pass"""
new = """    # 降幅超过 70%（含负数）的推荐一律视为不可信，直接判当前已最优
    try:
        if base > 0 and d < base * 0.3:
            return (0, "最优: 当前已最优", "", "", 0, "")
    except Exception:
        pass"""
assert old in s, 'guard block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('guard applies to all recommendations')
