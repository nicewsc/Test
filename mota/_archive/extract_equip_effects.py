"""从游戏脚本中提取「装备 id → 条件效果片段」表。

输出 out/equip_effects.json：
    { "12": [ {"script": 115, "line": 1234, "code": "..."} , ... ] }
"""

import json
import os
import re
import sys
import zlib

HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
ARCH = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
sys.path.insert(0, ARCH)
import inject_state5 as m  # noqa: E402

_, obj = m.load_raw(r'C:\Users\wsc\Desktop\MagicTower\Data\Scripts.rxdata')

pat = re.compile(r'include\?\((\d+)\)')
effects = {}

for idx, e in enumerate(obj):
    src = e[2]
    src = src.raw if hasattr(src, 'raw') else src
    try:
        code = zlib.decompress(src).decode('utf-8', 'replace')
    except Exception:
        continue
    lines = code.splitlines()
    name = e[1].decode('utf-8', 'replace') if isinstance(e[1], bytes) else str(e[1])
    for i, line in enumerate(lines):
        for mm in pat.finditer(line):
            gid = mm.group(1)
            ctx = lines[i:i + 6]
            snippet = ' | '.join(x.strip() for x in ctx if x.strip())
            effects.setdefault(gid, []).append({
                'script': idx,
                'script_name': name,
                'line': i + 1,
                'code': snippet[:600],
            })

out = os.path.join(HERE, 'out', 'equip_effects.json')
json.dump(effects, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('装备 id 数:', len(effects))
print('效果片段数:', sum(len(v) for v in effects.values()))
for gid in sorted(effects, key=lambda x: int(x))[:8]:
    print(gid, '->', effects[gid][0]['code'][:100])
