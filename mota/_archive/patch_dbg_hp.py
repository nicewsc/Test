p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """                    '@mhp', '@mhpini']"""
assert old in s, 'tail anchor'
new = """                    '@mhp', '@mhpini', '@emaxhp', '@eskill', '@ecrit', '@mcthi',
                    '@ehpini', '@ehpmax', '@eturn', '@eattackcount']"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('extra hp fields')
