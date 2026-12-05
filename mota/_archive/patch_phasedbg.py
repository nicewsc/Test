p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                              ('|' + t2) if t2 else '')
                          for e, b, i2, d2, t2 in rows))"""
new = """    try:
        dbg = {
            'cur': cur, 'slots': slots,
            'A': len(bestA), 'B': len(bestB), 'C': len(bestC),
            'D': len(bestD), 'E': len(bestE),
            'near': near if 'near' in dir() else [],
        }
        json.dump(dbg, open(os.path.join(HERE, 'out', 'phase_debug.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False)
    except Exception:
        pass

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                              ('|' + t2) if t2 else '')
                          for e, b, i2, d2, t2 in rows))"""
assert old in s, 'write block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('phase debug written')
