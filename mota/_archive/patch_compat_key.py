p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\compat_check.py'
s = open(p, encoding='utf-8').read()
old = "'atk', 'dfn', 'hp', 'maxhp', 'allmobs'"
new = "'atk', 'defv', 'hp', 'maxhp', 'allmobs'"
assert old in s
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('key fixed')
