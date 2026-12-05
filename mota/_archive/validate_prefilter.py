import json
import os
from collections import defaultdict

import numpy as np

HERE = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
TRAIN = os.path.join(HERE, 'out', 'train.jsonl')

rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
rows = [r for r in rows if -1e6 < r['dmg'] < 1e12]
items = sorted({i for r in rows for i in r['ids'] if i})
idx = {g: k for k, g in enumerate(items)}

by = defaultdict(list)
for r in rows:
    by[r['eid']].append(r)

rng = np.random.default_rng(0)


def feats(r):
    v = np.zeros(len(items) + 3)
    for g in r['ids']:
        if g in idx:
            v[idx[g]] = 1.0
    v[-3] = float(r.get('lv') or 0)
    v[-2] = float(r.get('maxhp') or 0) / 1000.0
    v[-1] = 1.0
    return v


print('eid  n   top1  top3  top5')
hits1 = hits3 = hits5 = total = 0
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
    best = int(np.argmin(yt))
    order = list(np.argsort(pred))
    ok1 = order[0] == best
    ok3 = best in order[:3]
    ok5 = best in order[:5]
    hits1 += ok1
    hits3 += ok3
    hits5 += ok5
    total += 1
    print('%-4s %-4d %-5s %-5s %-5s' % (eid, len(te), ok1, ok3, ok5))

if total:
    print('---')
    print('top1 %.1f%%  top3 %.1f%%  top5 %.1f%%' %
          (hits1 / total * 100, hits3 / total * 100, hits5 / total * 100))
