p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    slot_tags = []
    for sid in skills:
        for slot in range(10):
            slot_tags.append('k%d_%d' % (slot, sid))"""
new = """    slot_tags = []
    try:
        _max_slot = int(os.environ.get('DSH_SKILL_SLOTS', '2'))
    except ValueError:
        _max_slot = 2
    for sid in skills:
        for slot in range(min(_max_slot, 10)):
            slot_tags.append('k%d_%d' % (slot, sid))"""
assert old in s, 'slot_tags block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('skill slots limited to 2')
