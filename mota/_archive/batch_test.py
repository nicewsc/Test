import json, os, subprocess, time

GAME = r'C:\Users\wsc\Desktop\永不复苏2.0正式版'
IO = r'C:\Users\wsc\Desktop\rebirth-calc-io'
CALC = r'C:\Users\wsc\Desktop\never-revive-calc\Game.exe'

st = json.load(open(os.path.join(GAME, 'dsh_state.json'), encoding='utf-8'))
eid = 18
slots = int(st.get('slots') or 2)
cur = [int(x) if x else 0 for x in (st.get('equips') or [])][:slots]
owned = list(st.get('weapons') or []) + list(st.get('armors') or [])
items = [0] + sorted(set(int(g) for g in owned))

cands = []
for a in items:
    for b in items:
        if a == b and a != 0:
            continue
        cands.append([a, b])
print('slots', slots, 'items', items, 'candidates', len(cands))

req = '%d|%s|%d' % (eid, ';'.join(','.join(str(x) for x in c) for c in cands), slots)
open(os.path.join(IO, 'calc_req.txt'), 'w', encoding='ascii').write(req)
for f in ('calc_resp.txt', 'calc_log.txt'):
    p = os.path.join(IO, f)
    if os.path.exists(p):
        os.remove(p)
open(os.path.join(IO, 'calc_cache.txt'), 'w').close()

t0 = time.time()
p = subprocess.Popen([CALC], cwd=os.path.dirname(CALC))
p.wait()
elapsed = time.time() - t0

rows = []
resp = os.path.join(IO, 'calc_resp.txt')
if os.path.exists(resp):
    for line in open(resp, encoding='utf-8', errors='replace'):
        line = line.strip()
        if not line:
            continue
        arr, d = line.split('|')
        rows.append((arr, int(d)))
rows.sort(key=lambda x: x[1])
print('wall %.1fs, results %d' % (elapsed, len(rows)))
for arr, d in rows[:8]:
    print('  ', arr, '->', d)
log = open(os.path.join(IO, 'calc_log.txt'), encoding='utf-8', errors='replace').read().splitlines()
print('log tail:', log[-3:])
