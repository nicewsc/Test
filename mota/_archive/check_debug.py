import sys
import zlib

sys.path.insert(0, r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive')
import inject_state5 as m

_, obj = m.load_raw(r'C:\Users\wsc\Desktop\MagicTower\helper\calc\Data\Scripts.rxdata')
for e in obj:
    if e[1] == b'CALC':
        src = e[2]
        src = src.raw if hasattr(src, 'raw') else src
        code = zlib.decompress(src).decode('utf-8', 'replace')
        print('marker present:', "tag == 'd'" in code)
        i = code.find("tag == 'd'")
        print(repr(code[max(0, i - 80):i + 120]) if i >= 0 else 'no marker')
