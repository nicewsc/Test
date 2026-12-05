import zlib

import inject_state5 as m

CALC = r'C:\Users\wsc\Desktop\MagicTower\helper\calc\Data\Scripts.rxdata'
scripts, obj = m.load_raw(CALC)

changed = 0
for e in obj:
    if e[1] == b'\xb1\xac\xd5\xbd\xca\xf4\xd0\xd4\xb3\xf5\xca\xbc\xbb\xaf':
        pass
for idx, e in enumerate(obj):
    src = e[2]
    src = src.raw if hasattr(src, 'raw') else src
    try:
        code = zlib.decompress(src).decode('utf-8', 'replace')
    except Exception:
        continue
    if '@mcombo=@actor.atkspeed' in code:
        newcode = code.replace('@mcombo=@actor.atkspeed',
                               '@mcombo=[@actor.atkspeed,1].max', 1)
        e[2] = zlib.compress(newcode.encode('utf-8'))
        changed += 1
        print('patched script index', idx)

if changed:
    m.save_raw(CALC, scripts, obj)
    print('saved', CALC)
else:
    print('nothing patched')
