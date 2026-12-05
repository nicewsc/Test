p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = "    detail = found[:2]"
assert old in s, 'detail anchor'
s = s.replace(old, "    detail = found[:3]", 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('live now details top 3')
