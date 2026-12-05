"""静态分析：got_damage / 每回合伤害 的依赖链规模。

输出 out/formula_deps.json + 控制台摘要。
"""

import json
import os
import re
import sys
import zlib

ARC = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
sys.path.insert(0, ARC)
import inject_state5 as m  # noqa: E402

_, obj = m.load_raw(r'C:\Users\wsc\Desktop\MagicTower\Data\Scripts.rxdata')
codes = {}
for idx in (113, 114, 115, 116, 117):
    e = obj[idx]
    src = e[2]
    src = src.raw if hasattr(src, 'raw') else src
    codes[idx] = zlib.decompress(src).decode('utf-8', 'replace')

# 收集所有方法定义及其行范围
defs = {}
for idx, code in codes.items():
    lines = code.splitlines()
    stack = []
    for i, line in enumerate(lines, 1):
        md = re.match(r'^(\s*)def\s+([\w?!=]+)', line)
        if md:
            defs.setdefault(md.group(2), []).append((idx, i, len(md.group(1))))
    defs.setdefault('__lines__', [])

# 简单按缩进取方法体
def body(script, start_line, indent):
    lines = codes[script].splitlines()
    out = []
    for line in lines[start_line:]:
        if line.strip() == '':
            out.append(line)
            continue
        cur = len(line) - len(line.lstrip())
        if cur <= indent and re.match(r'^\s*(def|end)\b', line):
            break
        out.append(line)
    return '\n'.join(out)

START = ['got_damage', 'mturn_damage', 'mtd_extra', 'mturn_combo_ok?',
         'enemy_miss', 'edamage', 'mshield']

seen = set()
queue = list(START)
bodies = {}

calls = {}
ivars = set()
gvars = set()
gswitches = set()

method_name_re = re.compile(r'(?<!\.)\b([a-z_]\w*[?!]?)\s*(?:\(|\s)')

while queue:
    name = queue.pop()
    if name in seen or name not in defs:
        continue
    seen.add(name)
    for script, line, indent in defs[name]:
        b = body(script, line, indent)
        bodies[name] = b
        for gv in re.findall(r'\$game_variables\[(\d+)\]', b):
            gvars.add(int(gv))
        for gs in re.findall(r'\$game_switches\[(\d+)\]', b):
            gswitches.add(int(gs))
        for iv in re.findall(r'@(\w+)', b):
            ivars.add(iv)
        for call in method_name_re.findall(b):
            if call in defs and call not in seen:
                queue.append(call)
                calls.setdefault(name, set()).add(call)

report = {
    'methods': sorted(seen),
    'method_count': len(seen),
    'lines': sum(len(b.splitlines()) for b in bodies.values()),
    'game_variables': sorted(gvars),
    'game_switches': sorted(gswitches),
    'ivars': sorted(ivars),
    'call_edges': {k: sorted(v) for k, v in calls.items()},
}
json.dump(report, open(os.path.join(HERE, 'out', 'formula_deps.json'), 'w',
                       encoding='utf-8'), ensure_ascii=False, indent=1)

print('方法数:', report['method_count'])
print('代码行数:', report['lines'])
print('依赖 game_variables:', len(gvars), sorted(gvars)[:20])
print('依赖 game_switches:', len(gswitches), sorted(gswitches)[:20])
print('依赖实例变量:', len(ivars), sorted(ivars)[:20])
print('方法列表:', sorted(seen)[:25])
