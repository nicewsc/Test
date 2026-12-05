import zlib

import inject_state5 as m

CALC = r'C:\Users\wsc\Desktop\MagicTower\helper\calc\Data\Scripts.rxdata'
scripts, obj = m.load_raw(CALC)

changed = 0
for e in obj:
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

if changed:
    with open(CALC, 'wb') as f:
        f.write(m.dump(scripts))
    print('patched', changed, 'script(s) in calc copy')
else:
    print('nothing patched')
