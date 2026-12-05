p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = """        if base > 0 and d < base * 0.3:"""
new = """        if base is not None and 0 < base < 100000000 and d < base * 0.3:"""
assert old in s, 'guard base condition missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('guard ignores sentinel base')
