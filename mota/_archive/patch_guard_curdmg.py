p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    # 降幅超过 70%（含负数）的推荐一律视为不可信，直接判当前已最优
    try:
        if base is not None and 0 < base < 100000000 and d < base * 0.3:
            return (0, "最优: 当前已最优", "", "", 0, "")
    except Exception:
        pass"""
new = """    # 降幅超过 70%（含负数）的推荐一律视为不可信，直接判当前已最优
    try:
        if base is not None and 0 < base < 100000000 and d < base * 0.3:
            return (0, "最优: 当前已最优", "", "", 0, "")
        # 结果里的基准值缺失/无效时，用面板当前伤害兜底做同样检查
        if (base is None or base <= 0) and cur_dmg and cur_dmg > 0 \
                and d < cur_dmg * 0.3:
            return (0, "最优: 当前已最优", "", "", 0, "")
    except Exception:
        pass"""
assert old in s, 'guard block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('guard also uses cur_dmg when base invalid')
