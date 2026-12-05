"""把 equip_effects.json 里的数值型效果解析成结构化系数表。

输出 out/equip_coeffs.json：
    { "12": {"name": "...", "kind": "weapon/armor", "effects": [
        {"line": 1234, "op": "*=", "target": "wx", "value": 0.55, "cond": "@mlevel<16"}
    ]}}
"""

import json
import os
import re

HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
DB = json.load(open(os.path.join(HERE, 'out', 'database.json'), encoding='utf-8'))
EFF = json.load(open(os.path.join(HERE, 'out', 'equip_effects.json'), encoding='utf-8'))

names = {}
for i, w in enumerate(DB['Weapons']):
    if w and w.get('name'):
        names[str(i)] = ('weapon', w['name'])
for i, a in enumerate(DB['Armors']):
    if a and a.get('name'):
        names.setdefault(str(i), ('armor', a['name']))

mul = re.compile(r'([A-Za-z_@][\w@]*)\s*\*=\s*([0-9.]+)')
plus_scaled = re.compile(r'([A-Za-z_@][\w@]*)\s*\+=\s*([0-9.]+)\s*\*\s*([\w@]+)')
plus_plain = re.compile(r'([A-Za-z_@][\w@]*)\s*\+=\s*([0-9.]+)')
cond = re.compile(r'(@mlevel\s*[<>=!]+\s*\d+|\$game_switches\[\d+\]|@mequip\.include\?\(\d+\))')

out = {}
for gid, items in EFF.items():
    kind, nm = names.get(gid, ('?', ''))
    found = []
    for it in items:
        code = it['code']
        for rx, op in ((mul, '*='), (plus_scaled, '+='), (plus_plain, '+=')):
            for mm in rx.finditer(code):
                if op == '*=':
                    target, val, ref = mm.group(1), float(mm.group(2)), ''
                elif rx is plus_scaled:
                    target, val, ref = mm.group(1), float(mm.group(2)), mm.group(3)
                else:
                    target, val, ref = mm.group(1), float(mm.group(2)), ''
                cs = cond.findall(code)
                found.append({
                    'script': it['script'], 'line': it['line'], 'op': op,
                    'target': target, 'value': val, 'ref': ref,
                    'cond': ';'.join(sorted(set(cs)))[:120],
                })
    if found:
        out[gid] = {'kind': kind, 'name': nm, 'effects': found}

json.dump(out, open(os.path.join(HERE, 'out', 'equip_coeffs.json'), 'w',
                    encoding='utf-8'), ensure_ascii=False, indent=1)
print('有数值效果的装备:', len(out))
total = sum(len(v['effects']) for v in out.values())
print('系数条目:', total)
for gid in list(out)[:6]:
    v = out[gid]
    print(gid, v['kind'], v['name'], '->', v['effects'][:2])
