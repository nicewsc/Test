import re, zlib, sys

paths = [
    r'C:\Users\wsc\Desktop\never-revive-calc\Data\Scripts.rxdata',
    r'C:\Users\wsc\Desktop\never-revive-calc\Data\CommonEvents.rxdata',
]
needles = [b'$R_Key_F)', b'$R_Key_F ', b'$R_Key_F,', b'Kboard.trigger?($R_Key_F)']
for p in paths:
    b = open(p, 'rb').read()
    print(p.split('\\')[-1], {n.decode(): b.count(n) for n in needles})

sys.path.insert(0, r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive')
import inject_state5 as m
_, obj = m.load_raw(paths[0])
found = []
for idx, e in enumerate(obj):
    src = e[2]
    src = getattr(src, 'raw', src)
    try:
        code = zlib.decompress(src).decode('utf-8', 'replace')
    except Exception:
        continue
    if '$R_Key_F' in code or 'Kboard.trigger?($R_Key_F)' in code:
        name = e[1].decode('utf-8', 'replace') if isinstance(e[1], bytes) else str(e[1])
        found.append((idx, name, code.count('$R_Key_F')))
print('scripts with $R_Key_F:', found[:10], 'total', len(found))
