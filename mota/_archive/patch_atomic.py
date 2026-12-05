import os
import re

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def atomic_helper(path='gear_calc.py'):
    p = os.path.join(P, path)
    s = open(p, encoding='utf-8').read()
    if 'def _atomic_write(' in s:
        return
    helper = '''
def _atomic_write(path, text):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(tmp, path)

'''
    anchor = 'def _three_phase('
    s = s.replace(anchor, helper + '\n' + anchor, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('helper added to', path)


atomic_helper()

p = os.path.join(P, 'gear_calc.py')
s = open(p, encoding='utf-8').read()

# 1) three-phase 输出
old = """    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                              ('|' + t2) if t2 else '')
                          for e, b, i2, d2, t2 in rows))"""
new = """    _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                                    ('|' + t2) if t2 else '')
                                  for e, b, i2, d2, t2 in rows))"""
assert old in s, 'three-phase write missing'
s = s.replace(old, new, 1)

# 2) 快速路径输出
old2 = """            with open(OUT, 'w', encoding='utf-8') as f:
                f.write('\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                                      ('|' + t2) if t2 else '')
                                  for e, b, i2, d2, t2 in rows))"""
new2 = """            _atomic_write(OUT, '\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                                            ('|' + t2) if t2 else '')
                                          for e, b, i2, d2, t2 in rows))"""
assert old2 in s, 'quick write missing'
s = s.replace(old2, new2, 1)

# 3) mobcur 输出
old3 = """        with open(os.path.join(IO, 'dsh_mobcur.txt'), 'w', encoding='utf-8') as f:
            f.write('\\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))"""
new3 = """        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),
                      '\\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))"""
assert old3 in s, 'mobcur write missing'
s = s.replace(old3, new3, 1)

open(p, 'w', encoding='utf-8').write(s)
print('gear_calc atomic writes')

# cross_exact
cp = os.path.join(P, 'cross_exact.py')
c = open(cp, encoding='utf-8').read()
oldc = """    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\\n'.join('%d|%d' % (e, d) for e, d in sorted(best.items())))"""
newc = """    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write('\\n'.join('%d|%d' % (e, d) for e, d in sorted(best.items())))
    os.replace(tmp, OUT)"""
assert oldc in c, 'cross write missing'
c = c.replace(oldc, newc, 1)
open(cp, 'w', encoding='utf-8').write(c)
print('cross atomic write')
