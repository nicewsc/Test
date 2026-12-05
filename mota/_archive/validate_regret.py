import json
from collections import defaultdict

import numpy as np

TRAIN = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\out\train.jsonl'
rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
rows = [r for r in rows if -1e6 < r['dmg'] < 1e12]
items = sorted({i for r in rows for i in r['ids'] if i})
idx = {g: k for k, g in enumerate(items)}

by = defaultdict(list)
for r in rows:
    by[r['eid']].append(r)


def feats(r):
    v = np.zeros(len(items) + 3)
    for g in r['ids']:
        if g in idx:
            v[idx[g]] = 1.0
    v[-3] = float(r.get('lv') or 0)
    v[-2] = float(r.get('maxhp') or 0) / 1000.0
    v[-1] = 1.0
    return v


rng = np.random.default_rng(0)
print('eid  n    regret%   bad(>10%)')
regrets = []
for eid, rs in by.items():
    if len(rs) < 60:
        continue
    rs = list(rs)
    rng.shuffle(rs)
    cut = int(len(rs) * 0.8)
    tr, te = rs[:cut], rs[cut:]
    X = np.array([feats(r) for r in tr])
    y = np.array([r['dmg'] for r in tr], dtype=float)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    Xt = np.array([feats(r) for r in te])
    yt = np.array([r['dmg'] for r in te], dtype=float)
    pred = Xt @ coef
    pick = int(np.argmin(pred))
    best = float(yt.min())
    regret = (float(yt[pick]) - best) / max(abs(best), 1.0) * 100
    regrets.append(regret)
    print('%-4s %-4d %-9.1f %s' % (eid, len(te), regret, regret > 10))

if regrets:
    print('---')
    print('平均后悔率 %.1f%%   中位数 %.1f%%   超过10%%的怪 %d/%d'
          % (np.mean(regrets), np.median(regrets),
             sum(1 for r in regrets if r > 10), len(regrets)))
