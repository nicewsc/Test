p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old1 = """    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                                    ('|' + t2) if t2 else '')
                                  for e, b, i2, d2, t2 in rows))"""
new1 = """    _evm = dict(monster_events(st))
    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s|%d' % (e, b, ','.join(str(x) for x in i2), d2,
                                                    ('|' + t2) if t2 else '',
                                                    int(_evm.get(e) or 0))
                                  for e, b, i2, d2, t2 in rows))"""
assert old1 in s, 'full write missing'
s = s.replace(old1, new1, 1)

old2 = """            _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                                            ('|' + t2) if t2 else '')
                                          for e, b, i2, d2, t2 in rows))"""
new2 = """            _evm2 = dict(monster_events(st))
            _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s|%d' % (e, b, ','.join(str(x) for x in i2), d2,
                                                            ('|' + t2) if t2 else '',
                                                            int(_evm2.get(e) or 0))
                                          for e, b, i2, d2, t2 in rows))"""
assert old2 in s, 'quick write missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('evid written into gear rows')
