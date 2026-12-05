p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    for sid in skills:
        for slot in range(min(_max_slot, 12)):
            slot_tags.append('k%d_%d' % (slot, sid))"""
new = """    _cur_combo = st.get('combo') or []
    _placed = set(int(x) for x in _cur_combo if x)
    for sid in skills:
        # 已经摆在组合里的技能不再推荐（技能不可重复，换槽位极少是收益点）
        if sid in _placed:
            continue
        for slot in range(min(_max_slot, 12)):
            slot_tags.append('k%d_%d' % (slot, sid))"""
assert old in s, 'slot_tags block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('placed skills excluded from slot advice')
