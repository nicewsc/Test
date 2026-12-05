import json
from collections import defaultdict

import numpy as np

TRAIN = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\out\train.jsonl'
rows = [json.loads(l) for l in open(TRAIN, encoding='utf-8') if l.strip()]
rows = [r for r in rows if -1e6 < r['dmg'] < 1e12]
items = sorted({i for r in rows for i in r['ids'] if i})
idx = {g: k for k, g in enumerate(items)}
eids = sorted({r['eid'] for r in rows})
eidx = {e: k for k, e in enumerate(eids)}


def feats(r):
    v = np.zeros(len(items) + len(eids) + 5)
    for g in r['ids']:
        if g in idx:
            v[idx[g]] = 1.0
    v[len(items) + eidx[r['eid']]] = 1.0
    v[-5] = float(r.get('lv') or 0)
    v[-4] = float(r.get('atk') or 0) / 100.0
    v[-3] = float(r.get('maxhp') or 0) / 1000.0
    v[-2] = 1.0 if r.get('tag') else 0.0
    v[-1] = 1.0
    return v


X = np.array([feats(r) for r in rows])
y = np.array([r['dmg'] for r in rows], dtype=float)
groups = np.array(['%s|%s|%s|%s' % (r['eid'], r.get('lv'), r.get('atk'), r.get('maxhp'))
                   for r in rows])
ug = sorted(set(groups))
rng = np.random.default_rng(7)
rng.shuffle(ug)
cut = int(len(ug) * 0.8)
train_g = set(ug[:cut])
tr = np.array([g in train_g for g in groups])

# 线性 + 标准化
mu = X[tr].mean(axis=0)
sd = X[tr].std(axis=0)
sd[sd == 0] = 1.0
Xs = (X[tr] - mu) / sd
coef, *_ = np.linalg.lstsq(Xs, y[tr], rcond=None)
pred = ((X[~tr] - mu) / sd) @ coef

test_rows = [r for r, m in zip(rows, ~tr) if m]
by = defaultdict(list)
for r, p in zip(test_rows, pred):
    by[(r['eid'], r.get('lv'), r.get('atk'), r.get('maxhp'))].append((p, r['dmg']))

h3 = h5 = tot = 0
regrets = []
for key, arr in by.items():
    if len(arr) < 6:
        continue
    arr.sort(key=lambda x: x[0])
    ys = [d for _, d in arr]
    best = min(ys)
    pos = ys.index(best)
    h3 += pos < 3
    h5 += pos < 5
    regrets.append((arr[0][1] - best) / max(abs(best), 500.0))
    tot += 1

print('linear test groups', tot)
if tot:
    print('top3 %.1f%%  top5 %.1f%%' % (h3 / tot * 100, h5 / tot * 100))
    print('median regret %.1f%%' % (float(np.median(regrets)) * 100))
