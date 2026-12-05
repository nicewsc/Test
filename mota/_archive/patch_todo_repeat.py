p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\TODO.md'
s = open(p, encoding='utf-8').read()
old = '⬜ 可重复技能：个别技能允许放多次，目前唯一性约束会清掉'
new = '✅ 可重复技能（双技能组合允许同一技能）'
assert old in s, 'repeat skill line missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('marked repeat skill done')
