"""对最近一只怪做全枚举，验证启发式搜索结果是否等于真正最优。"""

import itertools
import json
import os
import sys
import time

HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
sys.path.insert(0, HERE)
import gear_calc  # noqa: E402
import live  # noqa: E402

st = live.read_state()
events = gear_calc.monster_events(st)
slots = int(st.get('slots') or 2)
cur = [int(x) if x else 0 for x in (st.get('equips') or [])][:slots]
while len(cur) < slots:
    cur.append(0)
owned = list(st.get('weapons') or []) + list(st.get('armors') or []) + [g for g in cur if g]
items = [0] + sorted(set(int(g) for g in owned))
print('items', len(items), 'slots', slots, 'monsters', len(events))

if not events:
    sys.exit('no monsters')

near_eid, near_evid = events[0]
combos = list(itertools.combinations_with_replacement(items, slots))
print('combos', len(combos))

tags = ['']
for sid in gear_calc.active_skills(st, gear_calc._load_costs()):
    for slot in range(2):
        tags.append('k%d_%d' % (slot, sid))
print('tags', tags)

jobs = [(near_eid, c, near_evid, tg) for c in combos for tg in tags]
print('evals', len(jobs))

import calc_server  # noqa: E402
best = None
t0 = time.time()
done = 0
for i in range(0, len(jobs), 60):
    chunk = jobs[i:i + 60]
    lines = []
    for eid, arr, evid, tg in chunk:
        line = '%d|%s|%d|%d' % (eid, ','.join(str(x) for x in arr), slots, evid)
        if tg:
            line += '|' + tg
        lines.append(line)
    if os.path.exists(gear_calc.RESP):
        os.remove(gear_calc.RESP)
    with open(gear_calc.REQ, 'w', encoding='ascii') as f:
        f.write('SEQ %d\n' % time.time_ns() + '\n'.join(lines))
    calc_server.resume()
    calc_server.ensure()
    tw = time.time()
    while time.time() - tw < 40:
        if os.path.exists(gear_calc.RESP):
            break
        time.sleep(0.05)
    if not os.path.exists(gear_calc.RESP):
        print('no response, abort')
        break
    with open(gear_calc.RESP, encoding='utf-8', errors='replace') as f:
        for line in f:
            parts = line.strip().split('|')
            if len(parts) < 4:
                continue
            try:
                dmg = int(parts[3])
                ids = [int(x) for x in parts[2].split(',') if x]
            except ValueError:
                continue
            if dmg == -1:
                continue
            tg = parts[4] if len(parts) > 4 else ''
            if best is None or dmg < best[0]:
                best = (dmg, ids, tg)
            done += 1
    if done % 600 < 60:
        print('done', done, 'best', best, flush=True)

print('elapsed', round(time.time() - t0, 1), 's')
print('TRUE BEST', best)

# 对比当前 gear 结果
for ln in open(os.path.join(HERE, '..', '..', '..', '..', '..', 'Users'), 'r') if False else []:
    pass
path = os.path.join(HERE, 'out', '..', '..', '..')
gear = r'C:\Users\wsc\Desktop\MagicTower\helper\io\dsh_gear.txt'
try:
    for ln in open(gear, encoding='utf-8'):
        p = ln.strip().split('|')
        if int(p[0]) == near_eid:
            print('PIPELINE', p)
except OSError:
    print('no gear file')
