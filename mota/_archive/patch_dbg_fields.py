p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\calc_server2.rb.txt'
s = open(p, encoding='utf-8').read()

old = """          fields = ['@efight', '@efightvalue', '@atk', '@eatk', '@ecanattack',
                    '@ebkb', '@ehp', '@edamage', '@estatus', '@mequip',
                    '@mlevel', '@turncount', '@ecombo', '@nowin',
                    '@mcombo', '@oldmcombo', '@mtd', '@mtd2', '@esd', '@pcs',
                    '@getd', '@estatus87']"""
assert old in s, 'fields anchor'
new = """          fields = ['@efight', '@efightvalue', '@atk', '@eatk', '@ecanattack',
                    '@ebkb', '@ehp', '@edamage', '@estatus', '@mequip',
                    '@mlevel', '@turncount', '@ecombo', '@nowin',
                    '@mcombo', '@oldmcombo', '@mtd', '@mtd2', '@esd', '@pcs',
                    '@getd', '@estatus87', '@ecrit', '@ecritvalue', '@enodamage',
                    '@edecmagic', '@ea', '@ed', '@emakedamage', '@ehudun',
                    '@oldecombo', '@mcrit', '@mcthi', '@ma', '@pdef', '@mdef',
                    '@mhp', '@mhpini']"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('debug fields extended')
