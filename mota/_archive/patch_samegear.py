p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """    base, ids, d, tag = rec
    if d == -1 or d >= 9999999999999:"""
new = """    base, ids, d, tag = rec
    # 推荐装备和当前一致却没有技能 tag，却给出不同数值 → 用当前值兜底
    try:
        cur_ids = [int(x) for x in (st.get('equips') or [])[:len(ids)]]
        if not tag and ids[:len(cur_ids)] == cur_ids and base is not None and d != base:
            d = base
    except (TypeError, ValueError, IndexError):
        pass
    if d == -1 or d >= 9999999999999:"""
assert old in s, 'gear rec block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('same-equipment guard added')
