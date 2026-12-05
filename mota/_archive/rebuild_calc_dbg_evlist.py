import os
import sys
import zlib

ARC = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
sys.path.insert(0, ARC)
import inject_state5 as m  # noqa: E402

MAIN = r'C:\Users\wsc\Desktop\MagicTower\Data\Scripts.rxdata'
CALC = r'C:\Users\wsc\Desktop\MagicTower\helper\calc\Data\Scripts.rxdata'
SRC = os.path.join(ARC, 'calc_server2.rb.txt')

_, obj = m.load_raw(MAIN)
obj = [e for e in obj if e[1] != b'CALC']

# 调试字段加 @evlist / @haveally / @ekind
for e in obj:
    src = e[2]
    src = src.raw if hasattr(src, 'raw') else src
    try:
        code = zlib.decompress(src).decode('utf-8', 'replace')
    except Exception:
        continue
    if "'@mcombo', '@oldmcombo'" in code:
        code = code.replace("'@mcombo', '@oldmcombo'",
                            "'@mcombo', '@oldmcombo', '@evlist', '@haveally'", 1)
        e[2] = zlib.compress(code.encode('utf-8'))
        print('debug fields extended in one script')

code = open(SRC, encoding='utf-8').read().encode('utf-8')
obj.insert(len(obj) - 1, [99990002, b'CALC', zlib.compress(code)])
with open(CALC, 'wb') as f:
    f.write(m.dump(obj))
print('calc rebuilt with evlist debug')
