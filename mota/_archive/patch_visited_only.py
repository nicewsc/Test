import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
p = os.path.join(P, 'live.py')
s = open(p, encoding='utf-8').read()

old = """                if to not in known_maps and depth > 0:
                    continue"""
new = """                if to not in known_maps:
                    continue"""
assert old in s, 'known maps condition missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('cross list: visited maps only')
