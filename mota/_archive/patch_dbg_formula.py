p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """                    '@ehpini', '@ehpmax', '@eturn', '@eattackcount']"""
assert old in s, 'fields anchor'
new = """                    '@ehpini', '@ehpmax', '@eturn', '@eattackcount',
                    '@md', '@mshield', '@mphysicaldef', '@mdecdamage',
                    '@mmiss', '@mcrit', '@ecrit', '@enodamage', '@ecombo']"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('formula debug fields added')
