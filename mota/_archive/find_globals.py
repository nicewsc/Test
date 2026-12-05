import sys, zlib
sys.path.insert(0, r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive')
import inject_state5 as m

scripts = r'C:\Users\wsc\Desktop\never-revive-calc\Data\Scripts.rxdata'
_, obj = m.load_raw(scripts)
targets = ['$supskill', '$juewang', '$tuihua', '$movedevents', '$new_map', '$game_self_switches', '$game_troop']
for idx, e in enumerate(obj):
    src = e[2]
    src = src.raw if hasattr(src, 'raw') else src
    try:
        code = zlib.decompress(src).decode('utf-8', 'replace')
    except Exception:
        continue
    name = e[1]
    name = name.decode('utf-8', 'replace') if isinstance(name, bytes) else str(name)
    for i, line in enumerate(code.splitlines(), 1):
        s = line.strip()
        for t in targets:
            if s.startswith(t + '=') or s.startswith(t + ' ='):
                print(idx, name, i, s[:110])
