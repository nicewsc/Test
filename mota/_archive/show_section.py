import sys, zlib
arc = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
sys.path.insert(0, arc)
import inject_state5 as m

scripts = r'C:\Users\wsc\Desktop\never-revive-calc\Data\Scripts.rxdata'
_, obj = m.load_raw(scripts)
for i, e in enumerate(obj):
    if i in (16, 17):
        src = e[2]
        src = src.raw if hasattr(src, 'raw') else src
        try:
            code = zlib.decompress(src).decode('utf-8', 'replace')
        except Exception:
            code = ''
        name = e[1]
        name = name.decode('utf-8', 'replace') if isinstance(name, bytes) else str(name)
        print('index', i, 'Section%03d' % (i + 1), name)
        for ln, line in enumerate(code.splitlines()[:26], 1):
            print('   ', ln, line)
